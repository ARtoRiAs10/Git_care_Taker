# Git-Repo-Caretaker

An **agentic AI layer** for GitHub repo maintenance — README bot, issue/PR
triage bot, dependency bot and personal assistant — **plus a read-only
production scanner**: name any `owner/repo`, and it classifies the repo,
audits it against production standards, and reports P0/P1/P2 findings with a
readiness score. It never modifies a target repo without your explicit
confirmation.

App code lives in `git-repo-caretaker/` (layout preserved from the original
hosted repo); automation and docs live at the root.

| Capability | Entry point |
|---|---|
| README refresh bot | `python run.py readme owner/repo` |
| Issue/PR triage bot | `python run.py triage owner/repo --issue 42` |
| Dependency update bot | `python run.py deps owner/repo --dry-run` |
| Personal assistant | `python run.py digest|agenda|release owner/repo` |
| **Production scanner (new)** | `python run.py scan owner/repo` |
| Webhook/API server | `uvicorn app:app` (FastAPI) |
| Scheduler | `python scheduler.py` |

## Scanner: audit any repo you name (you stay in control)

```bash
cd git-repo-caretaker
python run.py scan owner/repo                 # read-only audit, prints summary
python run.py scan owner/repo --md AUDIT.md   # also write full report locally
```

The scan uses only GitHub GET endpoints, classifies the repo from manifest
and path signals (web / backend / AI-ML / LLM / big-data / data-science /
CLI / mobile / infra / embedded, SKILL.md Phase 0), then checks production
basics: committed secrets, dead/missing CI, README, tests, lockfiles,
`.gitignore`, `.env.example`, Docker hygiene, large files, health endpoint.
Output: findings tagged P0/P1/P2 with path, impact, suggested fix and effort
(S/M/L), a 0–100 score with grade, and per-type domain guidance.

**Nothing is written to the target repo by scanning.** An opt-in PR
(`--open-pr`) is only created after you confirm (typed confirmation, or
`--yes`; API: `confirm=true`), and it is additive-only — it adds the audit
and any missing scaffolding files (CI workflow, `.gitignore`, templates)
and never overwrites or deletes existing files. See `repo_scanner.py`.

## Quick start (clean clone)

```bash
git clone https://github.com/ARtoRiAs10/Git_care_Taker.git
cd Git_care_Taker/git-repo-caretaker
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # set GH_TOKEN, OPENROUTER_API_KEY, ADMIN_TOKEN, GITHUB_WEBHOOK_SECRET
python run.py scan owner/repo   # no keys needed to be *ready* to scan: GH_TOKEN is required by the GitHub API
```

Or with Docker: `cp .env.example .env && docker compose up -d` (see inner README).

## Production gates (breaking changes in 1.1.0 — read before deploying)

- `ADMIN_TOKEN` is **required**: `/run/*`, `/chat` and `/run/scan` return 503
  without it; callers send `X-Caretaker-Token: TOKEN`. Local-dev opt-out:
  `CARETAKER_ALLOW_UNAUTHENTICATED=1`.
- `GITHUB_WEBHOOK_SECRET` is fail-closed: webhooks are rejected when it is
  unset. Local-dev opt-out: `CARETAKER_ALLOW_INSECURE_WEBHOOK=1`.
- Full detail: [CHANGELOG.md](CHANGELOG.md) and [AUDIT.md](AUDIT.md).

## Tests & CI

```bash
cd git-repo-caretaker
pip install -r requirements-dev.txt
ruff check .
python -m pytest -q --cov=. --cov-report=term
python benchmarks/bench.py --repeat 200
```

Root `.github/workflows/ci.yml` runs exactly these commands (py3.11–3.13)
plus a Docker build on every PR. Workflows must stay at the repo root —
GitHub ignores nested `.github/` directories (the original repo's bot
workflows were nested and never ran; they now live in `.github/workflows/`
with `working-directory: git-repo-caretaker`).

## Benchmark results (before → after the production upgrade)

Full method and caveats in [BENCHMARKS.md](BENCHMARKS.md). Headlines:

| Metric | Before | After | Improvement |
|---|---|---|---|
| Tests passing | 14/18 (77.8%) | **36/36 (100%)** | +22.2 pp |
| Ruff findings | 59 | **0** | −100% |
| Coverage | 32% | **48%** | +16 pp (despite +535 new stmts) |
| `llm_client` coverage | 24% | 68% | +44 pp |
| CI | dead (nested workflows) | root CI, verified in clean venv + Docker | fixed |
| Scan 503-file repo (new) | — | 4.54 ms/scan | new capability |
| Webhook verify | fail-open accept | fail-closed reject | security bug fixed |

## Architecture

```mermaid
flowchart LR
  GH[GitHub repo you name] -->|GET tree/files| SCAN[repo_scanner]
  SCAN -->|report only| USER[You review]
  USER -->|explicit confirm| PR[Additive-only PR]
  WH[GitHub webhooks] --> APP[app.py FastAPI]
  APP --> TRI[triage_bot] &amp; RD[readme_bot] &amp; DEP[dependency_bot] &amp; PA[personal_assistant]
  TRI &amp; RD &amp; DEP &amp; PA --> LLM[llm_client / OpenRouter]
  TRI &amp; RD &amp; DEP &amp; PA --> GHC[github_client]
  SCH[scheduler] --> TRI &amp; RD &amp; DEP &amp; PA
  CFG[config.py] --> APP &amp; SCH &amp; LLM &amp; GHC
```

## Docs

- [AUDIT.md](AUDIT.md) — full audit: detection evidence, P0/P1/P2 findings, fixes, assumptions
- [BENCHMARKS.md](BENCHMARKS.md) — before/after benchmark tables and method
- [git-repo-caretaker/README.md](git-repo-caretaker/README.md) — app usage, API endpoints, Docker, models
- [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) · [CHANGELOG.md](CHANGELOG.md)

License: Apache-2.0 (see [LICENSE](LICENSE)).
