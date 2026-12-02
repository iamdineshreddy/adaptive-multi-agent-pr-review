# Adaptive Multi-Agent AI System for GitHub Pull Request Review

A production-oriented research prototype that reviews GitHub Pull Requests with an
asynchronous, queue-driven, multi-agent architecture. The system separates **issue
detection** from **finding selection** and adapts to developer feedback through
repository-specific review memory.

This project exists to solve two problems:

1. Detect potential issues in a Pull Request.
2. Decide which detected issues are actually worth showing to developers.

**Problem 2 is the main research contribution.**

---

## Why this is not a "basic AI code reviewer"

Existing AI code-review systems generate findings but commonly suffer from:

- too many comments per PR
- duplicate findings from different agents/prompts
- generic recommendations that ignore repository context
- false positives and low-priority noise
- repeated comments for previously rejected issues
- no learning from developer feedback

This system treats **selection** as a first-class, measurable research problem rather
than an afterthought on top of an LLM prompt.

---

## Core research idea

A strict separation is enforced architecturally between:

| Layer | Question | Artefact |
| --- | --- | --- |
| **Detection** | "What problems might exist?" | Candidate findings (raw, unfiltered) |
| **Decision** | "Which findings should actually be shown?" | Published findings (budget-constrained, ranked, deduplicated) |

The decision layer is implemented as a measurable scoring mechanism called the
**Adaptive Review Utility Model (ARUM)** — not as an unstructured "ask the LLM to rank
everything" prompt.

See [docs/ARUM.md](docs/ARUM.md).

---

## High-level architecture

```text
GitHub PR (webhook event)
        |
        v
  Webhook Service  (HMAC verify, validate, idempotency)
        |
        v
  FastAPI  ->  priority score -> pr_ingestion_queue (Celery/Redis)
        |
        v
  Priority zset  ->  scheduler pops highest -> orchestrator.run_review
        |
        v
  Orchestrator (LangGraph state machine)
    1. Supervisor plans the fan-out
    2. Agent task queue -> [security | quality | performance | architecture | standards]
                          (parallel workers, bounded retries, hard timeouts)
    3. Finding consolidation + cross-agent redundancy detection
    4. ARUM decision layer (8 features, weighted utility, deterministic rank)
    5. Adaptive review budget + safety gates (critical findings never silenced)
        |
        v
  DECIDING checkpoint  ->  publisher_queue  ->  GitHub Publisher (posts review + inline comments)
        |
        v
  PUBLISHED  ->  Developer feedback  ->  repository memory (decay)  ->  RAG  ->  weight learning
        |
        v
  Next review  -> iterative re-review of changed regions only
```

Full details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

---

## Feature summary

- GitHub webhook ingestion with signature verification
- Pull Request priority queue (configurable weights, documented scoring)
- Celery + Redis worker architecture (async, parallel, retryable, dead letters)
- Five specialized review agents + a Supervisor, LangGraph-orchestrated
- Structured finding data model (no hidden chain-of-thought exposed)
- Cross-agent semantic redundancy detection (embeddings + cosine + proximity)
- ARUM with eight dimensional features, versioned weights, deterministic ranking
- Adaptive review budget controller with non-negotiable safety gates
- **GitHub Publisher**: posts ARUM-selected findings as a PR review with inline comments (idempotent, claim-based, degrades off-diff findings to review body)
- Developer feedback loop (feedback and "code changed" kept conceptually separate)
- Repository-specific adaptive memory with temporal decay
- pgvector RAG over historical findings, standards, and resolutions
- Targeted iterative review across PR updates (resolved / stale / keep)
- Agent disagreement handling
- FastAPI + SQLAlchemy + asyncpg + Alembic
- Bearer-token auth/authz, admin write actions + audit trail (Phase 15)
- Langfuse / Prometheus / Grafana observability (+ a worker-scrape exporter)
- React + TypeScript + Tailwind dashboard
- Docker Compose deployment (api / worker / scheduler / redis / postgres /
  frontend / prometheus / grafana)
- Reproducible experiment harness (label pre-processing, baselines, ablations)

---

## Quick start

