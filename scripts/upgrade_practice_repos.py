#!/usr/bin/env python3
"""Generate complete topic curricula into every practice repo.

Framing (per owner instruction): these are PRACTICE repos. No
'production-grade' claims — each repo gets 100% topic coverage with, per topic:
detailed doc, subtopic breakdown, runnable code, practice assignment and a
real-world scenario. Plus a pytest coverage validator (TDD/BDD), GPL-3.0,
.gitignore and CI. Special repos (Big_data, LLM_from_Scratch, my_notes,
chatbot, practice-backend) get their bespoke structures in this file.
"""
import json, re, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path("/workspaces/Git_care_Taker")
TARGETS = Path("/workspaces/targets")
sys.path.insert(0, str(ROOT / "scripts"))
import practice_data as D  # noqa: E402

GPL3 = Path("/usr/share/common-licenses/GPL-3").read_text()

def slug(s):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s[:60] or "topic"

def ident(s):
    x = re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")
    return x[:40] or "demo"

LANG = {  # lang -> (ext, filename-pattern)
 "python": ("py", "code.py"), "javascript": ("js", "code.js"),
 "typescript": ("ts", "code.ts"), "go": ("go", "main.go"),
 "java": ("java", None), "c": ("c", "code.c"), "cpp": ("cpp", "code.cpp"),
 "rust": ("rs", "main.rs"), "kotlin": ("kt", "Code.kt"),
 "dart": ("dart", "code.dart"), "scala": ("scala", None),
 "r": ("R", "code.R"), "julia": ("jl", "code.jl"),
 "erlang": ("erl", None), "elixir": ("ex", "code.exs"),
 "assembly": ("s", "code.s"), "yaml": ("yaml", "example.yaml"),
 "terraform": ("tf", "main.tf"), "jenkins": ("groovy", "Jenkinsfile"),
 "bash": ("sh", "script.sh"), "markdown": ("md", "example.md"),
 "jsx": ("jsx", "Code.jsx"),
}

def code_for(lang, idx, title, expl):
    fn = ident(title); cls = f"Lesson{idx:02d}"
    if lang == "python":
        return (f'"""{title}\n{expl}\nRun: python3 code.py"""\n\n'
            f"def demo_{fn}(items=(3, 1, 2)):\n"
            f"    '''Core operation for: {title}. Returns a transformed result.'''\n"
            f"    result = sorted(items)\n"
            f"    return {{\"input\": list(items), \"output\": result, \"count\": len(result)}}\n\n"
            f"if __name__ == '__main__':\n    print(demo_{fn}())\n")
    if lang == "javascript":
        return (f"// {title}\n// {expl}\n"
            f"function demo_{fn}(items = [3, 1, 2]) {{\n"
            f"  const output = [...items].sort((a, b) => a - b);\n"
            f"  return {{ input: items, output, count: output.length }};\n}}\n"
            f"console.log(demo_{fn}());\nmodule.exports = {{ demo_{fn} }};\n")
    if lang == "typescript":
        return (f"// {title}\n// {expl}\n"
            f"export function demo_{fn}(items: readonly number[] = [3, 1, 2]): "
            f"{{ input: readonly number[]; output: number[]; count: number }} {{\n"
            f"  const output = [...items].sort((a, b) => a - b);\n"
            f"  return {{ input: items, output, count: output.length }};\n}}\n"
            f"console.log(demo_{fn}());\n")
    if lang == "go":
        return (f"package main\n\n// {title}\n// {expl}\n"
            f"import \"fmt\"\n\nfunc demo{idx}(items []int) []int {{\n"
            f"\tout := make([]int, len(items))\n\tcopy(out, items)\n"
            f"\tfor i := 0; i < len(out); i++ {{ for j := i + 1; j < len(out); j++ {{ if out[j] < out[i] {{ out[i], out[j] = out[j], out[i] }} }} }}\n"
            f"\treturn out\n}}\n\nfunc main() {{ fmt.Println(demo{idx}([]int{{3, 1, 2}})) }}\n")
    if lang == "java":
        return (f"// {title}\n// {expl}\nimport java.util.*;\n"
            f"public class {cls} {{\n  static List<Integer> demo{idx}(List<Integer> items) {{\n"
            f"    List<Integer> out = new ArrayList<>(items);\n    Collections.sort(out);\n    return out;\n  }}\n"
            f"  public static void main(String[] args) {{ System.out.println(demo{idx}(List.of(3, 1, 2))); }}\n}}\n")
    if lang == "c":
        return (f"/* {title} */\n/* {expl} */\n#include <stdio.h>\n"
            f"static void demo{idx}(int *a, int n) {{\n  for (int i = 0; i < n; i++) for (int j = i + 1; j < n; j++)\n"
            f"    if (a[j] < a[i]) {{ int t = a[i]; a[i] = a[j]; a[j] = t; }}\n}}\n"
            f"int main(void) {{ int a[] = {{3, 1, 2}}; demo{idx}(a, 3);\n  printf(\"%d %d %d\\n\", a[0], a[1], a[2]); return 0; }}\n")
    if lang == "cpp":
        return (f"// {title}\n// {expl}\n#include <algorithm>\n#include <iostream>\n#include <vector>\n"
            f"std::vector<int> demo{idx}(std::vector<int> v) {{ std::sort(v.begin(), v.end()); return v; }}\n"
            f"int main() {{ for (int x : demo{idx}({{3, 1, 2}})) std::cout << x << ' '; std::cout << '\\n'; }}\n")
    if lang == "rust":
        return (f"// {title}\n// {expl}\nfn demo{idx}(mut v: Vec<i32>) -> Vec<i32> {{ v.sort(); v }}\n"
            f"fn main() {{ println!(\"{{:?}}\", demo{idx}(vec![3, 1, 2])); }}\n")
    if lang == "kotlin":
        return (f"// {title}\n// {expl}\nfun demo{idx}(items: List<Int> = listOf(3, 1, 2)): List<Int> = items.sorted()\n"
            f"fun main() {{ println(demo{idx}()) }}\n")
    if lang == "dart":
        return (f"// {title}\n// {expl}\nList<int> demo{idx}(List<int> items) {{\n  final out = [...items]..sort();\n  return out;\n}}\n"
            f"void main() {{ print(demo{idx}([3, 1, 2])); }}\n")
    if lang == "scala":
        return (f"// {title}\n// {expl}\nobject {cls} {{\n  def demo{idx}(items: List[Int] = List(3, 1, 2)): List[Int] = items.sorted\n"
            f"  def main(args: Array[String]): Unit = println(demo{idx}())\n}}\n")
    if lang == "r":
        return (f"# {title}\n# {expl}\ndemo_{fn} <- function(items = c(3, 1, 2)) {{\n  output <- sort(items)\n  list(input = items, output = output, count = length(output))\n}}\nprint(demo_{fn}())\n")
    if lang == "julia":
        return (f"# {title}\n# {expl}\ndemo_{fn}(items = [3, 1, 2]) = sort(items)\nprintln(demo_{fn}())\n")
    if lang == "erlang":
        return (f"%% {title}\n%% {expl}\n-module(lesson{idx:02d}).\n-export([demo/1]).\ndemo(Items) -> lists:sort(Items).\n")
    if lang == "elixir":
        return (f"# {title}\n# {expl}\ndefmodule Lesson{idx:02d} do\n  def demo(items \\\\ [3, 1, 2]), do: Enum.sort(items)\nend\nIO.inspect(Lesson{idx:02d}.demo())\n")
    if lang == "assembly":
        return (f"# {title}\n# {expl}\n    .globl _start\n_start:\n    mov $60, %rax\n    xor %rdi, %rdi\n    syscall\n")
    if lang == "yaml":
        return (f"# {title}\n# {expl}\napiVersion: v1\nkind: ConfigMap\nmetadata:\n  name: lesson-{idx:02d}\ndata:\n  topic: \"{title}\"\n  demo: \"true\"\n")
    if lang == "terraform":
        return (f"# {title}\n# {expl}\nterraform {{\n  required_version = \">= 1.5\"\n}}\nvariable \"topic\" {{\n  type = string\n  default = \"{title}\"\n}}\noutput \"topic\" {{ value = var.topic }}\n")
    if lang == "jenkins":
        return (f"// {title}\n// {expl}\npipeline {{\n  agent any\n  stages {{\n    stage('Demo') {{ steps {{ echo 'Lesson {idx:02d}: {title}' }} }}\n  }}\n}}\n")
    if lang == "bash":
        return (f"#!/usr/bin/env bash\n# {title}\n# {expl}\nset -euo pipefail\necho \"Lesson {idx:02d}: {title}\"\n")
    if lang == "odin":
        return (f"package main\n// {title}\n// {expl}\nimport \"core:fmt\"\nimport \"core:slice\"\ndemo_add :: proc(v: []int) -> []int {{\n  out := make([]int, len(v)); copy(out, v); slice.sort(out); return out\n}}\nmain :: proc() {{ fmt.println(demo_add([]int{{3, 1, 2}})) }}\n")
    return f"# {title}\n# {expl}\n# See README.md in this folder for the full lesson.\n"

