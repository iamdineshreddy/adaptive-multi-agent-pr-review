import asyncio, httpx, json, csv, os
from pathlib import Path

API = "http://127.0.0.1:8000"
TOKEN = os.environ["ADAPTIVE_API_TOKEN"]

async def main():
    async with httpx.AsyncClient(base_url=API, headers={"Authorization": f"Bearer {TOKEN}"}, timeout=30) as c:
        reviews = (await c.get("/api/v1/reviews?limit=100")).json()
        items = reviews.get("items", reviews) if isinstance(reviews, dict) else reviews
        out_rows = []
        for r in items:
            rid = r["id"]
            detail = (await c.get(f"/api/v1/reviews/{rid}")).json()
            for f in (detail.get("findings") or []):
                out_rows.append({
                    "finding_id": f["id"],
                    "review_id": rid,
                    "pr_number": detail["pull_request"]["number"],
                    "file_path": f["file_path"],
                    "line_start": f.get("line_start"),
                    "category": f["category"],
                    "severity": f["severity"],
                    "confidence": f.get("confidence"),
                    "title": f["title"],
                    "arum_utility": f.get("arum_utility"),
                    "publication_status": f["publication_status"],
                    "relevance_grade": "",  # to be filled by human grader (0-3)
                    "grader_notes": "",
                })
    out = Path("datasets/grading/real_pr_findings.csv")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out_rows[0].keys()) if out_rows else [])
        w.writeheader()
        for row in out_rows:
            w.writerow(row)
    print(f"wrote {len(out_rows)} findings to {out}")

asyncio.run(main())