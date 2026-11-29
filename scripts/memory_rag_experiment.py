"""Two-PR repository memory & RAG experiment (dry-run publishing).

Uses the live stack (api/worker/postgres/redis) with the offline provider.
No paid LLM calls, no real GitHub comment publication beyond the existing
publisher (which posts to PR #3 — already verified; this run reuses it).
"""
import asyncio
import json
import os
import time
from pathlib import Path

import httpx

API = os.getenv("ADAPTIVE_E2E_API", "http://127.0.0.1:8000")
GH_TOKEN = os.environ["ADAPTIVE_GITHUB_PAT"]
WH_SECRET = os.environ["ADAPTIVE_GITHUB_WEBHOOK_SECRET"]
API_TOKEN = os.environ["ADAPTIVE_API_TOKEN"]
REPO = "iamdineshreddy/adaptive-multi-agent-pr-review"
PR = 3

import hashlib, hmac, secrets


def sign(body: bytes) -> str:
    return "sha256=" + hmac.new(WH_SECRET.encode(), body, hashlib.sha256).hexdigest()


async def build_payload(gh, action):
    pr = (await gh.get(f"/repos/{REPO}/pulls/{PR}")).json()
    return {
        "action": action,
        "number": pr["number"],
        "pull_request": {
            "id": pr["id"], "number": pr["number"], "title": pr["title"],
            "state": pr["state"], "draft": pr.get("draft", False),
            "user": {"login": (pr.get("user") or {}).get("login")},
            "base": {"ref": pr["base"]["ref"], "sha": pr["base"]["sha"]},
            "head": {"ref": pr["head"]["ref"], "sha": pr["head"]["sha"]},
            "changed_files": pr.get("changed_files", 0),
            "additions": pr.get("additions", 0), "deletions": pr.get("deletions", 0),
        },
        "repository": {
            "id": pr["base"]["repo"]["id"], "full_name": pr["base"]["repo"]["full_name"],
            "default_branch": pr["base"]["repo"]["default_branch"],
            "language": pr["base"]["repo"].get("language"),
            "owner": {"login": pr["base"]["repo"]["owner"]["login"]},
            "private": pr["base"]["repo"].get("private", False),
        },
        "sender": {"login": (pr.get("user") or {}).get("login")},
    }


async def send_webhook(client, payload):
    body = json.dumps(payload, separators=(",", ":")).encode()
    headers = {
        "Content-Type": "application/json",
        "X-GitHub-Event": "pull_request",
        "X-GitHub-Delivery": f"mem-{secrets.token_hex(4)}",
        "X-Hub-Signature-256": sign(body),
    }
    r = await client.post("/api/v1/webhooks/github", content=body, headers=headers)
    r.raise_for_status()
    return r.json()["review_id"]


async def poll(client, review_id, timeout=300):
    started = time.monotonic()
    last = None
    while time.monotonic() - started < timeout:
        d = (await client.get(f"/api/v1/reviews/{review_id}")).json()
        st = d.get("status")
        if st != last:
            print(f"  review {review_id[:8]} status={st} findings={len(d.get('findings') or [])}")
            last = st
        if st in ("PUBLISHED", "FAILED", "COMPLETED"):
            return d
        await asyncio.sleep(3)
    return (await client.get(f"/api/v1/reviews/{review_id}")).json()


async def main():
    result = {"pr1": {}, "pr2": {}, "isolation": {}}
    async with httpx.AsyncClient(base_url="https://api.github.com", headers={"Authorization": f"Bearer {GH_TOKEN}", "Accept": "application/vnd.github+json"}, timeout=30) as gh:
        async with httpx.AsyncClient(base_url=API, headers={"Authorization": f"Bearer {API_TOKEN}"}, timeout=30) as client:
            # PR1
            print("=== PR1 (opened) ===")
            p1 = await build_payload(gh, "opened")
            rid1 = await send_webhook(client, p1)
            print("review1:", rid1)
            d1 = await poll(client, rid1)
            result["pr1"]["review_id"] = rid1
            result["pr1"]["status"] = d1.get("status")
            result["pr1"]["findings"] = len(d1.get("findings") or [])
            result["pr1"]["notes"] = d1.get("supervisor_notes") or []
            # submit feedback for first finding (positive)
            findings = d1.get("findings") or []
            if findings:
                fid = findings[0]["id"]
                # resolve repo id from backend? use review's repository via DB not exposed; feedback needs review_id+finding_id
                fb = await client.post("/api/v1/feedback", json={
                    "review_id": rid1, "finding_id": fid, "outcome": "ACCEPTED",
                })
                print("feedback1:", fb.status_code, fb.text[:200])
                result["pr1"]["feedback_status"] = fb.status_code
            # PR2 (synchronize)
            print("=== PR2 (synchronize) ===")
            p2 = await build_payload(gh, "synchronize")
            rid2 = await send_webhook(client, p2)
            print("review2:", rid2)
            d2 = await poll(client, rid2)
            result["pr2"]["review_id"] = rid2
            result["pr2"]["status"] = d2.get("status")
            result["pr2"]["findings"] = len(d2.get("findings") or [])
            result["pr2"]["notes"] = d2.get("supervisor_notes") or []
            # isolation: query a different repo's memory (use a random repo id)
            import uuid
            other = str(uuid.uuid4())
            r = await client.get(f"/api/v1/repositories/{other}/memory")
            result["isolation"]["other_repo_memory_status"] = r.status_code
            print("isolation other-repo memory:", r.status_code)
    out = Path("experiments/results/memory_rag_experiment.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


asyncio.run(main())