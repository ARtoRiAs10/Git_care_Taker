"""
app.py – FastAPI webhook server for GitHub events.

Endpoints:
  POST /webhook          – GitHub webhook receiver (HMAC-verified)
  GET  /health           – Health check
  POST /run/readme       – Manually trigger README update
  POST /run/triage/{n}  – Manually triage issue/PR
  POST /run/deps         – Manually run dependency check
  GET  /run/digest       – Generate daily to-do digest
  GET  /run/agenda       – Generate meeting agenda
"""

import hashlib
import hmac
import json
import os
from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from loguru import logger

import dependency_bot
import personal_assistant
import readme_bot
import repo_scanner
import triage_bot

# ─── Config ───────────────────────────────────────────────────────────────────
from config import load_config  # noqa: E402  (single validated entry point)
from llm_client import call_llm

CFG: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    global CFG
    CFG = load_config()
    repo = CFG.get("repo", os.getenv("GITHUB_REPO", ""))
    maintainers = CFG.get("maintainers", [])
    triage_bot.set_maintainers(maintainers)
    logger.info(f"Git-Repo-Caretaker started. Repo: {repo or 'NOT SET'}")
    yield


app = FastAPI(title="Git-Repo-Caretaker", version="1.1.0", lifespan=lifespan)

# ─── Helpers ──────────────────────────────────────────────────────────────────


def _verify_signature(payload: bytes, sig_header: str) -> bool:
    # Read lazily; fail closed unless insecure mode is explicitly opted into.
    secret = os.getenv("GITHUB_WEBHOOK_SECRET", "")
    if not secret:
        if os.getenv("CARETAKER_ALLOW_INSECURE_WEBHOOK", "").lower() in {"1", "true", "yes"}:
            logger.warning("GITHUB_WEBHOOK_SECRET not set – insecure mode, skipping verification.")
            return True
        logger.error("GITHUB_WEBHOOK_SECRET not set – rejecting webhook (fail closed).")
        return False
    if not sig_header or not sig_header.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, sig_header)


def _repo() -> str:
    repo = CFG.get("repo", os.getenv("GITHUB_REPO", ""))
    if not repo:
        raise HTTPException(status_code=503, detail="GITHUB_REPO not configured.")
    return repo


def _branch() -> str:
    return CFG.get("branch", os.getenv("DEFAULT_BRANCH", "main"))


def _require_admin(request: Request) -> None:
    """Gate /run/* and /chat: require ADMIN_TOKEN header X-Caretaker-Token.

    Fails closed (503) when neither ADMIN_TOKEN nor the explicit
    CARETAKER_ALLOW_UNAUTHENTICATED=1 opt-in is configured.
    """
    token = os.getenv("ADMIN_TOKEN", "")
    if token:
        given = request.headers.get("X-Caretaker-Token", "")
        if not hmac.compare_digest(given, token):
            raise HTTPException(status_code=401, detail="Invalid or missing X-Caretaker-Token.")
        return
    if os.getenv("CARETAKER_ALLOW_UNAUTHENTICATED", "").lower() in {"1", "true", "yes"}:
        logger.warning("ADMIN_TOKEN not set – unauthenticated mode explicitly enabled.")
        return
    raise HTTPException(
        status_code=503,
        detail="ADMIN_TOKEN not configured; set it or CARETAKER_ALLOW_UNAUTHENTICATED=1.",
    )


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    import uuid

    rid = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    response = await call_next(request)
    response.headers["X-Request-ID"] = rid
    logger.debug(f"[{rid}] {request.method} {request.url.path} -> {response.status_code}")
    return response


# ─── Health ──────────────────────────────────────────────────────────────────


@app.get("/health")
async def health():
    return {"status": "ok", "repo": CFG.get("repo", "not-set"), "version": "1.1.0"}


@app.get("/ready")
async def ready():
    """Readiness: config present flags only (never secret values)."""
    checks = {
        "config_loaded": bool(CFG),
        "github_token_configured": bool(os.getenv("GH_TOKEN")),
        "openrouter_key_configured": bool(os.getenv("OPENROUTER_API_KEY")),
        "webhook_secret_configured": bool(os.getenv("GITHUB_WEBHOOK_SECRET")),
    }
    return {"status": "ready", "checks": checks}


# ─── GitHub Webhook ───────────────────────────────────────────────────────────


@app.post("/webhook")
async def github_webhook(request: Request, background_tasks: BackgroundTasks):
    payload_bytes = await request.body()
    sig = request.headers.get("X-Hub-Signature-256", "")
    if not _verify_signature(payload_bytes, sig):
        raise HTTPException(status_code=401, detail="Invalid webhook signature.")

    event = request.headers.get("X-GitHub-Event", "")
    try:
        payload = json.loads(payload_bytes)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Bad JSON payload.") from None

    logger.info(f"Webhook received: {event}")
    repo = payload.get("repository", {}).get("full_name", _repo())

    # ── Issue opened ─────────────────────────────────────────────────────
    if event == "issues" and payload.get("action") == "opened":
        issue_number = payload["issue"]["number"]
        background_tasks.add_task(triage_bot.triage_issue, repo, issue_number)
        return {"queued": "issue_triage", "issue": issue_number}

    # ── PR opened ─────────────────────────────────────────────────────────
    if event == "pull_request" and payload.get("action") == "opened":
        pr_number = payload["pull_request"]["number"]
        background_tasks.add_task(triage_bot.triage_pr, repo, pr_number)
        return {"queued": "pr_triage", "pr": pr_number}

    # ── Push to main → maybe refresh README ──────────────────────────────
    if event == "push":
        ref = payload.get("ref", "")
        default_branch = _branch()
        if ref == f"refs/heads/{default_branch}":
            auto_readme = CFG.get("auto_readme_on_push", False)
            if auto_readme:
                background_tasks.add_task(readme_bot.run, repo, default_branch, False)
                return {"queued": "readme_update"}

    # ── Release published → generate post-mortem ─────────────────────────
    if event == "release" and payload.get("action") == "published":
        background_tasks.add_task(personal_assistant.release_summary, repo)
        return {"queued": "release_summary"}

    return {"status": "ignored", "event": event}


