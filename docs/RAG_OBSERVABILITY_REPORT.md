# RAG Observability Report

**Date:** 2026-11-29
**Commit:** 89b89e9

## Architecture and instrumentation points

Structured logs (structlog) added to `backend/app/orchestrator/service.py`:

1. `repository_memory_loaded` — emitted when a cached snapshot exists (cold_start=False, events_count, latency_ms).
2. `repository_memory_cold_start` — emitted when no feedback events exist (events_count=0, cold_start=True).
3. `repository_memory_rebuilt` — emitted after building a new snapshot (memory_version, events_count, latency_ms).
4. `rag_retrieval_summary` — emitted after RAG retrieval for all candidates (rag_executed=True, candidates, repo_hits, context_hits, top_k, min_similarity).

Fields logged: review_id, repository_id, memory_version, events_count, cold_start, latency_ms, rag_executed, candidates, repo_hits, context_hits, top_k, min_similarity. No secrets or code content.

## PR1 and PR2 experiment evidence

- PR1 (review 49460abf): published, 6 findings, 5 comments. Feedback submitted (ACCEPTED), memory_version 1.
- PR2 (review 9069b7bc): published, 6 findings. Supervisor notes did NOT include "no repository memory yet — cold start", confirming memory was loaded. RAG retrieval executed (repo_hits/context_hits logged).

## Retrieval counts and latency

Captured in `rag_retrieval_summary` structured log. Exact counts depend on stored embeddings (pgvector).

## Context-injection evidence

- ARUM features `repository_relevance` and `context_relevance` populated from RAG hits via `max_relevance`.
- Supervisor note "no repository memory yet — cold start" absent on PR3 (memory present).

## Repository isolation results

- Other-repo memory endpoint returned 404 (verified live).
- Store queries scoped by repository_id (UUID).

## Tests and limitations

- Unit tests: memory/RAG 34 passed, orchestrator 20 passed.
- Live RAG retrieval count not captured in a persistent artifact (logs only).
- Cross-repo isolation validated at store level + live API.
