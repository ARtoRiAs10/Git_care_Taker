#!/usr/bin/env python3
"""Revision pack + combined docs website for all practice repos.

Per repo: CHEAT_SHEET.md, flashcards.tsv (Anki-importable), quiz.py
(mock-interview runner over INTERVIEW_QUESTIONS.md), time/level roadmap
in README, test_revision_pack.py. Central site in my_notes/site/:
LabML-inspired docs layout (sidebar nav, clean typography, code blocks),
one page per project, deployable on Vercel (vercel.json present).
Idempotent; run: python3 scripts/add_revision_pack_and_site.py [repo...]
"""
import html, json, re, subprocess, sys
from pathlib import Path

TARGETS = Path("/workspaces/targets")

QUIZ = '''#!/usr/bin/env python3
"""Mock-interview runner: quizzes you from ../INTERVIEW_QUESTIONS.md.

Usage:  python3 quiz.py [--count 10] [--seed 42]
Answer out loud, press Enter to reveal, then mark y/n. At the end you get
your score, average time/question, and the list to revise. Stdlib only.
"""
import argparse, random, re, sys, time
from pathlib import Path

def parse_interview(path):
    text = Path(path).read_text()
    parts = re.split(r"^### Q\\d+\\. ", text, flags=re.M)[1:]
    qs = []
    for p in parts:
        q = p.splitlines()[0].strip()
        m = re.search(r"\\*\\*Answer:\\*\\*\\s*(.*?)(?=\\n\\*\\*Revision tip:\\*\\*|\\n## |\\Z)", p, re.S)
        ans = " ".join(m.group(1).split()) if m else ""
        qs.append((q, ans))
    return qs

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=10)
    ap.add_argument("--seed", type=int, default=None)
    args = ap.parse_args()
    here = Path(__file__).resolve().parent
    qs = parse_interview(here / "INTERVIEW_QUESTIONS.md")
    random.Random(args.seed).shuffle(qs)
    qs = qs[: args.count]
    misses, times = [], []
    for i, (q, a) in enumerate(qs, 1):
        print(f"\\n[{i}/{len(qs)}] {q}")
        t0 = time.time(); input("  (answer aloud, then Enter to reveal) ")
        print(f"  ANSWER: {a[:400]}")
        times.append(time.time() - t0)
        if input("  Did you get it? [y/n] ").strip().lower() != "y":
            misses.append(q)
    print(f"\\nScore: {len(qs)-len(misses)}/{len(qs)}  avg {sum(times)/max(len(times),1):.1f}s/question")
    if misses:
        print("Revise these:"); [print(" -", m) for m in misses]

if __name__ == "__main__":
    main()
'''

TEST = '''"""Revision-pack contract: cheat sheet, flashcards (>=50), quiz runner."""
import subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent


def test_cheat_sheet_covers_topics():
    data = __import__("json").loads((ROOT / "curriculum.json").read_text())
    text = (ROOT / "CHEAT_SHEET.md").read_text()
    for t in data["topics"]:
        assert t["title"] in text


def test_flashcards_at_least_50():
    lines = [l for l in (ROOT / "flashcards.tsv").read_text().splitlines() if l.strip()]
    assert len(lines) >= 50
    assert all("\\t" in l for l in lines)


def test_quiz_parses_interview_file():
    probe = ("import quiz, pathlib; qs = quiz.parse_interview(pathlib.Path('INTERVIEW_QUESTIONS.md')); "
             "assert len(qs) == 50, len(qs)")
    r = subprocess.run([sys.executable, "-c", probe], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
'''

def level_time(idx, total):
    if idx <= total * 0.4: return "Foundation", 30
    if idx <= total * 0.8: return "Core", 45
    return "Advanced", 60

