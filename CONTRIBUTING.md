# Contributing

App code lives in `git-repo-caretaker/` (preserved layout); workflows live at
the repo root. GitHub only reads root `.github/` — keep it that way.

```bash
cd git-repo-caretaker
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
ruff check .
python -m pytest -q
```

- Small conventional commits (`feat:`, `fix:`, `docs:`, `test:`, `chore:`).
- CI must be green (lint + tests on py3.11–3.13 + Docker build) before merge.
- Never commit secrets, `.env`, or `SKILL.md` (local instruction file).
- Machine-generated content is unreviewed until a maintainer checks it.
- Optional local hooks: `pip install pre-commit && pre-commit install`
  (needs `ruff` on PATH).