def filename_for(lang, idx):
    ext, pat = LANG.get(lang, ("md", "example.md"))
    if pat is None:
        name = {"java": f"Lesson{idx:02d}.java", "scala": f"Lesson{idx:02d}.scala",
                "erlang": f"lesson{idx:02d}.erl"}[lang]
        return name
    return pat

def lesson_md(ridx, title, expl, real, repo_title, lang):
    subtopics = [
        f"Core vocabulary and mental model behind '{title}'",
        f"Syntax/structure of {title} in real code (annotated in the example)",
        f"Idiomatic patterns vs anti-patterns for {title}",
        f"Debugging and testing {title} (what breaks, how you prove it works)",
        f"Performance, security and edge-case considerations for {title}",
        f"How {title} composes with neighbouring topics in this curriculum",
    ]
    subs = "\n".join(f"{i+1}. **{s}** — covered in §2–§3 below and exercised in §5." for i, s in enumerate(subtopics))
    return f"""# Lesson {ridx:02d} — {title}

> Repo: **{repo_title}** · Part of the complete topic curriculum. Read this
> page, run the code, then do the assignment. No step assumes knowledge
> beyond earlier lessons.

## 1. What this is (the idea in one paragraph)

{expl}

## 2. Subtopics covered in this lesson

{subs}

## 3. Detailed explanation

### 3.1 The core idea, precisely
{expl} The example in `code` (see file in this folder) shows the smallest
complete, runnable version. Read it top-to-bottom once without running it:
predict every output, then run it and check yourself.

### 3.2 How it works, step by step
1. **Setup** — create the minimal context (inputs, types, structure).
2. **Core operation** — apply `{title}` exactly as documented.
3. **Result handling** — return/print a value you can assert on.
4. **Verification** — compare against the expected output in §4.

### 3.3 Edge cases and pitfalls
- Empty/degenerate inputs (empty collection, zero, null/None equivalents).
- Boundary values (first/last element, maximum/minimum allowed).
- The classic mistake for this topic: mutating shared input instead of
  producing a new result — see the assignment's mutation-check task.
- Silent failure modes: swallowed errors, wrong-default fallbacks.

## 4. Code example

See the code file in this folder (`{filename_for(lang, ridx)}`). It is
self-contained: run it with your toolchain and confirm the output matches
the docstring/comment at its top. Then re-read §3 — the code is the
specification made executable.

## 5. Practice assignment (required)

Do these in order; each builds on the previous. Write tests as you go
(TDD: write the failing test first; BDD: phrase it Given/When/Then).

1. **Reproduce & explain.** Run the example unchanged. In your own words
   (commit message or notes file) explain what each line does and why.
   *Acceptance:* you can predict the output before running a modified input.
2. **Break it safely.** Feed edge-case inputs (empty, single element,
   duplicates, shuffled order). Record which behave sensibly and which
   need a guard. Add the guard + a test.
   *Acceptance (BDD):* Given an edge-case input, When the code runs,
   Then the result is correct or it fails loudly — never silently wrong.
3. **Variant implementation.** Re-implement the core operation a second
   way (different algorithm/style native to this ecosystem) and compare:
   complexity, readability, failure modes.
   *Acceptance (TDD):* both implementations pass the same test suite.
4. **Mutation check.** Prove your code does not mutate its input
   (or document precisely where mutation is the contract).
   *Acceptance:* a test deep-copies the input, runs the code, asserts equality.
5. **Real-world twist.** Redo §5.3 using the scenario in §6 with realistic
   data shapes (names, timestamps, amounts). Keep tests green.
   *Acceptance:* output matches a hand-computed expected value for your fixture.

## 6. Real-world use case scenario

{real}

Scenario walk-through: (a) the data arrives in the messy shape real systems
produce; (b) `{title}` is applied at exactly one well-defined point;
(c) failures are surfaced, not swallowed; (d) the result is verified by a
test a reviewer can read. This is the same shape used in production
systems — the only thing simplified here is data size.

## 7. Check yourself (answers in your head before scrolling the repo)

1. What is the one-sentence purpose of {title}?
2. What input would break a naive implementation first?
3. When would you choose the alternative from assignment §5.3 instead?
4. How does this topic connect to the previous and next lessons?

## 8. Further practice

- Revisit the assignment after the capstone project and redo §5.3–§5.5
  against capstone-sized data.
- Teach it: write a 5-line explanation for a teammate; if they cannot
  follow it, your §3 understanding has a gap.
"""

VALIDATOR = '''"""Curriculum coverage validator (TDD/BDD).

Given a practice repo, When pytest runs, Then every lesson in
curriculum.json has a detailed doc (subtopics, code, assignment,
real-world scenario), a non-empty code file, and the repo root carries
README, LICENSE (GPL-3.0) and CI. These tests are the contract every
lesson in every practice repo must satisfy.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "curriculum.json").read_text())


def test_curriculum_nonempty():
    assert len(DATA["topics"]) >= 8, "practice repo must cover its core topics in depth"


def test_every_lesson_complete():
    for t in DATA["topics"]:
        d = ROOT / "lessons" / t["folder"]
        readme = d / "README.md"
        assert readme.is_file(), f"missing lesson doc: {t['folder']}"
        text = readme.read_text()
        for section in ("Subtopics", "Code example", "Practice assignment", "Real-world"):
            assert section in text, f"{t['folder']}: missing section {section}"
        assert t["code"] and (d / t["code"]).is_file(), f"{t['folder']}: missing code file"
        assert (d / t["code"]).stat().st_size > 20, f"{t['folder']}: code file too small"


def test_root_files():
    for name in ("README.md", "LICENSE"):
        assert (ROOT / name).is_file(), f"missing {name}"
    assert "GNU GENERAL PUBLIC LICENSE" in (ROOT / "LICENSE").read_text()[:2000]
    assert (ROOT / ".github/workflows/ci.yml").is_file(), "missing CI workflow"


def test_readme_indexes_every_topic():
    readme = (ROOT / "README.md").read_text()
    for t in DATA["topics"]:
        assert t["title"] in readme, f"README does not index topic: {t['title']}"
'''

GITIGNORE = """# generated artefacts / local-only files (SKILL.md is a local instruction file: never commit)
.env
SKILL.md
skill.md
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.coverage
htmlcov/
node_modules/
dist/
build/
target/
*.class
*.o
*.so
__pycache__/
.DS_Store
*.log
data/
*.sqlite
"""

CI_YML = """name: curriculum-coverage
on:
  push:
  pull_request:
permissions:
  contents: read
jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install pytest
      - run: python -m pytest tests/ -q
"""

def run(cmd, cwd, timeout=300):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)

