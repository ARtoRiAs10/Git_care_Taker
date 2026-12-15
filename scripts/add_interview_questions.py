#!/usr/bin/env python3
"""Add Top-50 interview questions (Q&A + code + revision aids) to every practice repo.

Questions are generated from each repo's actual curriculum (curriculum.json):
per topic -> conceptual Q, code/output Q (embedding that lesson's real code
file), and pitfall/scenario Q. Exactly 50 per repo, plus a rapid-fire table,
common-mistakes table and 7-day revision plan. Idempotent.
"""
import json, subprocess, sys
from pathlib import Path

TARGETS = Path("/workspaces/targets")
sys.path.insert(0, str(Path(__file__).parent))

def difficulty(i, topics):
    return "Core" if i < len(topics) // 2 else "Advanced"

def build_questions(repo_path, meta):
    topics = meta["topics"]
    qs = []  # (category, question, answer, code_or_None, revision_tip)
    # Category 1: concept questions, one per topic (first pass)
    for t in topics:
        qs.append((f"Concept — {t['title']}",
            f"What is {t['title']}, and when do you reach for it?",
            f"{t['explanation']} In practice: {t['real_world']}",
            None,
            f"One-line hook: '{t['title']}' → {t['real_world'].split('.')[0][:90]}"))
    # Category 2: code / output-prediction questions using the actual lesson code
    for t in topics:
        code_path = repo_path / "lessons" / t["folder"] / t["code"]
        code = code_path.read_text(errors="ignore").strip() if code_path.is_file() else ""
        qs.append((f"Code — {t['title']}",
            f"Write and explain code demonstrating {t['title']}. What does it output and why?",
            f"{t['explanation']} Run the lesson code, predict the output first, then verify — that prediction habit is what interviewers probe.",
            code[:1200] if code else None,
            "Revise by typing this from memory, then diff against the lesson."))
    # Category 3: pitfall / scenario questions
    scenarios = []
    for t in topics:
        scenarios.append((f"Scenario — {t['title']}",
            f"You're using {t['title']} in a real system and it misbehaves under load/edge cases. What breaks first and how do you fix it?",
            f"{t['explanation']} Diagnose in this order: (1) reproduce with the smallest failing input, (2) check the classic edge cases — empty/degenerate input, boundary values, shared-state mutation — (3) add a guard plus a regression test. Real-world anchor: {t['real_world']}",
            None,
            "Answer pattern: reproduce → isolate → guard → test. Say it out loud."))
    qs.extend(scenarios)
    # pad/cut to exactly 50, interleaving categories so the paper is balanced:
    ordered = []
    pools = [qs[i::3] for i in range(3)]  # not used; simple round-robin below
    concept, code_qs, scen = qs[:len(topics)], qs[len(topics):2*len(topics)], qs[2*len(topics):]
    idx = 0
    while len(ordered) < 50:
        progressed = False
        for pool in (concept, code_qs, scen):
            if idx < len(pool) and len(ordered) < 50:
                ordered.append(pool[idx]); progressed = True
        idx += 1
        if not progressed:
            break
    # if still short (small-topic repo), second round with 'explain to a junior' variants
    extra_i = 0
    while len(ordered) < 50 and topics:
        t = topics[extra_i % len(topics)]
        ordered.append((f"Rapid — {t['title']}",
            f"Explain {t['title']} to a junior developer in 30 seconds (then give one concrete example).",
            f"{t['explanation']} Example from real life: {t['real_world']}",
            None, f"30-second hook: {t['title']}"))
        extra_i += 1
    return ordered[:50]

