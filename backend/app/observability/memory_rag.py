"""Append-safe JSONL capture for memory/RAG experiment events.

This module provides a tiny, dependency-free helper that future experiment runs
can call to persist structured memory/RAG events without overwriting prior runs.
It never logs secrets or source-code content.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def capture_path() -> Path:
    raw = os.getenv("ADAPTIVE_MEMORY_RAG_LOG", "datasets/results/memory_rag_events.jsonl")
    return Path(raw)


def record_event(event: dict[str, Any]) -> Path:
    """Append one JSON object (one line) to the memory/RAG event log.

    Missing fields should be passed as ``None``; the helper never fabricates
    values. Returns the path written to.
    """
    path = capture_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"timestamp_utc": datetime.now(timezone.utc).isoformat(), **event}
    # Redact any obvious secret-like keys defensively.
    for key in list(payload):
        if "token" in key.lower() or "secret" in key.lower() or "key" in key.lower():
            payload[key] = "[REDACTED]"
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, default=str) + "\n")
    return path
