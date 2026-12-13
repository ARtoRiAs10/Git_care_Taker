#!/usr/bin/env python
"""Reproducible micro-benchmarks (no network, no API keys needed).

Usage (from git-repo-caretaker/):
    python benchmarks/bench.py [--repeat N] [--out results.json]

Measures: import time, /health latency (TestClient), webhook HMAC verify
throughput, README similarity throughput, dependency-parsing throughput.
"""

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def bench(fn, repeat, warmup=5):
    for _ in range(warmup):
        fn()
    times = []
    for _ in range(repeat):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    ms = [t * 1000 for t in times]
    return {
        "mean_ms": round(statistics.mean(ms), 4),
        "median_ms": round(statistics.median(ms), 4),
        "p95_ms": round(sorted(ms)[max(0, int(len(ms) * 0.95) - 1)], 4),
        "ops_per_sec": round(1000 / statistics.mean(ms), 1) if statistics.mean(ms) else None,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeat", type=int, default=200)
    ap.add_argument("--out")
    args = ap.parse_args()
    r = args.repeat
    out = {}

    t0 = time.perf_counter()
    import app as app_mod

    out["import_app_s"] = round(time.perf_counter() - t0, 4)

    from fastapi.testclient import TestClient

    client = TestClient(app_mod.app, raise_server_exceptions=False)
    out["health_endpoint"] = bench(lambda: client.get("/health"), r)
    out["unknown_endpoint_404"] = bench(lambda: client.get("/nope"), r)

    import dependency_bot
    import readme_bot

    sample_a = " ".join(f"word{i % 50}" for i in range(2000))
    sample_b = " ".join(f"word{i % 50}" for i in range(1900)) + " extra tokens here"
    out["readme_similarity_2k_words"] = bench(lambda: readme_bot._levenshtein_ratio(sample_a, sample_b), r)

    req = "\n".join(f"pkg{i}==1.2.3" for i in range(200))
    out["parse_requirements_200"] = bench(lambda: dependency_bot._parse_requirements_txt(req), r)
    out["normalize_version"] = bench(lambda: dependency_bot._normalize_version(">=2.28,<3.0"), r)

    import repo_scanner
    tree = [{"path": f"src/mod{i}/file{i}.py", "size": 1000} for i in range(500)] + [
        {"path": "requirements.txt", "size": 200},
        {"path": "app.py", "size": 500},
        {"path": "README.md", "size": 900},
    ]
    paths = {e["path"] for e in tree}
    manifests = {"requirements.txt": "fastapi\nlangchain\n"}

    def _scan_once():
        detected = repo_scanner.classify(paths, manifests)
        findings = repo_scanner.audit(tree, manifests, {"app.py": "os.getenv('X')"}, "# readme " * 100)
        value, grade = repo_scanner.score(findings)
        return detected, value, grade

    out["scan_synthetic_503_files"] = bench(_scan_once, r)

    payload = b'{"action":"opened"}'
    sig = "sha256=" + "0" * 64
    out["webhook_verify_reject"] = bench(lambda: app_mod._verify_signature(payload, sig), r)

    print(json.dumps(out, indent=2))
    if args.out:
        Path(args.out).write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