def render(repo_path):
    meta = json.loads((repo_path / "curriculum.json").read_text())
    title = meta.get("title", repo_path.name)
    qs = build_questions(repo_path, meta)
    out = [f"# Top 50 Interview Questions — {title}\n",
      "> Actual interview-style questions with answers, built from this repo's own lessons. "
      "Code questions embed the real lesson code. Use the rapid-fire table at the end for last-day revision.\n",
      "## How to revise with this file\n"
      "1. **Cover the answer**, say yours out loud, then compare — speaking is the point.\n"
      "2. **Code questions:** type the solution from memory before peeking.\n"
      "3. **Scenario questions:** always answer reproduce → isolate → guard → test.\n"
      "4. Revisit missed questions at +1 day, +3 days, +7 days (7-day plan at the end).\n"]
    for n, (cat, q, a, code, tip) in enumerate(qs, 1):
        out.append(f"## {cat}\n\n### Q{n}. {q}\n\n**Answer:** {a}\n")
        if code:
            lang = meta.get("language", "")
            out.append(f"```{lang}\n{code}\n```\n")
        out.append(f"**Revision tip:** {tip}\n")
    # rapid-fire table
    out.append("\n## Rapid-fire revision table (last-day drill)\n")
    out.append("| # | Topic | 10-second answer hook |\n|---|---|---|\n")
    for n, (cat, q, a, _c, tip) in enumerate(qs, 1):
        hook = a.split(". ")[0][:110].replace("|", "/")
        out.append(f"| {n} | {cat} | {hook} |\n")
    out.append(
      "\n## Common mistakes interviewers probe for\n"
      "| Mistake | Why it hurts | Do instead |\n|---|---|---|\n"
      "| Skipping edge cases (empty/boundary inputs) | First test an interviewer adds | Test empty, single, duplicate, boundary cases first |\n"
      "| Mutating shared input silently | Corrupts caller's data; hidden-test killer | Return new results; document mutation if it is the contract |\n"
      "| Naming tools without an example | Sounds memorised, not practised | One concrete real-world example per concept (in §6 of each lesson) |\n"
      "| No complexity/reliability sense | Senior roles ask 'what happens at 10× load?' | State cost, failure mode, and the guard/test for each |\n"
      "| Not verifying by running/testing | 'Works on paper' fails live coding | Run it, add a test, show the output |\n"
      "\n## 7-day revision plan\n"
      "| Day | Do | Done when |\n|---|---|---|\n"
      "| 1 | Q1–15 aloud, mark misses | You can explain each missed one in 30s |\n"
      "| 2 | Q16–30 (type every code answer) | Code compiles/runs from memory |\n"
      "| 3 | Q31–50 (scenario order: reproduce→isolate→guard→test) | Each scenario answered in that order |\n"
      "| 4 | Re-do all marked misses only | Miss list shrinks by half |\n"
      "| 5 | Rapid-fire table, timed (10s per row) | No row stalls you |\n"
      "| 6 | Teach-back: record yourself answering 10 random Qs | No filler, concrete examples |\n"
      "| 7 | Light pass over rapid-fire + mistakes table | Confident, rested, early night |\n")
    return "".join(out)

TEST = '''"""Interview file contract: exactly 50 questions, answers + revision aids."""
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
TEXT = (ROOT / "INTERVIEW_QUESTIONS.md").read_text()


def test_exactly_50_questions():
    assert TEXT.count("### Q") == 50


def test_revision_sections_present():
    for section in ("Rapid-fire", "Common mistakes", "7-day revision"):
        assert section in TEXT


def test_every_question_has_answer():
    assert TEXT.count("**Answer:**") == 50
'''

def main():
    only = sys.argv[1:] or None
    results = []
    for d in sorted(TARGETS.iterdir()):
        if not (d / "curriculum.json").is_file():
            continue
        if only and d.name not in only:
            continue
        (d / "INTERVIEW_QUESTIONS.md").write_text(render(d))
        (d / "tests").mkdir(exist_ok=True)
        (d / "tests" / "test_interview_questions.py").write_text(TEST)
        readme = d / "README.md"
        if readme.is_file():
            txt = readme.read_text()
            if "INTERVIEW_QUESTIONS.md" not in txt:
                block = ("## 🎯 Interview preparation — Top 50 Q&A\n\n"
                         "[INTERVIEW_QUESTIONS.md](INTERVIEW_QUESTIONS.md) — 50 actual interview "
                         "questions with answers, code examples from the lessons, a rapid-fire "
                         "revision table, common-mistakes table and a 7-day revision plan.\n\n")
                if "## License" in txt:
                    txt = txt.replace("## License", block + "## License", 1)
                else:
                    txt += "\n" + block
                readme.write_text(txt)
        r = subprocess.run([sys.executable, "-m", "pytest", "tests/test_interview_questions.py", "-q"],
                           cwd=d, capture_output=True, text=True)
        print(f"{d.name:38s} {'OK' if r.returncode == 0 else 'FAIL'}")
        if r.returncode != 0:
            print((r.stdout + r.stderr)[-800:])
        results.append(r.returncode == 0)
    print(f"\ninterview files: {sum(results)}/{len(results)} passing")

if __name__ == "__main__":
    main()
