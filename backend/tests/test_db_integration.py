"""Database integration tests (skipped when no PostgreSQL is reachable).

Locally we have no PostgreSQL server, so these tests self-skip with a clear
reason. CI/dev machines that set ``ADAPTIVE_DATABASE_URL`` to a real database
exercise the full schema round-trip.
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.config.settings import get_settings
from app.database import SessionFactory, create_db_engine
from app.models import Base, Repository, User
from app.queue.db import fetch_priority_score, mark_review_failed
from app.webhooks.ingest import IngestOutcome, SqlReviewIngester
from app.webhooks.schemas import PullRequestWebhookEvent

pytestmark = pytest.mark.usefixtures("isolated_db_engine")


async def _require_db() -> None:
    engine = create_async_engine(get_settings().database_url)
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
            # The schema requires pgvector; skip cleanly when it is unavailable
            # instead of failing later on CREATE EXTENSION vector.
            if (
                await conn.execute(
                    text("SELECT 1 FROM pg_extension WHERE extname = 'vector' LIMIT 1")
                )
            ).scalar() is None:
                pytest.skip(
                    f"pgvector extension not available at "
                    f"{get_settings().database_url}; "
                    "skipping integration tests."
                )
    except Exception as exc:  # pragma: no cover - environment dependent
        pytest.skip(
            f"PostgreSQL not reachable at {get_settings().database_url} "
            f"({type(exc).__name__}); skipping integration tests."
        )
    finally:
        await engine.dispose()


async def _reset_schema(engine: AsyncEngine) -> None:
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)


async def test_schema_roundtrip() -> None:
    """Create all tables, insert a row, read it back."""
    await _require_db()
    engine = create_db_engine()
    try:
        await _reset_schema(engine)
        repo_name = f"integration/{uuid.uuid4().hex[:8]}"
        async with SessionFactory() as session, session.begin():
            session.add(
                Repository(
                    github_id=123456789,
                    full_name=repo_name,
                    default_branch="main",
                    main_language="python",
                )
            )
        async with SessionFactory() as session:
            rows = (
                (
                    await session.execute(
                        text("SELECT full_name FROM repositories WHERE full_name = :n"),
                        {"n": repo_name},
                    )
                )
                .scalars()
                .all()
            )
            assert rows == [repo_name]
    finally:
        await engine.dispose()


async def test_uuid_pk_defaults_populated() -> None:
    """Inserting without an explicit id yields a populated UUID."""
    await _require_db()
    engine = create_db_engine()
    try:
        await _reset_schema(engine)
        async with SessionFactory() as session, session.begin():
            session.add_all([User(github_login="u1"), User(github_login="u2")])
        async with SessionFactory() as session:
            users = (
                (await session.execute(text("SELECT github_login FROM users")))
                .scalars()
                .all()
            )
            assert set(users) == {"u1", "u2"}
    finally:
        await engine.dispose()


async def _webhook_payload() -> dict:
    return {
        "action": "opened",
        "number": 17,
        "pull_request": {
            "id": 9001,
            "number": 17,
            "title": "Integration PR",
            "state": "open",
            "user": {"login": "integration", "id": 1},
            "base": {"ref": "main", "sha": "base-sha"},
            "head": {"ref": "feature", "sha": "head-sha"},
            "changed_files": 2,
            "additions": 25,
            "deletions": 3,
        },
        "repository": {
            "id": 42424242,
            "full_name": f"integration/ingest-{uuid.uuid4().hex[:8]}",
            "default_branch": "main",
            "language": "python",
        },
        "installation": {"id": 7},
    }


async def test_webhook_ingest_creates_review() -> None:
    """SqlReviewIngester persists repo/PR and creates a queued review."""
    await _require_db()
    engine = create_db_engine()
    try:
        await _reset_schema(engine)
        event = PullRequestWebhookEvent.model_validate(await _webhook_payload())
        ingester = SqlReviewIngester(SessionFactory)
        delivery = str(uuid.uuid4())

        first = await ingester.ingest(event, delivery)
        assert isinstance(first, IngestOutcome)
        assert first.created is True
        assert first.priority is not None
        assert first.priority.score >= 0

        duplicate = await ingester.ingest(event, delivery)
        assert duplicate.created is False
        assert duplicate.review_id == first.review_id

        async with SessionFactory() as session:
            count = (
                await session.execute(
                    text("SELECT COUNT(*) FROM reviews WHERE github_delivery_id = :d"),
                    {"d": delivery},
                )
            ).scalar()
            assert count == 1
    finally:
        await engine.dispose()


async def _seed_review(engine: AsyncEngine) -> uuid.UUID:
    """Create a repository + PR + review and return the review id."""
    repo_id = uuid.uuid4()
    pr_id = uuid.uuid4()
    review_id = uuid.uuid4()
    async with engine.begin() as conn:
        await conn.execute(
            text(
                "INSERT INTO repositories (id, github_id, full_name, default_branch) "
                "VALUES (:id, :gid, :name, 'main')"
            ),
            {
                "id": repo_id,
                "gid": 7001,
                "name": f"integration/queue-{uuid.uuid4().hex[:8]}",
            },
        )
        await conn.execute(
            text(
                "INSERT INTO pull_requests (id, repository_id, github_pr_id, number, "
                "title, author_login, base_ref, head_ref, head_sha, state, "
                "changed_files, additions, deletions) "
                "VALUES (:id, :rid, 7, 7, 't', 'a', 'main', 'feat', 'sha', "
                "'OPEN', 1, 2, 0)"
            ),
            {"id": pr_id, "rid": repo_id},
        )
        await conn.execute(
            text(
                "INSERT INTO reviews (id, pull_request_id, repository_id, status, "
                "mode, priority_score, risk_class, github_delivery_id) "
                "VALUES (:id, :prid, :rid, 'QUEUED', 'OPENED', 6.5, 'MEDIUM', :d)"
            ),
            {"id": review_id, "prid": pr_id, "rid": repo_id, "d": str(uuid.uuid4())},
        )
    return review_id


async def test_queue_failure_helpers() -> None:
    """fetch_priority_score reads and mark_review_failed flips to FAILED+reason."""
    await _require_db()
    engine = create_db_engine()
    try:
        await _reset_schema(engine)
        review_id = await _seed_review(engine)

        assert await fetch_priority_score(SessionFactory, review_id) == 6.5

        failed = await mark_review_failed(
            SessionFactory, review_id, "exhausted retries"
        )
        assert failed is True
        async with SessionFactory() as session:
            row = (
                await session.execute(
                    text("SELECT status, failure_reason FROM reviews WHERE id = :id"),
                    {"id": review_id},
                )
            ).one()
            assert row.status == "FAILED"
            assert row.failure_reason == "exhausted retries"
    finally:
        await engine.dispose()


async def test_dead_letter_row_persists() -> None:
    """dead_letters table round-trips a dead-letter record."""
    await _require_db()
    engine = create_db_engine()
    try:
        await _reset_schema(engine)
        review_id = await _seed_review(engine)
        async with engine.begin() as conn:
            await conn.execute(
                text(
                    "INSERT INTO dead_letters (id, review_id, delivery_id, queue_name, "
                    "task_name, error, attempts) "
                    "VALUES (:id, :rid, 'd1', 'pr_ingestion_queue', "
                    "'queue.enqueue_review', 'boom', 5)"
                ),
                {"id": uuid.uuid4(), "rid": review_id},
            )
        async with SessionFactory() as session:
            count = (
                await session.execute(text("SELECT COUNT(*) FROM dead_letters"))
            ).scalar()
            assert count == 1
    finally:
        await engine.dispose()


async def test_priority_store_via_redis() -> None:
    """Redis sorted-set scheduling round-trip (skips without a broker host)."""
    import redis.asyncio as redis

    from app.queue.priority import RedisPriorityStore

    client = redis.Redis.from_url(get_settings().redis_url)
    try:
        await client.ping()
    except Exception as exc:  # pragma: no cover - environment dependent
        pytest.skip(
            f"Redis not reachable at {get_settings().redis_url} "
            f"({type(exc).__name__}); skipping priority-store test."
        )
    finally:
        await client.aclose()

    store = RedisPriorityStore()
    try:
        await store.reset()
        r1, r2 = uuid.uuid4(), uuid.uuid4()
        await store.enqueue(r1, 4.0, 1)
        await store.enqueue(r2, 9.0, 2)
        entry = await store.pop_highest()
        assert entry is not None
        assert entry.review_id == r2
        assert entry.score == 9.0
        assert await store.size() == 1
    finally:
        await store.aclose()


async def test_priority_store_pops_highest_then_fifo_ties_via_redis() -> None:
    """Highest score pops first; equal scores pop in FIFO ordinal order (QUEUE.md §2).

    Regression guard: ``pop_highest`` used to read ``zrange(0, 0)`` (the *lowest*
    score), which inverted the dispatch order under a live broker.
    """
    import redis.asyncio as redis

    from app.queue.priority import RedisPriorityStore

    client = redis.Redis.from_url(get_settings().redis_url)
    try:
        await client.ping()
    except Exception as exc:  # pragma: no cover - environment dependent
        pytest.skip(
            f"Redis not reachable at {get_settings().redis_url} "
            f"({type(exc).__name__}); skipping priority-store test."
        )
    finally:
        await client.aclose()

    store = RedisPriorityStore()
    try:
        await store.reset()
        older, newer, higher = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
        await store.enqueue(older, 5.0, 7)
        await store.enqueue(newer, 5.0, 9)
        await store.enqueue(higher, 6.0, 8)

        first = await store.pop_highest()
        assert first is not None
        assert first.review_id == higher
        assert first.score == 6.0

        tie_a = await store.pop_highest()
        tie_b = await store.pop_highest()
        assert tie_a is not None and tie_b is not None
        # equal score -> the smaller FIFO ordinal (older enqueue) wins
        assert [tie_a.review_id, tie_b.review_id] == [older, newer]
        assert [tie_a.ordinal, tie_b.ordinal] == [7, 9]
        assert await store.size() == 0
        assert await store.pop_highest() is None
    finally:
        await store.aclose()
