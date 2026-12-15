"""Guard: every practice repo in the programme has a complete curriculum spec.

Given scripts/practice_data.py, When imported, Then there are 38 repos and
every topic is a (title, explanation, real_world) triple — the contract the
generator relies on to emit doc+code+assignment+real-world per lesson.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import practice_data as D  # noqa: E402


def test_programme_has_38_repos():
    assert len(D.REPOS) == 38


def test_every_topic_is_a_triple():
    for slug, (_t, _l, topics, _d, _b) in D.REPOS.items():
        for topic in topics:
            assert isinstance(topic, tuple) and len(topic) == 3, (slug, topic)
            assert all(isinstance(x, str) and x.strip() for x in topic), (slug, topic)


def test_bigdata_and_llm_specials_exist():
    assert len(D.BIGDATA_FRAMEWORKS) >= 12
    assert len(D.LLM_CHAPTERS) >= 12
    assert any("istillation" in t[0] for t in D.LLM_CHAPTERS)