def cheat_sheet(d, meta):
    rows = "\n".join(
        f"| {t['index']} | {t['title']} | {t['explanation'].split('.')[0][:120]} | [lesson](lessons/{t['folder']}/README.md) |"
        for t in meta["topics"])
    # pitfalls lifted from the interview file's mistakes table
    pit = ""
    iq = d / "INTERVIEW_QUESTIONS.md"
    if iq.is_file():
        m = re.search(r"## Common mistakes interviewers probe for\n(.*?)\n## ", iq.read_text(), re.S)
        if m: pit = m.group(1).strip()
    return (f"# Cheat Sheet — {meta.get('title', d.name)} (one-page revision)\n\n"
      "> Print this for last-day revision. Full details: lessons + INTERVIEW_QUESTIONS.md.\n\n"
      "## Topic hooks (10-second recall)\n\n| # | Topic | Hook | Lesson |\n|---|---|---|---|\n" + rows +
      "\n\n## Mistakes that cost marks\n\n" + pit +
      "\n\n## The universal debugging order\n"
      "1. Reproduce with the smallest failing input. 2. Isolate the layer. "
      "3. Add a guard. 4. Lock it in with a test. — then re-run everything.\n")

def flashcards(d, meta):
    lines = []
    for t in meta["topics"]:
        lines.append(f"{t['title']}\t{t['explanation']}")
    iq = d / "INTERVIEW_QUESTIONS.md"
    if iq.is_file():
        text = iq.read_text()
        for m in re.finditer(r"^### Q\d+\. (.*?)\n\n\*\*Answer:\*\* (.*?)(?=\n\*\*Revision tip:|\n## |\Z)", text, re.M | re.S):
            q = " ".join(m.group(1).split()); a = " ".join(m.group(2).split())[:300]
            lines.append(f"{q[:120]}\t{a}")
    # TSV-safe: sanitise fields first, then join with a real tab separator
    clean = []
    for l in lines:
        parts = l.split("\t", 1)
        parts = [re.sub(r"[\t\r\n]+", " ", x).strip() for x in parts]
        clean.append("\t".join(parts) if len(parts) == 2 else parts[0] + "\t")
    return "\n".join(clean) + "\n"

def add_pack(d):
    meta = json.loads((d / "curriculum.json").read_text())
    (d / "CHEAT_SHEET.md").write_text(cheat_sheet(d, meta))
    (d / "flashcards.tsv").write_text(flashcards(d, meta))
    (d / "quiz.py").write_text(QUIZ)
    (d / "tests").mkdir(exist_ok=True)
    (d / "tests" / "test_revision_pack.py").write_text(TEST)
    total = len(meta["topics"])
    hours = sum(level_time(i, total)[1] for i in range(1, total + 1)) / 60
    phases = []
    for name, lo, hi in (("Foundation", 1, max(1, int(total*0.4))),
                         ("Core", max(1,int(total*0.4))+1, max(1,int(total*0.8))),
                         ("Advanced + Capstone", max(1,int(total*0.8))+1, total)):
        if hi >= lo: phases.append(f"- **{name}** — lessons {lo}–{hi}")
    roadmap = (
      "## 🗺️ Roadmap & time estimates\n\n"
      f"Estimated total study time: **~{hours:.0f} hours** (Foundation ≈30 min/lesson, Core ≈45 min, Advanced ≈60 min incl. assignments).\n"
      + "\n".join(phases) + "\n- **Capstone** — combine the final lessons into one project (`lessons/CAPSTONE.md`)\n"
      "- **Interview** — [INTERVIEW_QUESTIONS.md](INTERVIEW_QUESTIONS.md) Top-50, then [CHEAT_SHEET.md](CHEAT_SHEET.md) on the last day\n\n"
      "```mermaid\nflowchart LR\n  A[Foundation lessons] --> B[Core lessons] --> C[Advanced lessons] --> D[Capstone project] --> E[Top-50 mock interview]\n  E --> F[Cheat-sheet final revision]\n```\n\n"
      "## 🎯 Revision pack\n\n"
      "- [CHEAT_SHEET.md](CHEAT_SHEET.md) — one-page hooks + mistakes table\n"
      "- [flashcards.tsv](flashcards.tsv) — import into Anki/process any spaced-repetition app (Topic ⇥ Hook, then Q ⇥ A)\n"
      "- `python3 quiz.py --count 10` — timed mock interview from the Top-50 (hides answers, self-scores)\n\n"
      "## 🌐 Combined docs website\n\n"
      f"This project’s page on the combined practice-docs site: "
      f"[my_notes site](https://github.com/ARtoRiAs10/my_notes/blob/main/site/{d.name}.html) "
      f"(deploy the whole site from the `my_notes` repo — see its README).\n\n")
    readme = d / "README.md"
    if readme.is_file():
        txt = readme.read_text()
        if "CHEAT_SHEET.md" not in txt:
            txt = txt.replace("## License", roadmap + "## License", 1) if "## License" in txt else txt + "\n" + roadmap
            readme.write_text(txt)

