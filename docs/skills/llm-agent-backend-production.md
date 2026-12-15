---
name: llm-agent-backend-production
description: Upgrade an LLM agent/bot backend service (FastAPI webhook server + LLM bots calling GitHub/third-party APIs) to production grade. Use for agent/RAG/bot services powered by OpenRouter/OpenAI/Anthropic.
---

# Skill: LLM Agent Backend Production

Source: Git-Repo-Caretaker (FastAPI + OpenRouter + GitHub bots). Applies the
universal baseline plus Module B (backend) and Module D (LLM) from
[production-grade-repo.md](production-grade-repo.md).

## Detect
`fastapi`/`uvicorn`, `llm_client` wrappers, prompt strings per bot,
webhook server (`app.py`), scheduler, CLI runner (`run.py`).

## Baseline traps found in practice (check these first)
- Env vars read **at import time** (`API_KEY = os.getenv(...)` at module
  level) — stale keys in prod, tests silently broken. Fix: lazy accessors
  in one `config.py`; keep old names as compat snapshots.
- Webhook verification **fails open** when the secret is unset. Fix:
  fail-closed; insecure mode only via explicit env opt-in (local dev).
- Unauthenticated `/run/*` and debug `/chat` endpoints — anyone burns LLM
  quota or triggers write bots. Fix: admin token header, fail-closed 503,
  constant-time compare.
- Sync LLM calls inside `async` handlers block the event loop → `def`
  endpoints (threadpool) or `asyncio.to_thread`... use `asyncio.to_thread`.

## LLM module specifics
- Model fallback chain (free models first) with per-model timeout
  (`AbortSignal.timeout`/httpx timeout), retry 429/5xx with `Retry-After`
  capped, pin models in config not code.
- `json_mode` responses: strip fences, initialise content before the loop
  (unbound-variable bug), never trust model output to authorise actions.
- Rate/cost: cap max_tokens per call site, token budgets, 10 req/min/IP
  in-memory limiter as a floor (Redis in real prod).
- Keep prompts as named functions/templates; golden-set evals for label
  classification etc. belong in CI once the endpoint is stable.

## GitHub/API client specifics
- One `_request` helper: verbs via `requests.get/post/...` (so existing
  test doubles keep working), bounded retries, pagination loops on every
  list endpoint (100/page ceiling is a silent data-loss bug).
- Preserve public function signatures when hardening — hosted code and its
  tests keep passing unchanged.

## Gates
Clean-venv simulation of exact CI steps + Docker build; tests green;
`GET /health` shape unchanged; README documents breaking auth changes.
