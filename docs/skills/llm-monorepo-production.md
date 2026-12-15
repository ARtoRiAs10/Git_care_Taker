---
name: llm-monorepo-production
description: Upgrade a monorepo of independent LLM services/tools (one subproject per component, each with own requirements/tests) to production grade without restructuring it.
---

# Skill: LLM Monorepo Production

Source: AI_Project__ (8 Python subprojects: FastAPI services + CLIs).
Preserve the layout — monorepos like this are hosted and working; the job
is scaffolding + CI + licence + lint, not restructuring.

## Detect
No root manifest; N subdirs each with `requirements.txt`, `tests/`,
`core/`/`app/`, README. Root may have only LICENSE. Scanner tools that
read root manifests only will misclassify — always inventory subprojects.

## Baseline (do this before touching anything)
- Install the **union** of pinned requirements in one venv (Python version
  must satisfy the strictest pin — check numpy/sklearn-era pins vs 3.13+).
- Run every subproject suite; record pass counts/times. Good code with all
  tests green → additive changes only, debt is scaffolding, not logic.

## Fixes that matter (in order)
1. **Root CI**: one matrix job per subproject (install its requirements,
   run its tests), Python pinned to the compatible version, cache keyed
   per requirements file. Plus Docker build job where a Dockerfile exists.
2. **Dead nested workflows**: `.github/` inside a subproject never runs.
   `git mv` it to root, add `working-directory: <subproject>`, drop no-op
   steps (e.g. "update baseline" that commits nothing in ephemeral CI).
3. **Root docs**: README index table (subproject, purpose, entry point),
   CONTRIBUTING (per-subproject workflow), SECURITY, CHANGELOG, AUDIT.md.
4. **Root hygiene**: `.gitignore` (env, venvs, `*.db` runtime stores),
   root `.env.example` merged from every subproject's `os.getenv` use.
5. **Docker**: per-service `.dockerignore` (a `COPY . .` without one bakes
   local `.env` into the image); note root-user/no-healthcheck as P2.
6. **Licence**: owner-directed; canonical text from gnu.org (fetch, never
   retype), root copy + one per subproject so each stands alone.
7. **Lint**: root `pyproject.toml` ruff config (line-length 120, py312),
   safe autofixes only (`ruff check --fix`), then manual fixes; re-run
   **all** suites + golden-path CLIs after. No behaviour changes.

## Benchmarks
Same harness on base commit vs upgrade branch (git worktree): per-subproject
pytest wall times + pure-function micro-workloads run in subprocesses (each
subproject owns a top-level `core` package — importing two in one
interpreter collides). Report noise honestly.
