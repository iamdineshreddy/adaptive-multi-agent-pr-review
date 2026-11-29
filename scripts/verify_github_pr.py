import asyncio
import os
import sys

sys.path.insert(0, "backend")
from app.github.client import GitHubClient

async def main():
    token = os.environ["ADAPTIVE_GITHUB_PAT"]
    client = GitHubClient(base_url="https://api.github.com", token=token)
    try:
        pr = await client.get_pull_request("iamdineshreddy", "adaptive-multi-agent-pr-review", 3)
        print("PR:", pr.number, pr.title, "| state:", pr.state, "| files:", pr.changed_files, "| +", pr.additions, "-", pr.deletions)
        files = await client.get_pull_request_files("iamdineshreddy", "adaptive-multi-agent-pr-review", 3)
        print("Files fetched:", len(files))
        for f in files:
            print("  ", f.filename, f.status, "patch:", (f.patch or "")[:60].replace(chr(10), " "))
        commits = await client.get_pull_request_commits("iamdineshreddy", "adaptive-multi-agent-pr-review", 3)
        print("Commits:", len(commits))
        for c in commits:
            print("  ", c.sha[:8], c.author_login, (c.message or "")[:50].replace(chr(10), " "))
        reviews = await client.get_pull_request_reviews("iamdineshreddy", "adaptive-multi-agent-pr-review", 3)
        print("Reviews:", len(reviews))
    finally:
        await client.aclose()

asyncio.run(main())
