"""Human-grading evaluation pipeline for ARUM (docs/EXPERIMENTS.md).

Loads a graded findings CSV (relevance_grade 0..3 filled by a human grader) and
computes ranking metrics. Returns None for every metric when no grades are
present, so an ungraded template never produces fabricated numbers.
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class GradedFinding:
    finding_id: str
    review_id: str
    pr_number: int | None
    category: str
    severity: str
    confidence: float | None
    arum_utility: float | None
    arum_rank: int | None
    relevance_grade: int | None  # 0..3, None if ungraded


@dataclass(frozen=True)
class GradingMetrics:
    n_graded: int
    n_total: int
    ndcg_at_5: float | None
    ndcg_at_10: float | None
    mrr: float | None
    precision_at_5: float | None
    recall_at_5: float | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "n_graded": self.n_graded,
            "n_total": self.n_total,
            "ndcg_at_5": self.ndcg_at_5,
            "ndcg_at_10": self.ndcg_at_10,
            "mrr": self.mrr,
            "precision_at_5": self.precision_at_5,
            "recall_at_5": self.recall_at_5,
        }


def load_graded(path: Path) -> list[GradedFinding]:
    out: list[GradedFinding] = []
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for raw in reader:
            grade_raw = (raw.get("relevance_grade") or "").strip()
            grade = int(grade_raw) if grade_raw else None
            if grade is not None and not 0 <= grade <= 3:
                raise ValueError(f"invalid grade {grade} for {raw.get('finding_id')}")
            out.append(
                GradedFinding(
                    finding_id=str(raw.get("finding_id", "")),
                    review_id=str(raw.get("review_id", "")),
                    pr_number=int(raw["pr_number"]) if raw.get("pr_number") else None,
                    category=str(raw.get("category", "")),
                    severity=str(raw.get("severity", "")),
                    confidence=float(raw["confidence"])
                    if raw.get("confidence")
                    else None,
                    arum_utility=float(raw["arum_utility"])
                    if raw.get("arum_utility")
                    else None,
                    arum_rank=int(raw["arum_rank"]) if raw.get("arum_rank") else None,
                    relevance_grade=grade,
                )
            )
    return out


def _dcg(grades: list[int]) -> float:
    return float(sum((2**g - 1) / (math.log2(i + 2)) for i, g in enumerate(grades)))


def _ndcg(graded: list[GradedFinding], k: int) -> float | None:
    if not graded or any(g.relevance_grade is None for g in graded):
        return None
    # Sort by ARUM utility desc (predicted ranking); tie-break by finding_id.
    ordered = sorted(graded, key=lambda g: (-(g.arum_utility or 0.0), g.finding_id))
    grades = [int(g.relevance_grade) for g in ordered[:k]]  # type: ignore[arg-type]
    dcg = _dcg(grades)
    ideal = sorted(grades, reverse=True)
    idcg = _dcg(ideal)
    if idcg == 0:
        return 0.0
    return round(dcg / idcg, 6)


def _mrr(graded: list[GradedFinding]) -> float | None:
    if not graded or any(g.relevance_grade is None for g in graded):
        return None
    ordered = sorted(graded, key=lambda g: (-(g.arum_utility or 0.0), g.finding_id))
    for i, g in enumerate(ordered):
        if int(g.relevance_grade or 0) > 0:
            return round(1.0 / (i + 1), 6)
    return 0.0


def compute_grading_metrics(graded: list[GradedFinding], k: int = 5) -> GradingMetrics:
    n_graded = sum(1 for g in graded if g.relevance_grade is not None)
    n_total = len(graded)
    if n_graded == 0 or n_graded != n_total:
        # Partial grading is reported as not measurable for aggregate metrics.
        return GradingMetrics(
            n_graded=n_graded,
            n_total=n_total,
            ndcg_at_5=None,
            ndcg_at_10=None,
            mrr=None,
            precision_at_5=None,
            recall_at_5=None,
        )
    ndcg5 = _ndcg(graded, 5)
    ndcg10 = _ndcg(graded, 10)
    mrr = _mrr(graded)
    ordered = sorted(graded, key=lambda g: (-(g.arum_utility or 0.0), g.finding_id))
    topk = ordered[:k]
    relevant = [g for g in graded if int(g.relevance_grade or 0) >= 2]
    tp = sum(1 for g in topk if int(g.relevance_grade or 0) >= 2)
    precision = tp / len(topk) if topk else None
    recall = (tp / len(relevant)) if relevant else None
    return GradingMetrics(
        n_graded=n_graded,
        n_total=n_total,
        ndcg_at_5=ndcg5,
        ndcg_at_10=ndcg10,
        mrr=mrr,
        precision_at_5=round(precision, 6) if precision is not None else None,
        recall_at_5=round(recall, 6) if recall is not None else None,
    )
