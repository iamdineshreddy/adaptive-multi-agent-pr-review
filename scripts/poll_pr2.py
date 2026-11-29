import asyncio, json, os, time
import httpx

API = "http://127.0.0.1:8000"
TOKEN = os.environ["ADAPTIVE_API_TOKEN"]
client = None

async def main():
    async with httpx.AsyncClient(base_url=API, headers={"Authorization": f"Bearer {TOKEN}"}, timeout=30) as c:
        rid2 = "a8211131-7239-4d1d-b013-2561a12dc913"
        started = time.monotonic()
        last = None
        while time.monotonic() - started < 300:
            d = (await c.get(f"/api/v1/reviews/{rid2}")).json()
            st = d.get("status")
            if st != last:
                print(f"  review2 status={st} findings={len(d.get('findings') or [])}")
                last = st
            if st in ("PUBLISHED", "FAILED", "COMPLETED"):
                break
            await asyncio.sleep(5)
        d2 = (await c.get(f"/api/v1/reviews/{rid2}")).json()
        print("PR2 final status:", d2.get("status"))
        print("PR2 findings:", len(d2.get("findings") or []))
        print("PR2 notes:")
        for n in (d2.get("supervisor_notes") or []):
            print("   -", n)
        # memory for repo: need repo id. Get from review detail? Not exposed. Try list repositories.
        repos = (await c.get("/api/v1/repositories")).json()
        print("repositories:", repos)
        for r in repos:
            mem = await c.get(f"/api/v1/repositories/{r['id']}/memory")
            print(f"  repo {r['full_name']} memory:", mem.status_code, (mem.text[:200] if mem.status_code != 200 else "ok"))
            fb = await c.get(f"/api/v1/repositories/{r['id']}/feedback")
            print(f"  repo {r['id']} feedback count:", len(fb.json()) if fb.status_code == 200 else fb.status_code)

asyncio.run(main())