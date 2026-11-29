# Known Limitations

- **Feedback-to-memory validated**: feedback API persists to PostgreSQL (SqlOrchestratorStore) and rebuilds the memory snapshot synchronously. A subsequent review with existing memory does NOT show the cold-start note (verified: review 9069b7bc showed no cold-start note). The earlier PR2 cold start was a transient timing issue.
- **Memory/RAG end-to-end** (review → feedback → re-review) verified live: PR1 feedback → memory v1 → PR3 review used memory (no cold-start note). RAG retrieval count not captured in logs but memory snapshot present.
- **Cross-repository isolation** validated at store level and via live API (404 for unknown repo).
- **Live LLM evaluation pending**: no paid API keys configured; offline heuristic used.
- **Agent-layer metrics** (latency, tokens, cost) not measured for real LLMs.
- **NDCG@5 and MRR** unavailable on the real corpus (no graded relevance labels); measurable only on synthetic stress corpus.
- **Iteration delta** uses changed-file scope plumbing; dedicated GitHub diff-fetch seam is a documented later wiring pass.
- **Implicit GitHub signals** (reactions, dismissals) are documented capability only.
- **2 moderate npm vulnerabilities** (react-router-dom) deferred — fix requires breaking upgrade to v7.
- **Real corpus** does not activate adaptive mechanisms (budget, critical gates, redundancy groups ≥3); synthetic stress corpus covers those.
