import json
import os
import re
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "SYNTHOS7")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
README_PATH = Path("README.md")

START_MARKER = "<!-- OSS_PRS:START -->"
END_MARKER = "<!-- OSS_PRS:END -->"
ORGS = ["sympy", "processing"]


def fetch_prs(org: str):
    url = f"https://api.github.com/search/issues?q=author:{USERNAME}+type:pr+org:{org}&sort=updated&order=desc&per_page=20"
    headers = {
        "User-Agent": "synthos7-readme-updater",
        "Accept": "application/vnd.github+json",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8")).get("items", [])


def badge(status: str) -> str:
    if status == "merged":
        return "![Merged](https://img.shields.io/badge/MERGED-8957E5?style=flat-square&logo=git&logoColor=white)"
    if status == "open":
        return "![Open](https://img.shields.io/badge/OPEN-238636?style=flat-square&logo=git&logoColor=white)"
    return "![Closed](https://img.shields.io/badge/CLOSED-6E7681?style=flat-square&logo=git&logoColor=white)"


def build_table():
    rows = []
    merged_count = 0
    open_count = 0

    for org in ORGS:
        items = fetch_prs(org)
        for item in items:
            repo = item["repository_url"].replace("https://api.github.com/repos/", "")
            num = item["number"]
            title = item["title"].replace("|", "\\|")
            url = item["html_url"]
            pr_info = item.get("pull_request") or {}
            if pr_info.get("merged_at"):
                status = "merged"
                merged_count += 1
            elif item["state"] == "open":
                status = "open"
                open_count += 1
            else:
                status = "closed"
            rows.append(
                f"| **`{repo}`** | [#{num}]({url}) | {title} | {badge(status)} |"
            )

    if not rows:
        return None

    header = (
        f'<p align="center"><sub>Auto-synced daily via GitHub Actions &nbsp;·&nbsp; '
        f"<b>{merged_count} Merged</b> &nbsp;·&nbsp; <b>{open_count} Open</b></sub></p>\n\n"
        "| Org / Repo | PR | Title | Status |\n"
        "| :--- | :---: | :--- | :---: |\n"
    )
    return header + "\n".join(rows)


def main():
    table = build_table()
    if not table:
        print("No PRs found; leaving README untouched.")
        return

    content = README_PATH.read_text(encoding="utf-8")
    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
        re.DOTALL,
    )
    if not pattern.search(content):
        print("Markers not found in README.md")
        return

    replacement = f"{START_MARKER}\n{table}\n{END_MARKER}"
    updated = pattern.sub(replacement, content)
    if updated != content:
        README_PATH.write_text(updated, encoding="utf-8")
        print("Updated OSS PR table in README.md")
    else:
        print("OSS PR table already up to date.")


if __name__ == "__main__":
    main()