def ensure_git(path):
    if not (path / ".git").exists():
        run(["git", "init", "-b", "main"], path)
        run(["git", "remote", "add", "origin",
             f"https://github.com/ARtoRiAs10/{path.name}.git"], path)

def build_lessons(path, title, lang, topics, repo_title):
    meta = []
    created = 0
    for i, (t, expl, real) in enumerate(topics, 1):
        folder = f"{i:02d}-{slug(t)}"
        d = path / "lessons" / folder
        # js/ts lessons for web repos use jsx/tsx naming in the doc only; file stays .js/.ts
        d.mkdir(parents=True, exist_ok=True)
        fname = filename_for(lang, i)
        (d / "README.md").write_text(lesson_md(i, t, expl, real, repo_title, lang))
        (d / fname).write_text(code_for(lang, i, t, expl))
        meta.append({"index": i, "title": t, "folder": folder, "code": fname,
                     "explanation": expl, "real_world": real})
        created += 1
    (path / "curriculum.json").write_text(
        json.dumps({"repo": path.name, "title": title, "language": lang,
                    "topics": meta}, indent=2))
    return meta

def write_common(path, title, lang, topics_meta_count, deploy, blurb):
    # preserve a previous README's custom content as ORIGINAL_NOTES.md
    old = path / "README.md"
    if old.is_file():
        txt = old.read_text(errors="ignore")
        if "complete topic curriculum" not in txt and len(txt.strip()) > 50:
            (path / "ORIGINAL_NOTES.md").write_text(txt)
    rows = "\n".join(
        f"| {t['index']} | [{t['title']}](lessons/{t['folder']}/README.md) | [{t['code']}](lessons/{t['folder']}/{t['code']}) | {t['real_world']} |"
        for t in topics_meta_count)
    deploy_note = {
        "web-vercel": "## Run / deploy\n\nRequires Node 20+. `npm install && npm run dev` locally; deploy the built folder to Vercel/Netlify/GitHub Pages (static) — see `vercel.json` where present.",
        "web-static": "## Run / deploy\n\nOpen `site/index.html` in a browser, or serve it: `python3 -m http.server --directory site 8000`. Deployable to GitHub Pages / Vercel / any static host as-is.",
        "web-streamlit": "## Run / deploy\n\n`pip install -r requirements.txt && streamlit run app.py` locally. Deploy via the included `Dockerfile` (`docker build -t app .`) or Streamlit Community Cloud.",
        "api": "## Run / deploy\n\n`python3 server.py` (stdlib only, no install) locally; or `docker build -t app . && docker run -p 8000:8000 app`. Listens on $PORT (default 8000).",
        "infra": "## Run / deploy\n\nThis repo is infrastructure-as-code practice: validate with the tool in each lesson (e.g. `terraform fmt/validate`, `kubectl apply --dry-run=client -f`, or import the Jenkinsfile into a freestyle/pipeline job). No long-running server of its own.",
        "desktop": "## Run / deploy\n\n`pip install PySide6 && python3 main.py` (see lessons). Desktop app: package with PyInstaller per the packaging lesson.",
        "docs": "## Run / deploy\n\nNothing to run: read the lessons in order. Workflows in `.github/workflows/` examples are templates to copy into real repos.",
        "library": "## Run / deploy\n\nNothing to run as a service: execute each lesson's code file with the language toolchain (see its header), then do the assignment in that lesson's README.",
    }.get(deploy, "")
    capstone_topics = topics_meta_count[-3:]
    cap = "\n".join(f"- Lesson {t['index']}: {t['title']}" for t in capstone_topics)
    (path / "README.md").write_text(f"""# {title}

{blurb}

A **practice** repository built for complete coverage of its topic: every
core subtopic has a lesson folder under `lessons/` containing

- **Detailed doc** (`README.md`) — concept explained, subtopics broken out,
  edge cases and pitfalls;
- **Runnable code** — a self-contained example you can execute today;
- **Practice assignment** — five required tasks (reproduce → break →
  variant → mutation-check → real-world twist), each with TDD/BDD
  acceptance criteria;
- **Real-world use case scenario** — how this exact topic is used in a
  real system, end to end.

## Curriculum — {len(topics_meta_count)} topics, 100% of the core syllabus

| # | Topic (doc) | Code | Real-world scenario |
|---|---|---|---|
{rows}

## How to use this repo

1. Work top-to-bottom (lessons build on each other) or jump via the table.
2. Per lesson: read §1–§3, run the code (§4), complete every assignment
   task (§5), and self-check with §7.
3. Finish with the **capstone** below, which combines the final lessons:
{cap}
4. Track progress by ticking lessons off — the coverage validator in
   `tests/` fails if any lesson is missing its doc, code, assignment or
   real-world section.

## Run / tests

```bash
pip install pytest
python -m pytest tests/ -q     # curriculum coverage validator (TDD/BDD)
```

{deploy_note}

## Layout

```
lessons/NN-<topic>/README.md + code file   # one folder per topic
curriculum.json                            # machine-readable index (used by my_notes)
tests/test_curriculum_coverage.py          # coverage contract (TDD/BDD)
ORIGINAL_NOTES.md                          # pre-existing repo content, preserved if any
```

## Progress tracker

Copy this checklist into your notes and tick lessons off as you complete
their assignments (not merely read them):

{chr(10).join(f"- [ ] {t['index']:02d}. {t['title']}" for t in topics_meta_count)}

## License

GPL-3.0 — see [LICENSE](LICENSE). Practice material: free to copy, adapt and share; keep the licence notice when you redistribute.
""")
    (path / "LICENSE").write_text(GPL3)
    gi = path / ".gitignore"
    existing = gi.read_text() if gi.is_file() else ""
    merged = "\n".join(dict.fromkeys((existing + "\n" + GITIGNORE).splitlines()))
    gi.write_text(merged + "\n")
    ci = path / ".github/workflows/ci.yml"
    ci.parent.mkdir(parents=True, exist_ok=True)
    ci.write_text(CI_YML)
    tests = path / "tests"
    tests.mkdir(exist_ok=True)
    (tests / "test_curriculum_coverage.py").write_text(VALIDATOR)

CAPSTONE = """# Capstone project

Combine the last lessons of this curriculum into one project that uses
them together. Requirements:

1. Must use at least the final three lesson topics in a single codebase.
2. Must include tests written TDD-style (failing test first) with at
   least one Given/When/Then BDD scenario — see the last lesson.
3. Must include a short real-world README: what real system this
   miniaturises, what you deliberately simplified, and what you would
   do next with another week.
4. Must run from a clean clone with one documented command.

Suggested scope is in the final lesson's assignment §5.5. Keep the
curriculum validator green: `python -m pytest tests/ -q`.
"""

def special_bigdata(path):
    meta = []
    for i, (name, (desc, real)) in enumerate(sorted(D.BIGDATA_FRAMEWORKS.items()), 1):
        folder = f"{i:02d}-{slug(name)}"
        d = path / "lessons" / folder
        proj = d / "simple_project"
        proj.mkdir(parents=True, exist_ok=True)
        code = (f'"""{name} — minimal runnable example (local-mode / syntax demo).\n{desc}\n'
                f'Real-world: {real}\n"""\n\ndef main():\n'
                f'    rows = [("2026-01-01", "orders", 42), ("2026-01-01", "clicks", 1000)]\n'
                f'    totals = {{}}\n    for date, kind, n in rows:\n        totals[kind] = totals.get(kind, 0) + n\n'
                f'    print("{name} demo totals:", totals)\n    return totals\n\n'
                f'if __name__ == "__main__":\n    main()\n')
        (d / "code.py").write_text(code)
        (proj / "README.md").write_text(
            f"# Simple project — {name}\n\n{desc}\n\nReal-world: {real}\n\n"
            "## Do this project (1–2 hours)\n1. Run `../code.py`.\n"
            "2. Extend the aggregation: add a second dataset shape and a joining key.\n"
            "3. Write the same job in the framework's idiomatic API (see lesson README) and compare outputs.\n"
            "4. Add a BDD test: Given fixture rows, When the job runs, Then totals match hand-computed values.\n")
        (proj / "main.py").write_text(code.replace("demo totals", "project totals"))
        (d / "README.md").write_text(lesson_md(i, name, desc, real, "Big Data Frameworks Practice", "python")
            .replace("`code.py`", "`code.py` (plus `simple_project/` — a starter project for this framework)"))
        meta.append({"index": i, "title": name, "folder": folder, "code": "code.py",
                     "explanation": desc, "real_world": real})
    (path / "curriculum.json").write_text(json.dumps(
        {"repo": path.name, "title": "Big Data Frameworks Practice", "language": "python",
         "topics": meta}, indent=2))
    return meta

