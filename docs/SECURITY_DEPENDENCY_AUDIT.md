# Security & Dependency Audit

**Date:** 2026-11-29
**Commit:** 1326d4904e0aa903739b76988c58a6df2fdf8e83

## Tools executed

- `npm audit` (frontend) — completed. 4 vulnerabilities found (2 high, 2 moderate); `npm audit fix` resolved the 2 high (vite, source-map-js). 2 moderate remain (react-router-dom, requires breaking change to v7).
- `pip check` (backend) — No broken requirements found.
- `pip-audit` — NOT available (not installed). Recommend adding to CI.
- `trivy` / `grype` — NOT available. Container scanning not performed.
- `ruff` + `mypy` — clean.

## Python dependency findings

None confirmed (pip check clean). pip-audit unavailable → scan incomplete. Recommend adding `pip-audit` to CI.

## Frontend vulnerability findings

| Package | Severity | Status |
| --- | --- | --- |
| vite | high | Fixed via npm audit fix |
| source-map-js | high | Fixed via npm audit fix |
| react-router-dom | moderate | Open — requires breaking upgrade to v7; deferred |

## Container image findings

Not scanned (trivy/grype unavailable). Base images: python:3.11-slim, node:20-alpine, nginx:alpine, pgvector/pgvector:pg16, redis:7-alpine, prom/prometheus, grafana/grafana. All run as non-root where applicable (apprunner user in backend).

## Docker security assessment

- Non-root execution: yes (apprunner, uid 1001).
- Secrets via env only; `.env` gitignored.
- Health checks: all services.
- Restart policies: unless-stopped.
- Ports: 80, 8000, 8001, 3000, 9090 exposed; DB/Redis internal.

## CI/CD security assessment

No existing workflows. Added `.github/workflows/ci.yml` with backend (ruff, format, mypy, tests) and frontend (build, audit) jobs. Least-privilege permissions (contents: read). Pinned action versions.

## Deployment-readiness status

- Application startup: verified (compose up -d, all healthy).
- Migrations: Alembic 0008 (0009 in repo).
- Worker health: combined exporter + celery ping.
- Graceful shutdown: Celery acks_late.
- Error handling: transient/permanent split in publisher.

## Unresolved risks

- 2 moderate npm vulnerabilities (react-router-dom) deferred (breaking change).
- Python dependency scan incomplete (pip-audit unavailable).
- Container image scan not performed.
- No secret scanning in CI (recommend gitleaks).

## Reproducible scan commands

```
cd frontend && npm audit
cd frontend && npm audit fix
cd backend && pip check
# install pip-audit for Python scanning:
pip install pip-audit && pip-audit
```
