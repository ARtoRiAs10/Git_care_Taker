"""
config.py – single validated configuration entry point.

Replaces the ad-hoc ``os.getenv``/``yaml`` reads previously scattered across
app.py, scheduler.py, llm_client.py and github_client.py. Secrets are read
lazily (at call time, never at import time) so tests and deployments that set
environment variables after import behave correctly.

Precedence: environment variables > config.yaml > defaults.
No new dependency: stdlib dataclasses + PyYAML (already required).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml

DEFAULT_MODEL = "meta-llama/llama-3.3-70b-instruct:free"


def _bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_str(name: str, default: str = "") -> str:
    return os.getenv(name, default) or default


def env_bool(name: str, default: bool = False) -> bool:
    return _bool(os.getenv(name), default)


def env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer, got {raw!r}") from exc


def env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number, got {raw!r}") from exc


# ─── Secret accessors (lazy: read on every call) ────────────────────────────


def github_token() -> str:
    return os.getenv("GH_TOKEN", "")


def openrouter_api_key() -> str:
    return os.getenv("OPENROUTER_API_KEY", "")


def webhook_secret() -> str:
    return os.getenv("GITHUB_WEBHOOK_SECRET", "")


def admin_token() -> str:
    return os.getenv("ADMIN_TOKEN", "")


def require_github_token() -> str:
    token = github_token()
    if not token:
        raise OSError("GH_TOKEN environment variable is not set.")
    return token


def require_openrouter_key() -> str:
    key = openrouter_api_key()
    if not key:
        raise OSError("OPENROUTER_API_KEY is not set.")
    return key


@dataclass
class Settings:
    repo: str = ""
    branch: str = "main"
    maintainers: list = field(default_factory=list)
    model: str = DEFAULT_MODEL
    similarity_threshold: float = 0.85
    max_dependency_prs: int = 5
    auto_readme_on_push: bool = False
    digest_email: bool = False
    schedule: dict = field(default_factory=dict)
    backup: dict = field(default_factory=dict)
    raw: dict = field(default_factory=dict)

    def validate(self) -> Settings:
        if not (0.0 <= self.similarity_threshold <= 1.0):
            raise ValueError("readme.similarity_threshold must be between 0.0 and 1.0")
        if self.max_dependency_prs < 0:
            raise ValueError("dependencies.max_prs_per_run must be >= 0")
        if self.repo and "/" not in self.repo:
            raise ValueError(f"repo must be 'owner/name', got {self.repo!r}")
        return self


def load_config(path: str | None = None) -> dict:
    """Load raw YAML config ({} if missing). Path: arg > CONFIG_PATH > config.yaml."""
    cfg_path = path or os.getenv("CONFIG_PATH", "config.yaml")
    p = Path(cfg_path)
    if p.exists():
        with p.open() as f:
            return yaml.safe_load(f) or {}
    return {}


def load_settings(path: str | None = None) -> Settings:
    """Load config.yaml merged with env overrides, validated. Fails fast on bad ranges."""
    raw = load_config(path)
    llm = raw.get("llm", {}) or {}
    readme = raw.get("readme", {}) or {}
    deps = raw.get("dependencies", {}) or {}
    schedule = raw.get("schedule", {}) or {}
    backup = raw.get("backup", {}) or {}

    settings = Settings(
        repo=env_str("GITHUB_REPO", raw.get("repo", "") or ""),
        branch=env_str("DEFAULT_BRANCH", raw.get("branch", "main") or "main"),
        maintainers=list(raw.get("maintainers", []) or []),
        model=env_str("OPENROUTER_MODEL", llm.get("model", DEFAULT_MODEL) or DEFAULT_MODEL),
        similarity_threshold=env_float(
            "README_SIMILARITY_THRESHOLD",
            float(readme.get("similarity_threshold", 0.85)),
        ),
        max_dependency_prs=env_int("MAX_DEPENDENCY_PRS", int(deps.get("max_prs_per_run", 5))),
        auto_readme_on_push=_bool(os.getenv("AUTO_README_ON_PUSH"), bool(readme.get("auto_on_push", False))),
        digest_email=_bool(os.getenv("DIGEST_EMAIL_ENABLED"), bool(raw.get("digest_email", False))),
        schedule=dict(schedule),
        backup=dict(backup),
        raw=raw,
    )
    return settings.validate()