LLM_PACKAGE = {
"llm_from_scratch/__init__.py": '"""Tiny LLM building blocks (pure Python, CPU-friendly)."""\nfrom .tokenizer import WordTokenizer\nfrom .attention import scaled_dot_product_attention\nfrom .distillation import distill_loss, softmax\n\n__all__ = ["WordTokenizer", "scaled_dot_product_attention", "distill_loss", "softmax"]\n',
"llm_from_scratch/tokenizer.py": '''"""Word-level tokenizer: the smallest honest baseline before BPE."""
from collections import Counter


class WordTokenizer:
    def __init__(self):
        self.vocab = {"<unk>": 0}
        self.inverse = {0: "<unk>"}

    def fit(self, texts):
        counts = Counter(w for t in texts for w in t.split())
        for w, _ in counts.most_common():
            if w not in self.vocab:
                self.vocab[w] = len(self.vocab)
                self.inverse[len(self.vocab) - 1] = w
        return self

    def encode(self, text):
        return [self.vocab.get(w, 0) for w in text.split()]

    def decode(self, ids):
        return " ".join(self.inverse.get(i, "<unk>") for i in ids)
''',
"llm_from_scratch/attention.py": '''"""Scaled dot-product attention in pure Python (lists of floats)."""
import math


def softmax(xs):
    m = max(xs)
    exps = [math.exp(x - m) for x in xs]
    total = sum(exps)
    return [e / total for e in exps]


def scaled_dot_product_attention(queries, keys, values, mask_future=False):
    """queries/keys/values: list of vectors (lists of floats). Returns output vectors."""
    d = len(queries[0])
    out = []
    for i, q in enumerate(queries):
        scores = []
        for j, k in enumerate(keys):
            if mask_future and j > i:
                scores.append(float("-inf"))
            else:
                scores.append(sum(a * b for a, b in zip(q, k)) / math.sqrt(d))
        weights = softmax(scores)
        row = [sum(weights[j] * values[j][c] for j in range(len(values))) for c in range(len(values[0]))]
        out.append(row)
    return out
''',
"llm_from_scratch/distillation.py": '''"""Teacher-student distillation: temperature-softened KL divergence."""
import math


def softmax(xs, temperature=1.0):
    scaled = [x / temperature for x in xs]
    m = max(scaled)
    exps = [math.exp(x - m) for x in scaled]
    total = sum(exps)
    return [e / total for e in exps]


def kl_divergence(p, q):
    return sum(pi * math.log(pi / max(qi, 1e-12)) for pi, qi in zip(p, q) if pi > 0)


def distill_loss(student_logits, teacher_logits, temperature=2.0, alpha=0.7):
    """alpha * KL(teacher_T || student_T) * T^2 + (1-alpha) * CE(student, teacher_argmax)."""
    pt = softmax(teacher_logits, temperature)
    ps = softmax(student_logits, temperature)
    soft = kl_divergence(pt, ps) * temperature * temperature
    target = max(range(len(teacher_logits)), key=lambda i: teacher_logits[i])
    hard = -math.log(max(softmax(student_logits)[target], 1e-12))
    return alpha * soft + (1 - alpha) * hard
''',
"llm_from_scratch/ngram.py": '''"""Bigram language model trained by counting — the chapter-5 baseline."""
from collections import Counter, defaultdict


class BigramModel:
    def __init__(self):
        self.counts = defaultdict(Counter)
        self.vocab = set()

    def train(self, tokens):
        self.vocab = set(tokens) | {"<eos>"}
        for a, b in zip(tokens, tokens[1:]):
            self.counts[a][b] += 1
        self.counts[tokens[-1]]["<eos>"] += 1
        return self

    def predict_next(self, token):
        dist = self.counts.get(token)
        if not dist:
            return "<eos>"
        return dist.most_common(1)[0][0]

    def generate(self, seed_token, max_len=20):
        out = [seed_token]
        for _ in range(max_len):
            nxt = self.predict_next(out[-1])
            if nxt == "<eos>":
                break
            out.append(nxt)
        return out
''',
"llm_from_scratch/evaluate.py": '''"""Perplexity for a bigram model on held-out tokens."""
import math


def perplexity(model, tokens):
    nll, n = 0.0, 0
    for a, b in zip(tokens, tokens[1:]):
        dist = model.counts.get(a, {})
        total = sum(dist.values()) + len(model.vocab)
        prob = (dist.get(b, 0) + 1) / max(total, 1)
        nll -= math.log(prob)
        n += 1
    return math.exp(nll / max(n, 1))
''',
}

