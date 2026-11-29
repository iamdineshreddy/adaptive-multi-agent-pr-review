# Final Demo Runbook

**Adaptive Multi-Agent AI System for GitHub Pull Request Review**

**Commit:** ace68f6b23728681e86328ece5a9690bab89ea5a
**Date:** 2026-11-29

This document provides step-by-step instructions for demonstrating the system end-to-end, both offline (no external credentials) and with live GitHub integration (requires PAT).

---

## Prerequisites

### Software

- Docker Desktop (running)
- Python 3.11+ (for backend tests, optional)
- Node.js 20+ (for frontend, optional — Docker build handles this)
- Git

### Environment Variables

Create a `.env` file in the repository root (`D:\Major\.env`) based on `.env.example`. Minimum required:

```bash
ADAPTIVE_API_TOKEN=sk-dev-demo-2026
ADAPTIVE_GITHUB_PAT=ghp_...           # Optional — for live GitHub integration
ADAPTIVE_GITHUB_WEBHOOK_SECRET=test-webhook-secret
ADAPTIVE_LLM_PROVIDER=mock            # mock (default) = offline heuristic, no API calls
ADAPTIVE_SECRET_KEY=test-secret-key-for-e2e
```

> **Note:** `.env` is gitignored. Do not commit real secrets.

---

## Demo Scenario 1: Full Stack Demo (No GitHub Comments Published)

This demo shows the complete platform without publishing any comments to GitHub.

### Step 1: Start the Stack

```powershell
# From D:\Major
$env:ADAPTIVE_API_TOKEN = "sk-dev-demo-2026"
docker compose up -d
```

Wait for all 8 services to become healthy:
- postgres (pgvector/pg16) — healthy
- redis — healthy
- api — healthy (port 8000)
- worker — healthy (port 8001)
- scheduler — healthy
- frontend — healthy (port 80)
- prometheus — healthy (port 9090)
- grafana — healthy (port 3000)

Verify:
```powershell
docker compose ps
```

### Step 2: Verify API Health

```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:8000/health" -UseBasicParsing
```

Expected: `{"status":"ok","version":"0.1.0","environment":"development"}`

### Step 3: View Dashboard

Open http://127.0.0.1/ in a browser.

- **Dashboard tab:** Review status summary (initially empty — no reviews yet)
- **Repositories page:** Shows live GitHub repositories (requires `ADAPTIVE_GITHUB_PAT`)
- **Metrics page:** Shows research experiment metrics (B5 baseline: precision 0.860996, recall 1.0, F1 0.925307)
- **Reviews page:** Empty until a review is triggered

### Step 4: Trigger a Live Review (PR #3)

This sends a signed GitHub webhook for PR #3 of `iamdineshreddy/adaptive-multi-agent-pr-review`. The pipeline processes the PR, runs all five agents, applies ARUM selection and safety gates, and publishes 5 inline comments to the PR.

```powershell
$env:ADAPTIVE_API_TOKEN = "sk-dev-demo-2026"
$env:ADAPTIVE_GITHUB_PAT = "ghp_..."
$env:ADAPTIVE_GITHUB_WEBHOOK_SECRET = "test-webhook-secret"
python scripts/live_e2e.py --repo iamdineshreddy/adaptive-multi-agent-pr-review --pr 3
```

Expected output:
```
Target repo: iamdineshreddy/adaptive-multi-agent-pr-review  PR #3  action=synchronize
Delivery: e2e-xxxxxxxx  body=624 bytes
Webhook response: 202 {"review_id":"...","delivery_id":"...","queued":true}
Review id: ...
  [HH:MM:SS] status=QUEUED findings=0 iterations=0
  [HH:MM:SS] status=DECIDING findings=6 iterations=0
  [HH:MM:SS] status=PUBLISHING findings=6 iterations=0
  [HH:MM:SS] status=PUBLISHED findings=6 iterations=0
```

### Step 5: Verify Published Comments

Open https://github.com/iamdineshreddy/adaptive-multi-agent-pr-review/pull/3 in a browser.

