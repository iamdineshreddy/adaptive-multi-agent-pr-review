"""Memory/RAG event capture tests."""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.observability.memory_rag import record_event


def _set_env(key: str, value: str) -> None:
    os.environ[key] = value


def test_record_event_appends_without_overwriting(tmp_path: Path) -> None:
    log = tmp_path / "events.jsonl"
    _set_env("ADAPTIVE_MEMORY_RAG_LOG", str(log))
    try:
        record_event(
            {
                "review_id": "r1",
                "repository_id": "repo1",
                "rag_executed": True,
                "rag_repo_hits": 3,
            }
        )
        record_event(
            {
                "review_id": "r2",
                "repository_id": "repo2",
                "rag_executed": False,
                "rag_repo_hits": None,
            }
        )
        lines = log.read_text(encoding="utf-8").strip().splitlines()
        assert len(lines) == 2
        e1 = json.loads(lines[0])
        e2 = json.loads(lines[1])
        assert e1["review_id"] == "r1"
        assert e1["rag_repo_hits"] == 3
        assert e2["review_id"] == "r2"
        assert e2["rag_repo_hits"] is None
    finally:
        os.environ.pop("ADAPTIVE_MEMORY_RAG_LOG", None)


def test_sensitive_keys_redacted(tmp_path: Path) -> None:
    log = tmp_path / "events.jsonl"
    _set_env("ADAPTIVE_MEMORY_RAG_LOG", str(log))
    try:
        record_event({"review_id": "r1", "api_token": "secret123", "secret_value": "x"})
        line = log.read_text(encoding="utf-8").strip()
        obj = json.loads(line)
        assert obj["api_token"] == "[REDACTED]"
        assert obj["secret_value"] == "[REDACTED]"
        assert "secret123" not in line
    finally:
        os.environ.pop("ADAPTIVE_MEMORY_RAG_LOG", None)


def test_missing_fields_preserved_as_null(tmp_path: Path) -> None:
    log = tmp_path / "events.jsonl"
    _set_env("ADAPTIVE_MEMORY_RAG_LOG", str(log))
    try:
        record_event({"review_id": "r1", "rag_latency_ms": None})
        obj = json.loads(log.read_text(encoding="utf-8").strip())
        assert obj["rag_latency_ms"] is None
        assert "timestamp_utc" in obj
    finally:
        os.environ.pop("ADAPTIVE_MEMORY_RAG_LOG", None)
