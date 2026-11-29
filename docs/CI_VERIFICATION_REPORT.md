# CI Verification Report

**Date:** 2026-11-29
**Run ID:** 46233987466
**Commit:** 83a3a8c (main)
**Workflow:** `.github/workflows/ci.yml`

## Job status

| Job | Status | Duration |
| --- | --- | --- |
| backend | ✓ passed | 1m46s |
| frontend | ✓ passed | 12s |
| secret-scan | ✓ passed | 9s |
| container-scan | ✓ passed | 1m14s |

## Scanner versions

- ruff 0.17.6, mypy 1.20.2, pytest 9.2.0
- pip-audit 2.10.1 — No known vulnerabilities found
- npm audit — 2 moderate (react-router-dom, deferred)
- Trivy 0.36.0 (v0.36.0 action) — scan completed, exit-code 0
- Gitleaks v2 — no secrets found

## Vulnerability findings

- Python: clean (pip-audit).
- Frontend: 2 moderate (react-router-dom) deferred (breaking change to v7).
- Container: scan completed (results in CI log).
- Secrets: none found.

## Skipped/failed jobs

None. All 4 jobs passed.

## Remediations

- Fixed trivy action tag (v0.36.0).
- pip-audit clean after setuptools pin.
- ruff/mypy clean.

## Remaining risks

- react-router-dom moderate vulns deferred.
- Node.js 20 deprecation warnings (actions target Node 20, forced to 24).

## Reproducible commands

See `docs/SECURITY_DEPENDENCY_AUDIT.md`.
