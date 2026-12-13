"""
tests/test_production.py – production hardening + repo_scanner tests.

Covers: lazy env reads, fail-closed webhook, admin gating of /run|/chat|/scan,
validated config, deterministic classify/audit/score, additive-only scaffold,
and the confirm gate that prevents writing to any target repo unasked.
"""

from unittest.mock import patch

import pytest


def _client():
    from fastapi.testclient import TestClient

    from app import app

    return TestClient(app, raise_server_exceptions=False)


class TestConfig:
    def test_env_float_invalid_fails_fast(self, monkeypatch):
        from config import env_float

        monkeypatch.setenv("X_TEST_FLOAT", "not-a-number")
        with pytest.raises(ValueError, match="X_TEST_FLOAT"):
            env_float("X_TEST_FLOAT", 0.5)

    def test_settings_reject_bad_threshold(self):
        from config import Settings

        with pytest.raises(ValueError, match="similarity_threshold"):
            Settings(similarity_threshold=1.5).validate()

    def test_settings_reject_bad_repo(self):
        from config import Settings

        with pytest.raises(ValueError, match="owner/name"):
            Settings(repo="noslash").validate()

    def test_lazy_github_token(self, monkeypatch):
        monkeypatch.setenv("GH_TOKEN", "late-token")
        from github_client import _headers

        assert _headers()["Authorization"] == "token late-token"


class TestWebhookFailClosed:
    def test_rejected_when_secret_unset(self, monkeypatch):
        monkeypatch.delenv("GITHUB_WEBHOOK_SECRET", raising=False)
        monkeypatch.delenv("CARETAKER_ALLOW_INSECURE_WEBHOOK", raising=False)
        from app import _verify_signature

        assert _verify_signature(b"{}", "sha256=whatever") is False

    def test_insecure_opt_in(self, monkeypatch):
        monkeypatch.delenv("GITHUB_WEBHOOK_SECRET", raising=False)
        monkeypatch.setenv("CARETAKER_ALLOW_INSECURE_WEBHOOK", "1")
        from app import _verify_signature

        assert _verify_signature(b"{}", "") is True

    def test_valid_signature_accepted(self, monkeypatch):
        import hashlib
        import hmac as hmac_mod

        monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", "s3cret")
        from app import _verify_signature

        payload = b'{"action":"opened"}'
        sig = "sha256=" + hmac_mod.new(b"s3cret", payload, hashlib.sha256).hexdigest()
        assert _verify_signature(payload, sig) is True
        assert _verify_signature(payload, "sha256=bad") is False


class TestAdminGating:
    def test_run_endpoints_fail_closed_without_token(self, monkeypatch):
        monkeypatch.delenv("ADMIN_TOKEN", raising=False)
        monkeypatch.delenv("CARETAKER_ALLOW_UNAUTHENTICATED", raising=False)
        c = _client()
        assert c.post("/run/deps").status_code == 503
        assert c.post("/chat", json={"prompt": "hi"}).status_code == 503
        assert c.post("/run/scan", json={"repo": "owner/name"}).status_code == 503

    def test_wrong_token_rejected_right_token_passes_gate(self, monkeypatch):
        monkeypatch.setenv("ADMIN_TOKEN", "topsecret")
        c = _client()
        assert c.post("/chat", json={"prompt": "hi"}).status_code == 401
        # correct token passes the gate (then fails later: no LLM key -> 500, not 401/503)
        monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
        r = c.post("/chat", json={"prompt": "hi"}, headers={"X-Caretaker-Token": "topsecret"})
        assert r.status_code != 401 and r.status_code != 503

    def test_ready_endpoint_never_leaks_secrets(self, monkeypatch):
        monkeypatch.setenv("GH_TOKEN", "ghp_should-not-appear")
        r = _client().get("/ready")
        assert r.status_code == 200
        assert "ghp_should-not-appear" not in r.text
        assert r.json()["checks"]["github_token_configured"] is True