You should see a review titled "Adaptive Multi-Agent PR Review" with 5 inline comments on `test_app.py`:
- Line 15: CRITICAL — Hardcoded credential (API_KEY)
- Line 39: CRITICAL — Hardcoded credential (DATABASE_PASSWORD)
- Line 35: HIGH — Shell command built from input (command injection)
- Line 27: HIGH — Unescaped template rendering (XSS)
- Line 48: HIGH — Unsafe deserialisation (pickle.loads)

### Step 6: View Metrics Dashboard

Open http://127.0.0.1/metrics.

- **Research metrics (B5 full system):** Precision 0.860996, Recall 1.000000, F1 0.925307, Actionability 0.981328, Redundancy rate 0.002070
- **Live metrics:** Total findings, comment reduction rate, feedback count, token/cost (0 for offline), latency

### Step 7: Stop the Stack

```powershell
docker compose down
```

---

## Demo Scenario 2: Dry-Run E2E (No GitHub Comments)

Use this to verify the pipeline without publishing anything to GitHub:

```powershell
$env:ADAPTIVE_API_TOKEN = "sk-dev-demo-2026"
$env:ADAPTIVE_GITHUB_PAT = "ghp_..."
$env:ADAPTIVE_GITHUB_WEBHOOK_SECRET = "test-webhook-secret"
python scripts/live_e2e.py --repo iamdineshreddy/adaptive-multi-agent-pr-review --pr 3 --dry-run
```

Output:
```
Target repo: iamdineshreddy/adaptive-multi-agent-pr-review  PR #3  action=synchronize
Delivery: e2e-xxxxxxxx  body=624 bytes
Dry run: webhook not sent.
```

The dry-run validates webhook signature verification, payload construction, and review ID generation without making any GitHub API calls.

---

## Demo Scenario 3: Experiments

View experiment results:

```powershell
# View B1-B5 baselines and A1-A6 ablations
Get-Content D:\Major\experiments\results\summary.csv
```

Expected output (B5 row):
```
B5,"full system (B4 + gates + iteration + disagreement handling)",0.860996,1.000000,0.925307,0.000000,0.000000,0.002070,0.860996,0.981328,n/a,n/a,482,482
```

View experiment plots:
- `D:\Major\experiments\results\plot_metrics.png`
- `D:\Major\experiments\results\plot_deltas_vs_b5.png`

---

## Troubleshooting

### Stack Won't Start

| Symptom | Cause | Fix |
| --- | --- | --- |
| API unhealthy | Migrations not run | `docker compose up -d` runs migrations via entrypoint |
| Worker unhealthy | Celery can't connect to Redis | Ensure Redis is healthy first |
| Frontend shows error | API token not baked into bundle | Rebuild frontend: `docker compose build frontend` |
| Prometheus targets down | Token not written to file | Check `infra/prometheus/entrypoint.sh` executed |

### Webhook Fails

| Symptom | Cause | Fix |
| --- | --- | --- |
| 401 Unauthorized | Wrong webhook secret | Set `ADAPTIVE_GITHUB_WEBHOOK_SECRET=test-webhook-secret` |
| 401 Unauthorized | API token missing | Set `ADAPTIVE_API_TOKEN=sk-dev-demo-2026` |
| Review not created | GitHub PAT missing | Set `ADAPTIVE_GITHUB_PAT` |

### LLM Evaluation

To test with real LLM (requires API key):

```powershell
$env:ADAPTIVE_LLM_PROVIDER = "openai"
$env:ADAPTIVE_OPENAI_API_KEY = "sk-..."
python scripts/benchmark_agents.py --provider openai --out experiments/results/benchmark_openai.json
```

Estimated cost: ~$0.01–0.05 per review (gpt-4o-mini).

---

## Rollback / Cleanup

```powershell
# Stop and remove all containers
docker compose down

# Remove volumes (WARNING: deletes all data including reviews, feedback, memory)
docker compose down -v

# Remove images
docker rmi adaptive-review-backend:local adaptive-review-frontend:latest
```

---

## Support

- **Documentation:** `docs/` directory
- **Architecture:** `docs/ARCHITECTURE.md`
- **ARUM model:** `docs/ARUM.md`
- **Experiments:** `docs/EXPERIMENTS.md`
- **Deployment:** `docs/DEPLOYMENT.md`
- **Security:** `docs/SECURITY.md`
- **Testing:** `docs/TESTING.md`