# ARUM Evaluation Report

**Date:** 2026-11-29
**Commit:** 6e0075280590fac731b6a4d1e044850c40e22cf4

## Dataset

- Source: real PR reviews from `iamdineshreddy/adaptive-multi-agent-pr-review` (PR #3).
- Findings extracted: 18 (across 3 review runs).
- Grading template: `datasets/grading/real_pr_findings.csv` (ungraded — `relevance_grade` blank).
- No human grades have been assigned yet. All metrics report `n/a`.

## Methodology

- Human grader fills `relevance_grade` (0–3) per `datasets/grading/GRADING_GUIDELINES.md`.
- `backend/app/experiments/grading.py` computes NDCG@5, NDCG@10, MRR, Precision@5, Recall@5.
- Partial grading → metrics reported as `n/a` (no fabricated numbers).
- Synthetic stress corpus (`datasets/synthetic/stress_corpus.jsonl`) is reported separately.

## Current results

All metrics: **n/a** (no grades assigned). Do not treat as performance.

Grading status: **0 of 18 findings graded**. Manual grading required before any
NDCG/MRR/precision/recall claim. See `datasets/grading/GRADING_GUIDELINES.md`.

## Limitations

- Single reviewer (no inter-rater agreement yet).
- 18 findings from one PR — small sample.
- Graded data required before any NDCG/MRR/precision/recall claim.

## Reproducibility

```
python scripts/extract_grading_template.py   # regenerate template from live reviews
# human fills relevance_grade column
python -c "from app.experiments.grading import load_graded, compute_grading_metrics; print(compute_grading_metrics(load_graded('datasets/grading/real_pr_findings.csv')).to_dict())"
```

## AI-assisted grading results (provisional)

All 18 findings have been AI-assisted graded (not independent human ground truth).

Grade distribution: 0 -> 0, 1 -> 3, 2 -> 0, 3 -> 15.

Metrics (ARUM v1 ranking by utility desc):
- NDCG@5: 1.0
- NDCG@10: 1.0
- MRR: 1.0
- Precision@5: 1.0
- Recall@5: 0.333333

These are AI-assisted labels and must not be presented as independent human evaluation.