# ─── Manual trigger endpoints ─────────────────────────────────────────────────


@app.post("/run/readme")
async def run_readme(request: Request, background_tasks: BackgroundTasks, force: bool = False):
    """Manually trigger README update."""
    _require_admin(request)
    repo = _repo()
    background_tasks.add_task(readme_bot.run, repo, _branch(), force)
    return {"queued": "readme_update", "repo": repo, "force": force}


@app.post("/run/triage/{number}")
async def run_triage(request: Request, number: int, background_tasks: BackgroundTasks, kind: str = "issue"):
    """Manually triage a single issue or PR."""
    _require_admin(request)
    repo = _repo()
    if kind == "pr":
        background_tasks.add_task(triage_bot.triage_pr, repo, number)
    else:
        background_tasks.add_task(triage_bot.triage_issue, repo, number)
    return {"queued": f"{kind}_triage", "number": number}


@app.post("/run/triage-all")
async def run_triage_all(request: Request, background_tasks: BackgroundTasks):
    """Triage all open issues."""
    _require_admin(request)
    repo = _repo()
    background_tasks.add_task(triage_bot.triage_all_open, repo)
    return {"queued": "triage_all", "repo": repo}


@app.post("/run/deps")
async def run_deps(request: Request, background_tasks: BackgroundTasks, dry_run: bool = False):
    """Check and update dependencies."""
    _require_admin(request)
    repo = _repo()
    background_tasks.add_task(dependency_bot.run, repo, _branch(), dry_run)
    return {"queued": "dependency_check", "dry_run": dry_run}


@app.get("/run/digest")
def run_digest(request: Request, assignee: str = ""):
    """Generate daily to-do digest."""
    _require_admin(request)
    repo = _repo()
    user = assignee or CFG.get("maintainers", [""])[0]
    if not user:
        raise HTTPException(status_code=400, detail="Provide ?assignee=username")
    result = personal_assistant.daily_todo_digest(repo, user)
    return result


@app.get("/run/agenda")
def run_agenda(request: Request):
    """Generate meeting agenda."""
    _require_admin(request)
    repo = _repo()
    result = personal_assistant.meeting_agenda(repo)
    return result


@app.get("/run/release-summary")
def run_release_summary(request: Request):
    """Generate release summary."""
    _require_admin(request)
    repo = _repo()
    result = personal_assistant.release_summary(repo)
    return result


@app.post("/run/backup")
def run_backup(request: Request, local_dir: str, backup_repo: str):
    """Backup local notebooks to GitHub."""
    _require_admin(request)
    result = personal_assistant.backup_notebooks(local_dir, backup_repo)
    return result


# ─── LLM chat endpoint (debugging helper) ─────────────────────────────────────


@app.post("/run/scan")
async def run_scan(request: Request):
    """Read-only production audit of ANY owner/repo named in the body.

    Body: {"repo": "owner/name", "branch": "main", "open_pr": false, "confirm": false}
    Scanning never writes to the target repo. A PR is opened only when
    open_pr=true AND confirm=true (explicit approval by the repo owner);
    the PR is additive-only (see repo_scanner.apply_audit_pr).
    """
    _require_admin(request)
    import asyncio

    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail='Expected JSON body {"repo": "owner/name"}') from None
    repo = (body or {}).get("repo", "")
    if "/" not in repo:
        raise HTTPException(status_code=400, detail="Provide repo as owner/name.")
    branch = (body or {}).get("branch", _branch())
    report = await asyncio.to_thread(repo_scanner.scan_repo, repo, branch, False)
    result = {
        "repo": repo,
        "branch": branch,
        "score": report["score"],
        "grade": report["grade"],
        "detected": report["detected"],
        "findings": report["findings"],
        "file_count": report["file_count"],
        "read_only": True,
    }
    if (body or {}).get("open_pr"):
        if not (body or {}).get("confirm"):
            raise HTTPException(
                status_code=400,
                detail="Refusing to write to the target repo without explicit approval: "
                "resend with confirm=true only after the owner reviewed this audit.",
            )
        applied = await asyncio.to_thread(repo_scanner.apply_audit_pr, report, True)
        result["pr"] = applied
    return result


@app.post("/chat")
async def chat(request: Request):
    """Debug endpoint – sends a raw prompt to the LLM. Admin-gated."""
    _require_admin(request)
    import asyncio

    body = await request.json()
    prompt = body.get("prompt", "")
    if not prompt:
        raise HTTPException(status_code=400, detail='Provide {"prompt": "..."}')
    response = await asyncio.to_thread(call_llm, prompt)
    return {"response": response}


# ─── Run ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