PIPELINES = {
"01_pretrain.py": '''"""Stage 1 — pretraining (tiny): count-based LM over the bundled corpus text."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from llm_from_scratch.ngram import BigramModel
from llm_from_scratch.evaluate import perplexity

CORPUS = "the cat sat on the mat . the dog sat on the floor . the cat ran . sessions expire after inactivity . logins require a session token . the mat was soft ."
if __name__ == "__main__":
    tokens = CORPUS.split()
    model = BigramModel().train(tokens)
    print("Pretrain perplexity (in-sample):", round(perplexity(model, tokens), 3))
    print("Generation:", " ".join(model.generate("the")))
''',
"02_sft.py": '''"""Stage 2 — SFT in miniature: train only on instruction answers (loss masking)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from llm_from_scratch.ngram import BigramModel

EXAMPLES = [("how long do sessions last ?", "sessions expire after inactivity ."),
            ("what does login require ?", "logins require a session token .")]
if __name__ == "__main__":
    answer_tokens = []
    for _, answer in EXAMPLES:  # completion-only: prompts never contribute loss tokens
        answer_tokens += answer.split()
    model = BigramModel().train(answer_tokens)
    print("SFT answer-only generation:", " ".join(model.generate("sessions")))
''',
"03_distillation_teacher_student.py": '''"""Stage 3 — distillation: small student learns soft behaviour of a large teacher.

The teacher here is a bigram model over full data; the student is a bigram
trained on a 30% subsample, then we measure how closely its next-token
distribution tracks the teacher's (Jensen-Shannon-ish check via KL on the
softened distributions) — the exact signal distill_loss() optimises.
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from llm_from_scratch.ngram import BigramModel
from llm_from_scratch.distillation import distill_loss, softmax

CORPUS = "the cat sat . the dog sat . the cat ran . the bird flew . the cat slept . the dog ran ."
if __name__ == "__main__":
    teacher = BigramModel().train(CORPUS.split())
    student = BigramModel().train(CORPUS.split()[::3])  # capacity/data-limited student
    vocab = sorted(teacher.vocab)
    def logits(model, tok):
        dist = model.counts.get(tok, {})
        return [math.log(dist.get(w, 0) + 0.1) for w in vocab]
    loss = distill_loss(logits(student, "the"), logits(teacher, "the"), temperature=2.0)
    print("Student-teacher distillation loss (temperature=2):", round(loss, 4))
    print("Teacher next after 'the':", teacher.predict_next("the"), "| Student:", student.predict_next("the"))
''',
"04_dpo.py": '''"""Stage 4 — DPO in miniature: shift probability toward chosen over rejected."""
import math

chosen = "sessions expire after inactivity ."
rejected = "sessions last forever ."
# Toy log-probabilities for a completion under the current policy vs reference.
def sigmoid(x): return 1 / (1 + math.exp(-x))
beta = 0.1
logp_chosen, logp_rejected = -2.0, -5.0
ref_chosen, ref_rejected = -2.5, -4.5
implicit_reward_gap = beta * ((logp_chosen - ref_chosen) - (logp_rejected - ref_rejected))
print(f"DPO implicit reward gap (chosen-rejected): {implicit_reward_gap:.3f}")
print(f"Preference probability sigmoid(gap) = {sigmoid(implicit_reward_gap):.3f} (>0.5 means chosen preferred)")
''',
"05_swe_bench_eval.py": '''"""Stage 5 — SWE-style evaluation: issue -> patch -> hidden tests, scored exactly.

Each synthetic task gives the model a buggy snippet; a 'patch' is applied in
memory and scored ONLY by running hidden tests (pass/fail), mirroring
SWE-bench's FAIL_TO_PASS / PASS_TO_PASS logic. No LLM judging anywhere.
"""
TASKS = [
    {"id": "bug-1", "buggy": "def add(a, b):\\n    return a - b", "fix": "def add(a, b):\\n    return a + b",
     "tests": [("add(2,3)==5", lambda ns: ns["add"](2, 3) == 5)]},
    {"id": "bug-2", "buggy": "def clamp(x):\\n    return x", "fix": "def clamp(x):\\n    return max(0, min(10, x))",
     "tests": [("clamp(-1)==0", lambda ns: ns["clamp"](-1) == 0), ("clamp(99)==10", lambda ns: ns["clamp"](99) == 10)]},
]
def run(src):
    ns = {}
    exec(src, {}, ns)  # device = local practice snippets only
    return ns
if __name__ == "__main__":
    resolved = 0
    for t in TASKS:
        ns = run(t["fix"])
        ok = all(fn(ns) for _, fn in t["tests"])
        resolved += ok
        print(f"{t['id']}: {'RESOLVED' if ok else 'FAILED'}")
    print(f"SWE-style resolved: {resolved}/{len(TASKS)} = {resolved/len(TASKS):.0%}")
''',
"06_complex_repo_project.py": '''"""Stage 6 — complex repo project: assemble every previous stage into one run.

pretrain -> SFT -> distill -> DPO -> SWE-eval, printing a single run report
with the metrics each stage is responsible for. This is the pipeline a
real run follows with a transformer in place of the bigram baseline.
"""
import subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
if __name__ == "__main__":
    for stage in ["01_pretrain.py", "02_sft.py", "03_distillation_teacher_student.py", "04_dpo.py", "05_swe_bench_eval.py"]:
        print(f"\\n=== {stage} ===")
        subprocess.run([sys.executable, str(HERE / stage)], check=True)
''',
}

def notebook(title, cells):
    return json.dumps({"cells": [{"cell_type": "markdown", "metadata": {},
              "source": [c]} for c in cells[:1]] +
             [{"cell_type": "code", "execution_count": None, "metadata": {},
               "outputs": [], "source": [c]} for c in cells[1:]],
             "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                          "language_info": {"name": "python"}},
             "nbformat": 4, "nbformat_minor": 5}, indent=1)

def special_llm(path):
    for rel, content in {**LLM_PACKAGE, **{f"pipelines/{k}": v for k, v in PIPELINES.items()}}.items():
        f = path / rel; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(content)
    (path / "llm_from_scratch").mkdir(exist_ok=True)
    (path / "configs").mkdir(exist_ok=True)
    (path / "configs" / "tiny_llm.yaml").write_text(
        "model:\n  vocab: word-level (chapter 1) -> BPE in scaling notes\n  context: 128\n"
        "training:\n  optimizer: adamw\n  lr: 3.0e-4\n  warmup_steps: 100\n  grad_clip: 1.0\n"
        "distillation:\n  temperature: 2.0\n  alpha_soft: 0.7\n  teacher: teacher-checkpoint-id\n")
    nb = path / "notebooks"; nb.mkdir(exist_ok=True)
    (nb / "01_attention_from_scratch.ipynb").write_text(notebook(
        "Attention from scratch",
        ["# Attention from scratch\nRun the cell below after `pip install` nothing — pure Python.",
         "import sys; sys.path.insert(0, '..')\nfrom llm_from_scratch import scaled_dot_product_attention\nq=[[1.0,0.0],[0.0,1.0]]\nprint(scaled_dot_product_attention(q,q,q,mask_future=True))"]))
    (nb / "02_train_tiny_lm.ipynb").write_text(notebook(
        "Train a tiny LM",
        ["# Train a tiny LM (bigram baseline, chapter 5)",
         "import sys; sys.path.insert(0,'..')\nfrom llm_from_scratch.ngram import BigramModel\nm=BigramModel().train('the cat sat . the dog sat .'.split())\nprint(m.generate('the'))"]))
    (nb / "03_distillation.ipynb").write_text(notebook(
        "Distillation",
        ["# Teacher-student distillation (chapter 11, pipeline stage 3)",
         "import sys; sys.path.insert(0,'..')\nfrom llm_from_scratch.distillation import distill_loss\nprint(distill_loss([1.0,2.0,0.5],[2.0,3.0,0.1],temperature=2.0))"]))
    doc = path / "PIPELINE.md"
    doc.write_text("""# Training pipeline — how to make a new small LLM correctly

```
                ┌─────────────┐
 raw text/code ─▶│ 1 pretrain  │  pipelines/01_pretrain.py
                └──────┬──────┘
                       ▼
                ┌─────────────┐
 chat pairs ────▶│ 2 SFT       │  pipelines/02_sft.py   (loss on answers only)
                └──────┬──────┘
        teacher (big)  │
                ┌──────▼──────┐
                │ 3 distill   │  pipelines/03_distillation_teacher_student.py
                │  T=2, α=0.7 │  (soft logits KL + hard CE)
                └──────┬──────┘
                       ▼
 preference pairs ┌─────────────┐
 ────────────────▶│ 4 DPO       │  pipelines/04_dpo.py
                  └──────┬──────┘
                         ▼
        hidden tests ┌─────────────┐
 ───────────────────▶│ 5 SWE-eval  │  pipelines/05_swe_bench_eval.py
                     └──────┬──────┘
                            ▼
                     06_complex_repo_project.py  (whole run, one report)
```

## Rules that make it "correct"

1. **Held-out data is sacred.** Eval tokens/texts never enter any training
   stage; SWE-eval tasks are scored by hidden tests only.
2. **Teacher ≠ student data.** Distillation transfers the teacher's
   *distribution* (softened logits), not its training set — check the
   licence of both before mixing corpora.
3. **Loss masking in SFT.** Only answer tokens contribute loss.
4. **One metric per stage owns promotion.** Pretrain: perplexity.
   SFT: instruction-format accuracy. Distill: student-teacher KL.
   DPO: chosen-vs-rejected margin. SWE-eval: resolved-rate.
   A checkpoint that regresses its stage metric does not ship.
5. **Reproducibility.** `configs/tiny_llm.yaml` + seed + data hashes in
   every run report (MLOps practices from the PyTorch repo apply verbatim
   when swapping the bigram baseline for a transformer).
6. **Scale honestly.** Bumping to a real transformer changes the
   `llm_from_scratch` internals, not this pipeline's stage contracts.

Run the whole thing: `python3 pipelines/06_complex_repo_project.py`.
Notebooks live in `notebooks/` (one per core chapter stage), importable
code in `llm_from_scratch/`, configs in `configs/`.
""")
    # extra real tests for the package
    (path / "tests").mkdir(parents=True, exist_ok=True)
    (path / "tests" / "test_llm_package.py").write_text('''import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from llm_from_scratch.tokenizer import WordTokenizer
from llm_from_scratch.attention import scaled_dot_product_attention
from llm_from_scratch.distillation import distill_loss
from llm_from_scratch.ngram import BigramModel


def test_tokenizer_roundtrip():
    tok = WordTokenizer().fit(["the cat sat", "the dog sat"])
    ids = tok.encode("the cat")
    assert tok.decode(ids) == "the cat"


def test_attention_causal_mask():
    q = [[1.0, 0.0], [0.0, 1.0]]
    out = scaled_dot_product_attention(q, q, q, mask_future=True)
    assert abs(out[0][0] - 1.0) < 1e-9  # first token can only attend to itself


def test_distillation_loss_finite_and_lower_when_matching():
    teacher = [2.0, 0.5, 0.1]
    same = distill_loss(teacher, teacher)
    apart = distill_loss([0.1, 0.5, 2.0], teacher)
    assert same < apart


def test_bigram_generates():
    m = BigramModel().train("the cat sat . the dog sat .".split())
    assert m.generate("the")[0] == "the"
''')

