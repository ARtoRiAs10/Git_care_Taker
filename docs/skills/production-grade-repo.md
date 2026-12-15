---
name: production-grade-repo
description: Scan any repo, detect its type from evidence, audit it, and upgrade it to production grade with a domain-matched plan. Use for "production grade/ready", "harden", "audit", "clean up", "refactor" on any repo.
---

# Production-Grade Repo Upgrade (universal)

## Phase 0 — Discover and classify
- Inventory read-only first: tree (skip .git/node_modules/venv), git log,
  file counts, manifests, lockfiles. Never trust the README over source.
- Detect from signals: Next/React + app/pages → web; FastAPI/Express/routes
  → backend; torch/sklearn/train.py → AI/ML; openai/langchain/vector DB →
  LLM/RAG/agent; spark/dbt/airflow → big data; notebooks+pandas → data
  science; pyproject/bin/argparse → library/CLI; pubspec/ios/android →
  mobile; *.tf/k8s/Dockerfile-dominant → infra. List every match + primary.
- Baseline: install with the repo's own tooling; run lint, types, tests,
  build, one smoke run. Record exact commands/pass-fail/runtime.
- Ask the user only what the repo cannot answer (max 5): goal/stage,
  primary type if ambiguous, scale/constraints, scope, wanted add-ons.
  If unreachable: audit + safe fixes, no paid deps, assumptions in AUDIT.md.

## Phase 1 — Universal baseline
- Secrets: scan tree+history; untrack committed secrets, `.gitignore`,
  `.env.example` placeholders, tell the owner to rotate (history keeps them).
- One typed/validated config entry point; fail fast; secrets ≠ config.
- Formatter+linter+strict types; pre-commit hooks; lockfile; vuln audit;
  Dependabot/Renovate.
- Tests: unit (core), integration (boundaries), one smoke/e2e (main path);
  deterministic, no network.
- CI on every PR: install (cached), format, lint, types, tests, build,
  security scan. CD only after CI stable, with approval gates.
- Containers: multi-stage minimal image, non-root, pinned base,
  `.dockerignore`, HEALTHCHECK, graceful shutdown.
- Observability: structured logs with ids + redaction, golden-signal
  metrics, error tracking, health/readiness endpoint.
- Docs: README with a clean-clone quick-start that works, CONTRIBUTING,
  SECURITY, CHANGELOG, licence (ask — never choose silently), ADRs.

## Phase 2 — Domain modules (apply only matched ones)
- Web: CSP/headers, server-side authz on every mutation, CSRF, rate limits,
  indexed data layer, migrations, a11y WCAG 2.2 AA, Core Web Vitals budgets.
- Backend API: OpenAPI contract, validation, consistent errors, pagination,
  idempotency, authZ review, timeouts on outbound calls, load-test baseline.
- AI/ML: seeds+config per run, data/model versioning outside git, experiment
  tracking, leakage checks, eval regression gate, model card.
- LLM/RAG/agent: prompts as versioned code + golden-set evals in CI,
  retrieval quality, treat retrieved/tool text as untrusted, output schemas,
  retries/timeouts/cost accounting, tracing, pinned models.
- Big data: idempotent/replayable jobs, data contracts + quality tests,
  columnar partitioned storage, orchestration retries/alerts, lineage.
- Data science: one-command rerun, logic out of notebooks into tested
  modules, cleared outputs. Library/CLI: semver, typed API, clean-env
  install test. Mobile/Infra/Embedded: see their checklists in the source
  skill — secure storage, IaC locked state, sanitizers/watchdogs.

## Gates and honesty
- Exit gate: full check suite passes from a clean checkout via documented
  commands. State what changed, what is untested, what is a guess.
- Never commit secrets/data/weights; never rewrite history/force-push
  without approval; never mark machine-generated content as reviewed;
  never disable lint/test rules just to pass a gate.
