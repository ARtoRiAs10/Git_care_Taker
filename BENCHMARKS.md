# Benchmarks — before vs after

Method: identical harness before and after the upgrade.
`git-repo-caretaker/benchmarks/bench.py` (200 reps, TestClient, no network,
no API keys) on this machine, Python 3.14. Micro-benchmarks on a shared
codespace have ±20% noise — only large deltas are meaningful; algorithm code
for similarity/parsing was intentionally unchanged.

Re-run: `cd git-repo-caretaker && python benchmarks/bench.py --repeat 200`

## Quality gates

| Metric | Before | After | Change |
|---|---|---|---|
| Tests passed | 14/18 (77.8%) | **36/36 (100%)** | **+22.2 pp** (test count ×2: 18 → 36) |
| Ruff findings | 59 | **0** | **−100%** |
| Coverage (total) | 32% (1149 stmts) | 48% (1684 stmts) | +16 pp (+50% relative)* |
| `llm_client.py` coverage | 24% | 68% | +44 pp |
| `app.py` coverage | 45% | 48% | +3 pp |
| `github_client.py` coverage | 35% | 37% | +2 pp |
| `repo_scanner.py` (new) | — | 82% | new feature, tested |
| `config.py` (new) | — | 52% | new validated config |
| Clean-venv CI simulation | not runnable (dead workflows) | install ✓ lint ✓ compile ✓ tests ✓ | now reproducible |
| Docker build | untested in CI | ✓ (image builds, healthcheck included) | now in CI |

\* Denominator grew because `repo_scanner.py` + `config.py` (+535 stmts) are
new code; coverage rose despite the larger base.

## Runtime micro-benchmarks (mean ms/op, 200 reps)

| Workload | Before | After | Δ | Note |
|---|---|---|---|---|
| `GET /health` (TestClient) | 3.82 | 4.30 | +12% | request-id middleware added; noise-level |
| `GET /unknown` (404) | 3.35 | 4.01 | +20% | same middleware; TestClient overhead dominates |
| `import app` | 0.44 s | 0.53 s | +21% | scanner/config modules now imported |
| README similarity (2k words) | 0.32 | 0.39 | +24% | algorithm unchanged (noise) |
| Parse 200 requirements | 0.32 | 0.25 | −20% | parser unchanged (noise) |
| `_normalize_version` | 0.0012 | 0.0027 | +0.0015 ms | absolute cost negligible |
| Webhook verify (reject path) | 0.071 (accepted! fail-open) | 0.031 (rejected, fail-closed) | n/a | **not comparable: before == bug** |
| **Scan 503-file synthetic repo (new)** | — | **4.54 ms/scan (220 scans/s)** | new | classify+audit+score, in-memory |

Honest summary: the upgrade trades ~0.5 ms of middleware/import overhead per
request for fail-closed auth, retries and pagination. No hot-path algorithm
was changed, and no performance improvement is claimed where the code is
identical — the wins are correctness (77.8% → 100% tests), lint (59 → 0),
coverage, and CI that actually runs.