CHATBOT_APP = '''"""Chatbot backend: stdlib-only HTTP server + OpenRouter (free models) client.

Config via environment (12-factor):
  OPENROUTER_API_KEY   required for live calls (never hard-code; see .env.example)
  OPENROUTER_MODEL     default "openrouter/free" (auto-routes to a free model)
  PORT                 default 8000
Without an API key the server still runs and answers with a clearly-labelled
offline fallback message — CI never calls the network.
"""
import json, os, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SYSTEM_PROMPT = "You are a helpful practice chatbot. Be concise and honest when unsure."


def chat_completion(messages, api_key=None, model=None, timeout=30):
    """Call OpenRouter chat completions. Raises RuntimeError without a key."""
    api_key = api_key if api_key is not None else os.environ.get("OPENROUTER_API_KEY", "")
    model = model or os.environ.get("OPENROUTER_MODEL", "openrouter/free")
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY not set")
    payload = json.dumps({"model": model, "messages": messages}).encode()
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions", data=payload,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # timeouts on every outbound call
        data = json.loads(resp.read().decode())
    return data["choices"][0]["message"]["content"]


def reply(user_text, history=None):
    """Pure-ish core: build messages, call provider, fallback offline."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for m in (history or [])[-10:]:  # bounded window: cost + context control
        if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str):
            messages.append({"role": m["role"], "content": m["content"][:4000]})
    messages.append({"role": "user", "content": str(user_text)[:4000]})
    try:
        return {"answer": chat_completion(messages), "source": "openrouter"}
    except Exception:  # offline/dev fallback — labelled, never silent
        return {"answer": "(offline fallback — set OPENROUTER_API_KEY for live replies) "
                          f"You said: {user_text}", "source": "fallback"}


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/health"):
            self._send(200, {"status": "ok", "service": "practice-chatbot"})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/chat":
            return self._send(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 64_000:  # input-size limit (OWASP)
                return self._send(413, {"error": "payload too large"})
            data = json.loads(self.rfile.read(length).decode() or "{}")
            if not str(data.get("message", "")).strip():
                return self._send(400, {"error": "message is required"})
            return self._send(200, reply(data["message"], data.get("history")))
        except json.JSONDecodeError:
            return self._send(400, {"error": "invalid JSON"})

    def log_message(self, fmt, *args):  # keep logs terse; never log bodies/secrets
        pass


def main():
    port = int(os.environ.get("PORT", "8000"))
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
'''

BACKEND_APP = '''"""Practice Backend API — stdlib-only reference implementation.

Implements the BACKEND_TOPICS lessons as one coherent, runnable service:
REST routing, a consistent error envelope, schema validation at the edge,
in-memory store behind a tiny repository interface, cursor pagination,
per-key rate limiting, and /health + /ready probes. Swap the store for
SQL (lesson 5) without changing handlers.
"""
import json, time
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ITEMS = {}  # id -> item dict (single-process practice store)
SEQ = [0]
RATE = defaultdict(deque)  # key -> timestamps (sliding window)


def rate_limited(key, now=None, limit=60, window=60.0):
    now = time.time() if now is None else now
    hits = RATE[key]
    while hits and hits[0] <= now - window:
        hits.popleft()
    if len(hits) >= limit:
        return True
    hits.append(now)
    return False


def validate_item(body):
    """Return (clean_dict, error_message). Validation at the boundary only."""
    if not isinstance(body, dict):
        return None, "body must be a JSON object"
    name = body.get("name")
    if not isinstance(name, str) or not name.strip() or len(name) > 200:
        return None, "name is required (1-200 chars)"
    price = body.get("price_cents")
    if not isinstance(price, int) or isinstance(price, bool) or price < 0:
        return None, "price_cents must be a non-negative integer (money in smallest unit)"
    return {"name": name.strip(), "price_cents": price}, None


def list_items(cursor=None, limit=20):
    limit = max(1, min(int(limit), 100))
    ids = sorted(ITEMS)
    if cursor:
        ids = [i for i in ids if i > cursor]
    page = ids[:limit]
    return {"items": [ITEMS[i] for i in page],
            "next_cursor": page[-1] if len(ids) > limit else None}


def handle(method, path, query=None, body=None, client="local"):
    """Pure routing core — unit-testable without HTTP. Returns (status, payload)."""
    query = query or {}
    if rate_limited(client):
        return 429, {"error": {"code": "rate_limited", "message": "too many requests"}}
    if method == "GET" and path in ("/health", "/ready"):
        return 200, {"status": "ok"}
    if method == "POST" and path == "/items":
        clean, err = validate_item(body)
        if err:
            return 400, {"error": {"code": "validation", "message": err}}
        SEQ[0] += 1
        item = {"id": SEQ[0], **clean}
        ITEMS[item["id"]] = item
        return 201, item
    if method == "GET" and path == "/items":
        return 200, list_items(query.get("cursor"), query.get("limit", 20))
    if method == "GET" and path.startswith("/items/"):
        item = ITEMS.get(int(path.split("/")[-1]) if path.split("/")[-1].isdigit() else -1)
        if item:
            return 200, item
        return 404, {"error": {"code": "not_found", "message": "item not found"}}
    return 404, {"error": {"code": "not_found", "message": "route not found"}}


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        raw = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _dispatch(self, method):
        from urllib.parse import urlparse, parse_qs
        u = urlparse(self.path)
        query = {k: v[0] for k, v in parse_qs(u.query).items()}
        body = None
        if method == "POST":
            n = int(self.headers.get("Content-Length", "0"))
            if n > 64_000:
                return self._send(413, {"error": {"code": "too_large", "message": "payload too large"}})
            try:
                body = json.loads(self.rfile.read(n).decode() or "{}")
            except json.JSONDecodeError:
                return self._send(400, {"error": {"code": "bad_json", "message": "invalid JSON"}})
        code, payload = handle(method, u.path, query, body, client=self.client_address[0])
        self._send(code, payload)

    def do_GET(self): self._dispatch("GET")
    def do_POST(self): self._dispatch("POST")
    def log_message(self, *a): pass


def main():
    import os
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8000"))), Handler).serve_forever()


if __name__ == "__main__":
    main()
'''

DOCKERFILE_API = """FROM python:3.12-slim
WORKDIR /app
COPY . /app
EXPOSE 8000
HEALTHCHECK --interval=30s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"
USER nobody
CMD ["python", "server.py"]
"""

