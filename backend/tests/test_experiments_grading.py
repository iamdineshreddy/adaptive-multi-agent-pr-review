"""Human-grading evaluation pipeline tests (ARUM real-world evaluation)."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

import pytest

from app.experiments.grading import (
    GradedFinding,
    compute_grading_metrics,
    load_graded,
)


def _write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        path.write_text("finding_id,relevance_grade\n", encoding="utf-8")
        return
    fieldnames = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow(r)


def test_load_graded_parses_grades(tmp_path: Path) -> None:
    p = tmp_path / "g.csv"
    _write_csv(
        p,
        [
            {
                "finding_id": "f1",
                "review_id": "r1",
                "pr_number": "3",
                "category": "security/xss",
                "severity": "HIGH",
                "confidence": "0.9",
                "arum_utility": "0.5",
                "arum_rank": "1",
                "relevance_grade": "3",
                "grader_notes": "",
            },
            {
                "finding_id": "f2",
                "review_id": "r1",
                "pr_number": "3",
                "category": "perf/query",
                "severity": "MEDIUM",
                "confidence": "0.6",
                "arum_utility": "0.2",
                "arum_rank": "2",
                "relevance_grade": "",
                "grader_notes": "",
            },
        ],
    )
    graded = load_graded(p)
    assert len(graded) == 2
    assert graded[0].relevance_grade == 3
    assert graded[1].relevance_grade is None


def test_ungraded_returns_none_metrics(tmp_path: Path) -> None:
    p = tmp_path / "g.csv"
    _write_csv(
        p,
        [
            {
                "finding_id": "f1",
                "review_id": "r1",
                "pr_number": "3",
                "category": "security/xss",
                "severity": "HIGH",
                "confidence": "0.9",
                "arum_utility": "0.5",
                "arum_rank": "1",
                "relevance_grade": "",
                "grader_notes": "",
            },
        ],
    )
    m = compute_grading_metrics(load_graded(p))
    assert m.n_graded == 0
    assert m.ndcg_at_5 is None
    assert m.mrr is None
    assert m.precision_at_5 is None


def test_fully_graded_computes_metrics(tmp_path: Path) -> None:
    p = tmp_path / "g.csv"
    _write_csv(
        p,
        [
            {
                "finding_id": "f1",
                "review_id": "r1",
                "pr_number": "3",
                "category": "security/xss",
                "severity": "HIGH",
                "confidence": "0.9",
                "arum_utility": "0.9",
                "arum_rank": "1",
                "relevance_grade": "3",
                "grader_notes": "",
            },
            {
                "finding_id": "f2",
                "review_id": "r1",
                "pr_number": "3",
                "category": "perf/query",
                "severity": "MEDIUM",
                "confidence": "0.6",
                "arum_utility": "0.2",
                "arum_rank": "2",
                "relevance_grade": "0",
                "grader_notes": "",
            },
        ],
    )
    m = compute_grading_metrics(load_graded(p))
    assert m.n_graded == 2
    assert m.n_total == 2
    assert m.mrr == pytest.approx(1.0)
    assert m.precision_at_5 == pytest.approx(0.5)


def test_invalid_grade_raises(tmp_path: Path) -> None:
    p = tmp_path / "g.csv"
    _write_csv(
        p,
        [
            {
                "finding_id": "f1",
                "review_id": "r1",
                "pr_number": "3",
                "category": "security/xss",
                "severity": "HIGH",
                "confidence": "0.9",
                "arum_utility": "0.5",
                "arum_rank": "1",
                "relevance_grade": "5",
                "grader_notes": "",
            },
        ],
    )
    with pytest.raises(ValueError):
        load_graded(p)