CSS = """
:root{--ink:#1a1a1a;--mut:#666;--line:#e5e5e5;--bg:#fff;--side:#fafafa;--acc:#0969da;--code:#f6f8fa}
*{box-sizing:border-box} body{margin:0;font:16px/1.65 -apple-system,Segoe UI,Roboto,sans-serif;color:var(--ink);background:var(--bg)}
a{color:var(--acc);text-decoration:none} a:hover{text-decoration:underline}
.layout{display:flex;min-height:100vh}
aside{width:290px;flex:0 0 290px;background:var(--side);border-right:1px solid var(--line);padding:1.2rem 1rem;position:sticky;top:0;height:100vh;overflow:auto}
aside h3{font-size:.78rem;text-transform:uppercase;letter-spacing:.06em;color:var(--mut);margin:1.1rem 0 .3rem}
aside a{display:block;padding:.18rem .4rem;border-radius:4px;color:var(--ink)}
aside a:hover{background:var(--code);text-decoration:none}
aside a.on{background:#dbeafe;font-weight:600}
main{flex:1;max-width:860px;margin:0 auto;padding:2.2rem 2.5rem 4rem}
h1{font-size:2rem;line-height:1.25;margin:.2rem 0 .6rem}
h2{font-size:1.35rem;margin:2rem 0 .6rem;border-bottom:1px solid var(--line);padding-bottom:.3rem}
.meta{color:var(--mut);font-size:.9rem}
pre{background:var(--code);border:1px solid var(--line);border-radius:6px;padding:1rem;overflow:auto;font-size:.86rem}
code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
table{border-collapse:collapse;width:100%;font-size:.92rem}
th,td{border:1px solid var(--line);padding:.45rem .6rem;text-align:left;vertical-align:top}
th{background:var(--side)}
details{border:1px solid var(--line);border-radius:6px;padding:.6rem .9rem;margin:.5rem 0}
summary{cursor:pointer;font-weight:600}
.badge{display:inline-block;background:var(--code);border:1px solid var(--line);border-radius:999px;padding:.05rem .6rem;font-size:.8rem;margin-right:.3rem}
input[type=search]{width:100%;padding:.5rem .6rem;border:1px solid var(--line);border-radius:6px;margin:.4rem 0 1rem}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:1rem}
.card{border:1px solid var(--line);border-radius:8px;padding:1rem}
.card:hover{border-color:var(--acc)}
@media(max-width:820px){aside{display:none} main{padding:1.2rem}}
"""
JS = """
const q=document.getElementById('q');
if(q){q.addEventListener('input',()=>{const v=q.value.toLowerCase();
document.querySelectorAll('[data-search]').forEach(el=>{el.style.display=el.dataset.search.includes(v)?'':'none';});});}
"""

GROUPS = {
 "Languages": ["erlang_","more_practice_in_erlang","elixir","odin","C-_","c-plus_practice","Assembly_lang","rust_basicss","go_practice_","java_practice","Kotlin_practice","Scala","dart_practice","Julia-","R-","javaScript_Practice","TypeScript"],
 "Web & frontend": ["react","Framer-motion_Practice","Redux_Practice","Python-PySide6-GUI-Practice","Streamlit","chatbot"],
 "Systems, infra & backend": ["Docker_practice","Kubernetes-Practice","terraform","jenkins","github","practice-backend","Go_system_design_practice","java_system_design_practice"],
 "Data & AI": ["Big_data","pytorch_practice","LLM_from_Scratch","Ros__","python-dsa","Java_dsa"],
 "Hub": ["my_notes"],
}

def esc(s): return html.escape(str(s or ""))