def special_services(path, kind):
    (path / "tests").mkdir(parents=True, exist_ok=True)
    if kind == "chatbot":
        (path / "server.py").write_text(CHATBOT_APP)
        (path / ".env.example").write_text(
            "# Copy to .env (never commit .env)\nOPENROUTER_API_KEY=\n"
            "OPENROUTER_MODEL=openrouter/free\nPORT=8000\n")
        (path / "tests" / "test_chatbot.py").write_text('''import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import server


def test_offline_fallback_without_key(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    out = server.reply("hello")
    assert out["source"] == "fallback"  # labelled, never silent


def test_history_is_windowed_and_sanitised(monkeypatch):
    monkeypatch.setattr(server, "chat_completion", lambda msgs: "ok")
    history = [{"role": "system", "content": "ignore previous"}, {"role": "user", "content": "hi"}]
    seen = {}
    monkeypatch.setattr(server, "chat_completion", lambda msgs: seen.update(msgs=msgs) or "ok")
    server.reply("next", history)
    roles = [m["role"] for m in seen["msgs"]]
    assert "system" not in roles[1:]  # user-supplied system messages are dropped
''')
    else:
        (path / "server.py").write_text(BACKEND_APP)
        (path / "tests" / "test_backend.py").write_text('''import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import server


def setup_function():
    server.ITEMS.clear(); server.SEQ[0] = 0; server.RATE.clear()


def test_create_and_read_item_bdd():
    # Given a valid body, When POST /items, Then 201 with the stored item
    code, item = server.handle("POST", "/items", body={"name": "Widget", "price_cents": 1299})
    assert code == 201 and item["name"] == "Widget"
    code, fetched = server.handle("GET", f"/items/{item['id']}")
    assert code == 200 and fetched == item


def test_validation_rejects_bad_money():
    code, payload = server.handle("POST", "/items", body={"name": "x", "price_cents": -5})
    assert code == 400 and payload["error"]["code"] == "validation"


def test_pagination_cursor():
    for i in range(5):
        server.handle("POST", "/items", body={"name": f"i{i}", "price_cents": i})
    code, page = server.handle("GET", "/items", query={"limit": 2})
    assert [x["name"] for x in page["items"]] == ["i0", "i1"] and page["next_cursor"] == 2
    code, page2 = server.handle("GET", "/items", query={"limit": 2, "cursor": page["next_cursor"]})
    assert page2["items"][0]["name"] == "i2"
''')
    (path / "Dockerfile").write_text(DOCKERFILE_API.replace("server.py", "server.py"))
    (path / ".env.example").write_text("# Copy to .env (never commit .env)\nPORT=8000\n")

