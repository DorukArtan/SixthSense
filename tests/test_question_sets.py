"""Guards for the question sets. The test set was frozen on 29 November 2026."""

import hashlib
from collections import Counter
from pathlib import Path

from eval import run

EVAL = Path(__file__).resolve().parent.parent / "eval"
# Changing the frozen test set invalidates every reported result. Fix only a proven gold error,
# record why in docs/ai-usage.md and update this hash in the same commit.
FROZEN_TEST_SET_SHA256 = "3806e5b10d5ff5741751698723c4428ffb0a773c65bbb2df3d1c140bafa34912"


def test_the_test_set_is_frozen():
    assert hashlib.sha256((EVAL / "questions.jsonl").read_bytes()).hexdigest() == FROZEN_TEST_SET_SHA256


def test_the_test_set_has_the_planned_shape():
    questions, _ = run.load_questions(EVAL / "questions.jsonl")
    assert Counter(question.category for question in questions) == {
        "filter_group": 20, "ranking": 20, "temporal_credit": 20, "ambiguous": 6, "unsupported": 6,
    }
    assert Counter(question.expected_kind for question in questions) == {"query": 60, "clarify": 6, "unsupported": 6}


def test_no_test_question_is_in_the_development_set():
    test, _ = run.load_questions(EVAL / "questions.jsonl")
    development, _ = run.load_questions(EVAL / "dev_questions.jsonl")
    assert not {question.text for question in test} & {question.text for question in development}