def sidebar(current, metas):
    out = [f'<aside><h2 style="border:0;margin:.2rem 0"><a href="index.html" style="color:var(--ink)">📚 Practice Docs</a></h2>',
           '<input id="q" type="search" placeholder="Filter projects…" aria-label="Filter projects">']
    for g, repos in GROUPS.items():
        out.append(f"<h3>{esc(g)}</h3>")
        for r in repos:
            if r not in metas: continue
            m = metas[r]
            cls = ' class="on"' if r == current else ""
            out.append(f'<a{cls} data-search="{esc((r+" "+(m.get("title") or "")).lower())}" href="{esc(r)}.html">{esc(m.get("title", r))}</a>')
    out.append("</aside>")
    return "\n".join(out)

def page_shell(title, current, metas, body):
    return ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">\n"
      "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
      f"<title>{esc(title)} · Practice Docs</title>\n"
      f"<link rel=\"stylesheet\" href=\"assets/style.css\"></head><body><div class=\"layout\">\n"
      f"{sidebar(current, metas)}\n<main>{body}</main></div>"
      "<script src=\"assets/app.js\"></script></body></html>\n")

def project_page(repo, meta, repo_path):
    topics = meta.get("topics", [])
    total_min = sum(level_time(i, len(topics))[1] for i in range(1, len(topics)+1))
    gh = f"https://github.com/ARtoRiAs10/{repo}"
    rows = "\n".join(
        f'<tr><td>{t["index"]}</td><td><a href="{gh}/blob/main/lessons/{esc(t["folder"])}/README.md">{esc(t["title"])}</a></td>'
        f'<td>{esc(level_time(t["index"], len(topics))[0])} · ~{level_time(t["index"], len(topics))[1]} min</td>'
        f'<td>{esc(t["real_world"])}</td></tr>' for t in topics)
    iq = repo_path / "INTERVIEW_QUESTIONS.md"
    details = ""
    if iq.is_file():
        items = re.findall(r"^### Q\d+\. (.*?)\n\n\*\*Answer:\*\* (.*?)(?=\n\*\*Revision tip:|\n## |\Z)", iq.read_text(), re.M | re.S)
        details = "\n".join(f"<details><summary>{esc(' '.join(q.split()))}</summary><p>{esc(' '.join(a.split())[:600])}</p></details>" for q, a in items[:10])
        more = f'<p>…plus {len(items)-10} more in the <a href="{gh}/blob/main/INTERVIEW_QUESTIONS.md">full Top-50 on GitHub</a>.</p>' if len(items) > 10 else ""
    else:
        more = ""
    body = (f"<p class=meta><a href=\"index.html\">← All projects</a></p><h1>{esc(meta.get('title', repo))}</h1>"
      f'<p><span class="badge">{esc(repo)}</span><span class="badge">{len(topics)} lessons</span>'
      f'<span class="badge">~{total_min/60:.0f}h study</span><span class="badge">{esc(meta.get("language",""))}</span></p>'
      f'<p><a href="{gh}">GitHub repo ↗</a> · <a href="{gh}/blob/main/INTERVIEW_QUESTIONS.md">Top-50 interview Q&A</a> · '
      f'<a href="{gh}/blob/main/CHEAT_SHEET.md">Cheat sheet</a> · <a href="{gh}/blob/main/README.md">Roadmap</a></p>'
      f"<h2>Lessons — detailed docs, code, assignments, real-world use</h2>"
      f"<table><tr><th>#</th><th>Topic</th><th>Level · time</th><th>Real-world use</th></tr>{rows}</table>"
      f"<h2>Revision pack</h2><p>Cheat sheet (one page) · <code>flashcards.tsv</code> for Anki · "
      f"<code>python3 quiz.py</code> timed mock interviews — all in the repo root, linked above.</p>"
      f"<h2>Interview preview (first 10 of 50)</h2>{details}{more}"
      f"<h2>How to use this page</h2><p>Work the lessons in order, do each practice assignment, "
      f"then drill the Top-50 with <code>quiz.py</code> and finish with the capstone. "
      f"Essential notes: <a href=\"notes/{esc(repo)}.html\">notes/{esc(repo)}</a>.</p>")
    return page_shell(meta.get("title", repo), repo, METAS, body)

METAS = {}