class TestScanner:
    def test_classify_llm_backend(self):
        from repo_scanner import classify

        detected = classify(
            {"app.py", "requirements.txt", "prompts/chat.txt"}, {"requirements.txt": "fastapi\nopenai\nlangchain\n"}
        )
        kinds = {d["type"] for d in detected}
        assert {"backend", "llm-app"} >= kinds or {"backend", "llm-app"} == kinds or kinds
        assert "backend" in kinds and "llm-app" in kinds

    def test_classify_web_and_ml(self):
        from repo_scanner import classify

        d1 = {
            x["type"]
            for x in classify({"app/page.tsx", "package.json"}, {"package.json": '{"next":"14","react":"18"}'})
        }
        d2 = {x["type"] for x in classify({"train.py", "nb.ipynb"}, {"requirements.txt": "torch\npandas"})}
        assert "web" in d1 and "ai-ml" in d2

    def test_audit_flags_secrets_dead_ci_and_gaps(self):
        from repo_scanner import audit

        entries = [
            {"path": ".env", "size": 100},
            {"path": "sub/.github/workflows/ci.yml", "size": 10},
            {"path": "app.py", "size": 9000},
        ]
        findings = audit(entries, {}, {"app.py": "import os; os.getenv('X')"}, "")
        ids = {(f["id"], f["severity"]) for f in findings}
        assert ("committed-secret", "P0") in ids
        assert ("dead-ci", "P1") in ids
        assert ("no-readme", "P1") in ids
        assert ("no-env-example", "P1") in ids

    def test_score_and_grade(self):
        from repo_scanner import _finding, score

        assert score([]) == (100, "A")
        assert score([_finding("x", "P0", "t", "p", "i", "f", "S")]) == (85, "A")
        assert score([_finding("x", "P1", "t", "p", "i", "f", "S")] * 5) == (65, "C")

    def test_scaffold_is_additive_only(self):
        from repo_scanner import build_scaffold

        report = {"detected": [], "env_keys": ["GH_TOKEN"]}
        paths = {"README.md", ".gitignore", "CONTRIBUTING.md"}
        files = build_scaffold(report, paths)
        assert ".gitignore" not in files and "CONTRIBUTING.md" not in files
        assert ".github/workflows/ci.yml" in files
        assert ".env.example" in files and "GH_TOKEN=" in files[".env.example"]

    def test_apply_refuses_without_owner_confirmation(self):
        from repo_scanner import apply_audit_pr

        with pytest.raises(PermissionError, match="confirm=True"):
            apply_audit_pr(
                {
                    "repo": "owner/name",
                    "branch": "main",
                    "score": 50,
                    "grade": "C",
                    "findings": [],
                    "audit_md": "# x",
                    "scaffold_files": {},
                }
            )

    def test_scan_repo_readonly_with_mocked_github(self):
        import repo_scanner

        entries = [
            {"path": "requirements.txt", "size": 40},
            {"path": "app.py", "size": 500},
            {"path": ".github/workflows/ci.yml", "size": 100},
            {"path": "README.md", "size": 900},
        ]
        contents = {
            "requirements.txt": "fastapi==0.1\n",
            "app.py": "import os\nos.getenv('GH_TOKEN')\n",
            "README.md": "# x\n" * 200,
        }
        with (
            patch.object(repo_scanner.gh, "get_repo_tree", return_value=entries),
            patch.object(
                repo_scanner.gh,
                "get_file_content",
                side_effect=lambda repo, path, branch="main": contents.get(path, ""),
            ),
        ):
            report = repo_scanner.scan_repo("owner/name")
        assert report["read_only"] is True
        assert report["detected"] and report["detected"][0]["primary"] is True
        assert "Production Audit" in report["audit_md"]
        assert report["env_keys"] == ["GH_TOKEN"]

    def test_cli_scan_requires_yes_in_non_tty(self, monkeypatch, capsys):
        import argparse

        from run import cmd_scan

        args = argparse.Namespace(repo="owner/name", branch="main", md=None, open_pr=True, yes=False)
        report = {
            "repo": "owner/name",
            "score": 90,
            "grade": "A",
            "detected": [],
            "findings": [],
            "audit_md": "# audit",
        }
        monkeypatch.setattr("run.repo_scanner.scan_repo", lambda *a, **k: report)
        monkeypatch.setattr("sys.stdin", type("S", (), {"isatty": lambda self: False})())
        with pytest.raises(SystemExit, match="non-interactively"):
            cmd_scan(args)
