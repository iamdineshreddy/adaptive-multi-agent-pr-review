# Human Grading Guidelines — ARUM Findings

## Scale (0–3)

- **0 — Incorrect or irrelevant**: the finding does not apply to the code, or is a false positive.
- **1 — Low-value observation**: technically true but not actionable or not worth a comment.
- **2 — Useful finding**: real issue requiring developer attention.
- **3 — Highly actionable**: clear defect with practical fix value.

## Independence rule

Grades must be assigned **without** looking at ARUM's score, rank, or utility. The
grader sees only the finding text, file/line, code context, and category.

## Grading file

`datasets/grading/real_pr_findings.csv` — one row per finding from real PR reviews.
Fill the `relevance_grade` column (0–3) and `grader_notes`. Leave blank if
ungraded; the pipeline reports `n/a` for partial grading.

## Inter-rater agreement

With a single grader, report as single-reviewer (documented limitation). With ≥2
graders, compute Cohen's kappa on the graded subset.

## Do not

- Do not derive grades from severity, confidence, or ARUM score.
- Do not grade synthetic findings as real.
- Do not skip low-confidence findings (they are needed for FPR).