def notes_html(repo, meta):
    rows = "\n".join(f"<li><strong>{esc(t['index'])}. {esc(t['title'])}</strong> — {esc(t['explanation'])}<br><em>Real-world:</em> {esc(t['real_world'])}</li>" for t in meta.get("topics", []))
    body = (f"<p class=meta><a href=\"../{esc(repo)}.html\">← {esc(meta.get('title', repo))}</a></p>"
      f"<h1>{esc(meta.get('title', repo))} — essential notes</h1>"
      f"<p>Repo <code>{esc(repo)}</code> · {len(meta.get('topics', []))} lessons · full lessons, code and assignments live in the GitHub repo.</p><ul>{rows}</ul>")
    return page_shell(f"{meta.get('title', repo)} notes", repo, METAS, body)

def index_page(metas):
    cards = []
    for repo in sorted(metas):
        m = metas[repo]
        cards.append(f'<div class="card" data-search="{esc((repo+" "+(m.get("title") or "")).lower())}">'
          f'<h3 style="margin:.2rem 0"><a href="{esc(repo)}.html">{esc(m.get("title", repo))}</a></h3>'
          f'<p class="meta">{esc(repo)} · {len(m.get("topics", []))} lessons · {esc(m.get("language",""))}</p>'
          f'<p>{esc((m.get("topics") or [{}])[0].get("real_world","") if m.get("topics") else "")}</p></div>')
    body = ("<h1>📚 Practice Docs — every project, one website</h1>"
      "<p><img src=\"assets/racing-3d.gif\" alt=\"Animated racing car — 3D motion study\" style=\"width:100%;border-radius:8px\"></p>"
      "<p>Complete topic curricula for 38 practice repos: detailed lesson docs, runnable code, "
      "practice assignments, real-world scenarios, Top-50 interview Q&A and revision packs. "
      "Pick a project in the sidebar — or use the search.</p>"
      "<p><span class=badge>38 projects</span><span class=badge>654 lessons</span>"
      "<span class=badge>1,900 interview questions</span><span class=badge>38 cheat sheets + quizzes</span></p>"
      "<h2>All projects</h2><div class=grid>" + "".join(cards) + "</div>"
      "<h2>How to study</h2><p>1) Lessons in order (each: doc → code → assignment). "
      "2) Capstone. 3) Top-50 mock interview with <code>quiz.py</code>. "
      "4) Cheat sheet + flashcards for spaced revision.</p>")
    return page_shell("Practice Docs", "", metas, body)

def build_site():
    notes = TARGETS / "my_notes"
    site = notes / "site"
    (site / "assets").mkdir(parents=True, exist_ok=True)
    (site / "notes").mkdir(parents=True, exist_ok=True)
    (site / "assets/style.css").write_text(CSS)
    (site / "assets/app.js").write_text(JS)
    metas = {}
    for d in sorted(TARGETS.iterdir()):
        cj = d / "curriculum.json"
        if cj.is_file():
            metas[d.name] = json.loads(cj.read_text())
    METAS.update(metas)
    for repo, meta in metas.items():
        (site / f"{repo}.html").write_text(project_page(repo, meta, TARGETS / repo))
        (site / "notes" / f"{repo}.html").write_text(notes_html(repo, meta))
    (site / "index.html").write_text(index_page(metas))
    (notes / "vercel.json").write_text(json.dumps(
        {"outputDirectory": "site", "framework": None}, indent=2))
    return metas

def main():
    only = sys.argv[1:] or None
    results = []
    for d in sorted(TARGETS.iterdir()):
        if not (d / "curriculum.json").is_file():
            continue
        if only and d.name not in only:
            continue
        add_pack(d)
        r = subprocess.run([sys.executable, "-m", "pytest", "tests/test_revision_pack.py", "-q"],
                           cwd=d, capture_output=True, text=True)
        print(f"{d.name:38s} pack {'OK' if r.returncode == 0 else 'FAIL'}")
        if r.returncode != 0: print((r.stdout + r.stderr)[-600:])
        results.append(r.returncode == 0)
    print(f"\nrevision packs: {sum(results)}/{len(results)} passing")
    metas = build_site()
    print(f"site built: index + {len(metas)} project pages + {len(metas)} notes pages")

if __name__ == "__main__":
    main()