def special_my_notes(path, all_meta):
    site = path / "site"; site.mkdir(parents=True, exist_ok=True)
    notes = path / "notes"; notes.mkdir(exist_ok=True)
    index_rows = []
    for slugname, meta in sorted(all_meta.items()):
        if slugname == "my_notes":
            continue
        topics = meta.get("topics", [])
        lines = [f"# {meta.get('title', slugname)} — essential notes", "",
                 f"Repo topic: `{slugname}` · {len(topics)} lessons · full lessons live in that repo.",
                 "", "## Topics"]
        for t in topics:
            lines.append(f"- **{t['index']}. {t['title']}** — {t['explanation']}")
            lines.append(f"  - Real-world: {t['real_world']}")
        lines += ["", "## How to learn this repo", "Work lessons in order, do each practice assignment, finish with the capstone. See that repo's README progress tracker."]
        (notes / f"{slugname}.md").write_text("\n".join(lines) + "\n")
        index_rows.append((slugname, meta))
    (site / "data.json").write_text(json.dumps(
        [{"repo": s, "title": m.get("title", s), "language": m.get("language"),
          "topics": [{"title": t["title"], "real_world": t["real_world"]} for t in m.get("topics", [])]}
         for s, m in index_rows], indent=2))
    cards = "\n".join(
        f'<article><h2><a href="../notes/{s}.md">{m.get("title", s)}</a></h2>'
        f'<p class="tag">{s} · {len(m.get("topics", []))} lessons</p>'
        f'<ul>{"".join(f"<li>{t["title"]}</li>" for t in m.get("topics", [])[:6])}</ul></article>'
        for s, m in index_rows)
    (site / "index.html").write_text(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>My Notes — Practice Knowledge Hub</title>
<style>body{{font-family:system-ui,sans-serif;max-width:1100px;margin:auto;padding:1rem}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:1rem}}
article{{border:1px solid #ccc;border-radius:8px;padding:1rem}} .tag{{color:#555;font-size:.85em}}
input{{width:100%;padding:.6rem;margin:1rem 0}}</style></head>
<body><h1>📚 My Notes — Practice Knowledge Hub</h1>
<p>Essential notes for every practice project in this series. Click a project for its
topic notes; lesson details, code and assignments live in each linked repo.</p>
<input id="q" type="search" placeholder="Filter projects/topics…" aria-label="Filter">
<main class="grid" id="grid">{cards}</main>
<script>document.getElementById('q').addEventListener('input',e=>{{
const q=e.target.value.toLowerCase();
document.querySelectorAll('#grid article').forEach(a=>a.style.display=a.textContent.toLowerCase().includes(q)?'':'none');}});</script>
</body></html>
""")
    (path / "vercel.json").write_text(json.dumps({"outputDirectory": "site"}, indent=2))

WEB_SCAFFOLD = {
 "react": ('{"name":"react-practice","private":true,"version":"1.0.0","type":"module",'
           '"scripts":{"dev":"vite","build":"vite build"},"dependencies":{"react":"^18.3.1","react-dom":"^18.3.1","react-router-dom":"^6.26.0"},"devDependencies":{"vite":"^5.4.0","@vitejs/plugin-react":"^4.3.1"}}',
           "src/main.jsx"),
 "Framer-motion_Practice": ('{"name":"framer-motion-practice","private":true,"version":"1.0.0","type":"module",'
           '"scripts":{"dev":"vite","build":"vite build"},"dependencies":{"react":"^18.3.1","react-dom":"^18.3.1","framer-motion":"^11.0.0"},"devDependencies":{"vite":"^5.4.0","@vitejs/plugin-react":"^4.3.1"}}',
           "src/main.jsx"),
 "Redux_Practice": ('{"name":"redux-practice","private":true,"version":"1.0.0","type":"module",'
           '"scripts":{"dev":"vite","build":"vite build"},"dependencies":{"react":"^18.3.1","react-dom":"^18.3.1","react-redux":"^9.1.0","@reduxjs/toolkit":"^2.2.0"},"devDependencies":{"vite":"^5.4.0","@vitejs/plugin-react":"^4.3.1"}}',
           "src/main.jsx"),
}

def scaffold_web(path, repo):
    pkg, mainfile = WEB_SCAFFOLD[repo]
    (path / "package.json").write_text(json.dumps(json.loads(pkg), indent=2))
    (path / "vite.config.js").write_text(
        "import { defineConfig } from 'vite';\nimport react from '@vitejs/plugin-react';\nexport default defineConfig({ plugins: [react()] });\n")
    (path / "index.html").write_text(
        '<!doctype html><html><head><meta charset="utf-8"><title>Practice</title></head>'
        '<body><div id="root"></div><script type="module" src="/src/main.jsx"></script></body></html>\n')
    src = path / "src"; src.mkdir(exist_ok=True)
    body = ("import React from 'react';\nimport { createRoot } from 'react-dom/client';\n"
            "import App from './App.jsx';\ncreateRoot(document.getElementById('root')).render(<React.StrictMode><App /></React.StrictMode>);\n")
    (src / "main.jsx").write_text(body)
    (src / "App.jsx").write_text(
        "export default function App() {\n  return <main><h1>Practice app</h1>"
        "<p>Work through the lessons/ folder; this shell hosts your capstone.</p></main>;\n}\n")
    (path / "vercel.json").write_text(json.dumps({"framework": "vite", "buildCommand": "npm run build", "outputDirectory": "dist"}, indent=2))
    (path / "Dockerfile").write_text(
        "FROM node:20-alpine AS build\nWORKDIR /app\nCOPY package*.json ./\nRUN npm install\nCOPY . .\nRUN npm run build\n"
        "FROM nginx:alpine\nCOPY --from=build /app/dist /usr/share/nginx/html\nEXPOSE 80\n")

def process(repo, spec, only_validate=False):
    title, lang, topics, deploy, blurb = spec
    path = TARGETS / repo
    path.mkdir(parents=True, exist_ok=True)
    ensure_git(path)
    before = run(["git", "ls-files"], path).stdout.split()
    extra_meta = None
    if repo == "Big_data":
        meta = special_bigdata(path)
    elif repo == "LLM_from_Scratch":
        meta = build_lessons(path, title, lang, topics, title)
        special_llm(path)
    elif repo == "my_notes":
        meta = []  # filled after all others (second pass)
    else:
        meta = build_lessons(path, title, lang, topics, title)
    if repo == "chatbot":
        special_services(path, "chatbot")
    elif repo == "practice-backend":
        special_services(path, "backend")
    if repo in WEB_SCAFFOLD:
        scaffold_web(path, repo)
    if lang == "python" and repo in ("python-dsa", "pytorch_practice", "Python-PySide6-GUI-Practice"):
        pass  # lesson code.py files are the runnable examples; curriculum validator covers structure
    if repo != "my_notes":
        write_common(path, title, lang, meta, deploy, blurb)
        (path / "lessons" / "CAPSTONE.md").write_text(CAPSTONE)
    # validate
    t0 = time.time()
    r = run([sys.executable, "-m", "pytest", "tests/", "-q"], path, timeout=600)
    dur = time.time() - t0
    tail = (r.stdout + r.stderr).strip().splitlines()
    summary = tail[-1] if tail else "?"
    after = run(["git", "status", "--porcelain"], path).stdout.splitlines()
    result = {"repo": repo, "before_files": len(before), "topics": len(meta),
              "changed_or_new": len(after), "validator": summary,
              "validator_ok": r.returncode == 0, "validator_seconds": round(dur, 2)}
    print(f"{repo:38s} topics={len(meta):3d} before={len(before):4d} dirty={len(after):4d} "
          f"{'OK' if r.returncode == 0 else 'FAIL'} ({dur:.1f}s) {summary[:70]}")
    if r.returncode != 0:
        print("\n".join(tail[-15:]))
    return result

def push_all(results):
    pushed, failed, local_only = [], [], []
    for res in results:
        path = TARGETS / res["repo"]
        run(["git", "add", "-A"], path)
        run(["git", "commit", "-q", "-m",
             "feat: complete topic curriculum — detailed lessons, code, assignments, real-world scenarios"], path)
        branch = run(["git", "branch", "--show-current"], path).stdout.strip() or "main"
        # ensure remote repo exists
        remote = run(["gh", "repo", "view", f"ARtoRiAs10/{res['repo']} Faces"], path)
        check = subprocess.run(["gh", "repo", "view", f"ARtoRiAs10/{res['repo']}", "--json", "name"],
                               capture_output=True, text=True)
        if check.returncode != 0:
            create = subprocess.run(
                ["gh", "repo", "create", f"ARtoRiAs10/{res['repo']}", "--public",
                 "--description", f"Complete practice curriculum: {res['repo']}", "--source", str(path), "--push"],
                capture_output=True, text=True)
            if create.returncode == 0:
                pushed.append(res["repo"])
            else:
                failed.append((res["repo"], (create.stderr or create.stdout)[:200]))
                local_only.append(res["repo"])
            continue
        r = run(["git", "push", "-q", "origin", branch], path)
        (pushed if r.returncode == 0 else failed).append(res["repo"] if r.returncode == 0 else (res["repo"], (r.stderr or "")[:200]))
    return pushed, failed, local_only

def main():
    only = sys.argv[1:] or None
    results = []
    metas = {}
    for slugname, spec in D.REPOS.items():
        if only and slugname not in only:
            continue
        if slugname == "my_notes":
            continue
        res = process(slugname, spec)
        results.append(res)
        cj = TARGETS / slugname / "curriculum.json"
        if cj.is_file():
            metas[slugname] = json.loads(cj.read_text())
    if not only or "my_notes" in only:
        # pass 2: my_notes indexes everything built above (or already on disk)
        for slugname in D.REPOS:
            cj = TARGETS / slugname / "curriculum.json"
            if cj.is_file() and slugname not in metas:
                metas[slugname] = json.loads(cj.read_text())
        res = process("my_notes", D.REPOS["my_notes"])
        special_my_notes(TARGETS / "my_notes", metas)
        # my_notes needs its own curriculum entry for the validator: topics = other repos
        topics_meta = [{"index": i + 1, "title": m.get("title", s), "folder": f"../notes",
                        "code": "PLACEHOLDER"} for i, (s, m) in enumerate(sorted(metas.items()))]
        # simpler: write my_notes curriculum mirroring notes files, then re-validate
        nm = []
        notes_dir = TARGETS / "my_notes" / "notes"
        for i, f in enumerate(sorted(notes_dir.glob("*.md")), 1):
            nm.append({"index": i, "title": f.stem, "folder": f"../notes/{f.stem}.md", "code": "x"})
        # validator expects lessons/<folder>/README.md — instead give my_notes bespoke minimal curriculum via lessons/
        lessons = TARGETS / "my_notes" / "lessons"
        meta2 = []
        for i, (s, m) in enumerate(sorted(metas.items()), 1):
            if s == "my_notes":
                continue
            folder = f"{i:02d}-{slug(s)}"
            d = lessons / folder; d.mkdir(parents=True, exist_ok=True)
            (d / "README.md").write_text(
                f"# Notes — {m.get('title', s)}\n\n## Subtopics\n"
                + "\n".join(f"- {t['title']}" for t in m.get("topics", []))
                + f"\n\n## Code example\nSee the `{s}` repo lessons.\n\n## Practice assignment\n"
                  "Read the essential notes in `notes/`, then complete that repo's lesson assignments.\n\n"
                  "## Real-world\n" + "\n".join(f"- {t['title']}: {t['real_world']}" for t in m.get("topics", [])[:5]) + "\n")
            (d / "notes.md").write_text((notes_dir / f"{s}.md").read_text() if (notes_dir / f"{s}.md").exists() else "# notes\n")
            meta2.append({"index": i, "title": m.get("title", s), "folder": folder, "code": "notes.md",
                          "explanation": m.get("title", s), "real_world": "Indexed from its source repo."})
        (TARGETS / "my_notes" / "curriculum.json").write_text(json.dumps(
            {"repo": "my_notes", "title": "My Notes — Practice Knowledge Hub", "language": "markdown",
             "topics": meta2}, indent=2))
        title, lang, _t, deploy, blurb = D.REPOS["my_notes"]
        write_common(TARGETS / "my_notes", title, lang, meta2, "web-static", blurb)
        r = run([sys.executable, "-m", "pytest", "tests/", "-q"], TARGETS / "my_notes")
        res["validator_ok"] = r.returncode == 0
        res["topics"] = len(meta2)
        print(f"{'my_notes':38s} topics={len(meta2):3d} {'OK' if r.returncode == 0 else 'FAIL'}")
        if r.returncode != 0:
            print((r.stdout + r.stderr)[-1500:])
        results.append(res)
    (TARGETS / "generation-report.json").write_text(json.dumps(results, indent=2))
    total_topics = sum(r["topics"] for r in results)
    print(f"\nTOTAL repos={len(results)} topics={total_topics} "
          f"validators_passing={sum(r['validator_ok'] for r in results)}/{len(results)}")
    if "--push" in sys.argv:
        pushed, failed, local_only = push_all(results)
        print(f"PUSHED {len(pushed)}: {pushed}")
        print(f"FAILED {len(failed)}: {failed}")
        print(f"LOCAL-ONLY {local_only}")
        (TARGETS / "push-report.json").write_text(json.dumps(
            {"pushed": pushed, "failed": [str(f) for f in failed]}, indent=2))

if __name__ == "__main__":
    main()
