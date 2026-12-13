# Changelog

## [1.1.0] — production-grade upgrade

### Added
- `repo_scanner`: read-only production audit of any `owner/repo` you name
  (`run.py scan`, `POST /run/scan`) — SKILL.md Phase-0 classification,
  P0/P1/P2 findings, score/grade, opt-in additive-only audit PR that
  requires explicit owner confirmation before anything is written.
- Root CI (`.github/workflows/ci.yml`: ruff + compile + pytest/coverage on
  py3.11–3.13 + Docker build), Dependabot, pre-commit config.
- `config.py` validated configuration; `/ready` endpoint; request IDs;
  Docker/healthcheck fixes; `requirements-dev.txt`; `pyproject.toml`.
- AUDIT.md + BENCHMARKS.md (before/after stats: tests 77.8% → 100%,
  ruff 59 → 0, coverage 32% → 48%).

### Changed (breaking — action required on existing deployments)
- `/run/*`, `/chat`, `/run/scan` now require `ADMIN_TOKEN`
  (`X-Caretaker-Token` header); unset token fails closed (503) unless
  `CARETAKER_ALLOW_UNAUTHENTICATED=1` is explicitly set.
- Webhooks fail closed when `GITHUB_WEBHOOK_SECRET` is unset; opt out only
  via `CARETAKER_ALLOW_INSECURE_WEBHOOK=1` (local dev).
- Env vars and the webhook secret are now read lazily (fixes stale-key bugs).
- Bot workflows moved from `git-repo-caretaker/.github/` (never executed by
  GitHub) to root `.github/workflows/` with `working-directory`.
- `config.yaml` default repo is now the placeholder `owner/your-repo`;
  inner README license corrected MIT → Apache-2.0 (matches LICENSE).

### Fixed
- 4 failing tests (import-time env snapshots), unbound variable in LLM JSON
  error path, unpaginated issue/PR lists, missing retries on 429/5xx,
  event-loop blocking sync handlers, compose healthcheck (curl absent),
  Windows `%-d` date format, symlinked files in notebook backup.