See [docs/SETUP.md](docs/SETUP.md) and [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

Local:

```bash
cd backend
python -m venv .venv
pip install -e ".[dev,all]"
cp ../.env.example .env
alembic upgrade head                # needs PostgreSQL
uvicorn app.main:app --reload       # http://localhost:8000/api/docs
pytest -q                           # 600 passed / 15 skipped (no infra)
```

Full stack (needs a Docker host):

```bash
cp .env.example .env                # fill tokens/secrets
docker compose up --build -d        # dashboard :80, grafana :3000, prometheus :9090
```

---

## Repository layout

```text
backend/
    app/
        adaptive/       ARUM: features, weights, scoring, selection gates,
                        decay, RAG, feedback, learning
        agents/         Five review agents, prompts, LLM provider, diff tooling
        api/            FastAPI routes (dashboard, feedback, admin, monitoring)
        consolidation/  Cross-agent redundancy grouping (embeddings + proximity)
        experiments/    Selection-layer experiment harness (modes, metrics, runner)
        github/         Webhook verification + GitHub REST client / scope building
        models/         SQLAlchemy ORM models + enums
        webhooks/       Ingest, priority scoring, dispatch, rate limiting
        orchestrator/   LangGraph state machine, store, iteration engine
        queue/          Celery app, tasks, priority zset, dead letters
        security/       Bearer tokens, authz, rate limiting
        middleware/     Body-limit enforcement
        database/       Async engine, session factory
        config/         pydantic-settings configuration
        monitoring/     Prometheus, Langfuse, structured logging
    tests/              597 tests (unit + gated live-service lanes)
    alembic/            Schema migrations
frontend/               React + TypeScript + Tailwind dashboard (Vite)
infra/
    docker/             Backend + frontend Dockerfiles, entrypoints, nginx conf
    prometheus/         Scrape config (api + worker exporters)
    grafana/            Provisioning + adaptive-review dashboard
docs/                   Design + research documentation
experiments/            Preprocessing, run_all, sample corpus (real run executed)
datasets/               Dataset registration + labelling rules
docker-compose.yml      Full platform stack
```

---

## Current status

All roadmap phases are implemented and gated except the parts that are
explicitly **deferred to a part 2** (documented in [docs/ROADMAP.md](docs/ROADMAP.md), never
silently cut):

- **Phases 0–15** done: design, ingestion, queue, agents, orchestration,
  consolidation, ARUM, budget gates, memory+RAG, feedback+learning, iterative
  review, dashboard, observability, security.
- **Phase 16 part 1** done: QA gates codified — [docs/TESTING.md](docs/TESTING.md) (suite lanes,
  gate commands, live-service self-skip), failure-scenario coverage map, queue /
  webhook / pipeline test seams. **Part 2** (worker-crash / restarted-in-flight
  scenario) authored as a live-gated self-skip suite; its execution and the
  broker-transport run need the Phase 18 stack.
- **Publisher (component J) done**: `backend/app/publisher/` — claim-based
  idempotent publication of ARUM-selected findings as a GitHub PR review with
  inline comments; off-diff findings degrade to the review body; transient
  errors release the claim for retry, permanent errors dead-letter. Celery
  tasks on `publisher_queue` with bounded retries + backoff. 29 publisher
  tests (12 service + 9 task + 4 integration + 4 iteration).
- **Phase 17 done** (parts 1 and 2): reproducible experiment harness
  (`app/experiments` + `experiments/`) with label pre-processing, B1–B5 +
  A1–A6 ablation modes over the real `app.adaptive` machinery, and the
  experiment test lane (`tests/test_experiments_*.py`); plotting tooling
  (`plots` extra, `experiments/run/plot_summary.py`) executed on the real
  corpus. The `github-codereview` corpus (Li et al.
  CodeReview archive, Zenodo, CC-BY-4.0 — `datasets/README.md`) was
  downloaded, ingested, and annotated, and the full run
  (`run_all.py --corpus datasets/annotation/pass2/raw.jsonl --seed 0`)
  produced the results table in [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md) §9; figures render
  with a baked-in footnote (PNGs/CSVs gitignored).
- **Phase 18 part 1** done: Docker Compose topology, images, worker metrics
  exporter, beat scheduler, deployment runbook. **Part 2** in progress: the
  live `docker compose up` boot smoke is authored (`tests/test_integration_compose_smoke.py`,
  6 scenarios, self-skips) — execution plus the Phase 16 part 2 broker run still
  need a Docker host and have not been executed.
- **Phase 19** done: this README, [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) refinement,
  [docs/RESEARCH.md](docs/RESEARCH.md), [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md) finalisation.

**Nothing not implemented is claimed.** Quantities that no harness output
measures (latency, tokens, cost, queue throughput, NDCG/MRR) stay labelled
"NOT MEASURED" in [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md); the B1 row is "NOT MEASURED"
(0 trainable candidates). Live Docker/GitHub E2E validation requires
infrastructure not available in this environment.

Suite today: **600 passed / 15 skipped** (all 15 are live-service: PostgreSQL + Redis)
Compose-smoke — all lanes self-skip when the services are unreachable),
ruff + ruff-format + strict mypy clean, 85% line coverage over
`backend/app`. See [docs/TESTING.md](docs/TESTING.md).

---

## Documentation index

| Document | Purpose |
| --- | --- |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | System architecture, components, data flow, decision log |
| [docs/ARUM.md](docs/ARUM.md) | Adaptive Review Utility Model design |
| [docs/DATABASE.md](docs/DATABASE.md) | PostgreSQL ER design, indexes, migrations |
| [docs/API.md](docs/API.md) | HTTP API specification |
| [docs/QUEUE.md](docs/QUEUE.md) | Queue architecture and priority policy |
| [docs/AGENTS.md](docs/AGENTS.md) | Agent design, prompts policy, outputs |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Development phases, status, split notes |
| [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md) | Evaluation methodology, baselines, ablation |
| [docs/RESEARCH.md](docs/RESEARCH.md) | Research positioning, related work, integrity statement |
| [docs/SECURITY.md](docs/SECURITY.md) | Security model and threat considerations |
| [docs/TESTING.md](docs/TESTING.md) | QA gates, suite lanes, coverage baseline |
| [docs/SETUP.md](docs/SETUP.md) | Local development setup |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | Compose deployment + operations runbook |

---

## Research integrity

The complete project incl. dataset (`github-codereview`), baselines, ablation studies,
and reproducible experiment scripts is documented. **No experimental results will be
fabricated.** If an experiment has not been executed, the corresponding report states
"Results pending experimental validation". See [docs/RESEARCH.md](docs/RESEARCH.md) for the contribution
statement and citation policy.

