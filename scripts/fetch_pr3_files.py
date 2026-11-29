import httpx, os

token = os.environ["ADAPTIVE_GITHUB_PAT"]
headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
r = httpx.get("https://api.github.com/repos/iamdineshreddy/adaptive-multi-agent-pr-review/pulls/3/files", headers=headers)
print(r.status_code)
for f in r.json():
    print("=====", f["filename"], "status:", f["status"], "additions:", f["additions"])
    print(f.get("patch", ""))
PY