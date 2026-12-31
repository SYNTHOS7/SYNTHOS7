import html
import json
import os
import re
import urllib.request
from collections import defaultdict
from pathlib import Path

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "SYNTHOS7")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
README_PATH = Path("README.md")
ASSETS_DIR = Path("assets")
ASSETS_DIR.mkdir(exist_ok=True)

START_MARKER = "<!-- OSS_PRS:START -->"
END_MARKER = "<!-- OSS_PRS:END -->"
ORGS = ["sympy", "processing"]

LANG_COLORS = {
    "TypeScript": "#3178c6",
    "JavaScript": "#f1e05a",
    "Python": "#3572A5",
    "HTML": "#e34c26",
    "CSS": "#663399",
    "C": "#555555",
    "C++": "#f34b7d",
    "Shell": "#89e051",
    "Dockerfile": "#384d54",
    "PLpgSQL": "#336790",
    "Jupyter Notebook": "#DA5B0B",
}


def api_get(url: str):
    headers = {
        "User-Agent": "synthos7-readme-updater",
        "Accept": "application/vnd.github+json",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_prs(org: str):
    url = f"https://api.github.com/search/issues?q=author:{USERNAME}+type:pr+org:{org}&sort=updated&order=desc&per_page=20"
    return api_get(url).get("items", [])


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
        return None, merged_count, open_count

    header = (
        f'<p align="center"><sub>Auto-synced daily via GitHub Actions &nbsp;·&nbsp; '
        f"<b>{merged_count} Merged</b> &nbsp;·&nbsp; <b>{open_count} Open</b></sub></p>\n\n"
        "| Org / Repo | PR | Title | Status |\n"
        "| :--- | :---: | :--- | :---: |\n"
    )
    return header + "\n".join(rows), merged_count, open_count


def render_stats_svg(user: dict, total_stars: int, merged_prs: int, open_prs: int):
    public_repos = user.get("public_repos", 0)
    followers = user.get("followers", 0)

    items = [
        ("Public Repositories", str(public_repos)),
        ("Total Stars Earned", str(total_stars)),
        ("OSS PRs Merged", str(merged_prs)),
        ("OSS PRs Open", str(open_prs)),
        ("GitHub Followers", str(followers)),
    ]

    rows_svg = []
    for i, (label, val) in enumerate(items):
        y = 68 + i * 24
        rows_svg.append(
            f'<text x="24" y="{y}" class="label">{html.escape(label)}</text>'
            f'<text x="366" y="{y}" text-anchor="end" class="value">{html.escape(val)}</text>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="390" height="190" viewBox="0 0 390 190">
  <defs>
    <style>
      .title {{ font: 700 16px -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; fill: #fafafa; }}
      .label {{ font: 500 13px -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; fill: #a1a1aa; }}
      .value {{ font: 700 13px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: #fafafa; }}
    </style>
  </defs>
  <rect x="0.5" y="0.5" width="389" height="189" rx="10" fill="#0d1117" stroke="#1f2937" />
  <text x="24" y="34" class="title">{html.escape(USERNAME)}&apos;s GitHub Stats</text>
  <line x1="24" y1="46" x2="366" y2="46" stroke="#1f2937" />
  {"".join(rows_svg)}
</svg>
"""
    (ASSETS_DIR / "stats.svg").write_text(svg, encoding="utf-8")


def render_langs_svg(lang_bytes: dict):
    if not lang_bytes:
        return
    top = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:6]
    total = sum(v for _, v in top) or 1

    bar_width = 342
    x_offset = 24
    bar_rects = []
    legend = []

    for i, (lang, count) in enumerate(top):
        pct = count / total
        w = max(pct * bar_width, 2)
        color = LANG_COLORS.get(lang, "#71717a")
        bar_rects.append(
            f'<rect x="{x_offset:.1f}" y="58" width="{w:.1f}" height="10" fill="{color}" />'
        )
        x_offset += w

        col = i % 2
        row = i // 2
        lx = 24 + col * 176
        ly = 98 + row * 28
        pct_text = f"{pct * 100:.1f}%"
        legend.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="4.5" fill="{color}" />'
            f'<text x="{lx + 16}" y="{ly}" class="label">{html.escape(lang)}</text>'
            f'<text x="{lx + 162}" y="{ly}" text-anchor="end" class="pct">{pct_text}</text>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="390" height="190" viewBox="0 0 390 190">
  <defs>
    <clipPath id="barClip">
      <rect x="24" y="58" width="{bar_width}" height="10" rx="5" />
    </clipPath>
    <style>
      .title {{ font: 700 16px -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; fill: #fafafa; }}
      .label {{ font: 500 12.5px -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; fill: #fafafa; }}
      .pct {{ font: 600 12px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: #a1a1aa; }}
    </style>
  </defs>
  <rect x="0.5" y="0.5" width="389" height="189" rx="10" fill="#0d1117" stroke="#1f2937" />
  <text x="24" y="34" class="title">Most Used Languages</text>
  <rect x="24" y="58" width="{bar_width}" height="10" rx="5" fill="#1f2937" />
  <g clip-path="url(#barClip)">
    {"".join(bar_rects)}
  </g>
  {"".join(legend)}
</svg>
"""
    (ASSETS_DIR / "langs.svg").write_text(svg, encoding="utf-8")


def main():
    table, merged_prs, open_prs = build_table()

    # Fetch user stats & languages
    user = api_get(f"https://api.github.com/users/{USERNAME}")
    repos = api_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner")
    total_stars = sum(r.get("stargazers_count", 0) for r in repos if not r.get("fork"))

    lang_bytes = defaultdict(int)
    for r in repos:
        if r.get("fork"):
            continue
        lang = r.get("language")
        size = r.get("size", 0)
        if lang and size > 0:
            # Lightweight aggregation using repo size to avoid hitting 100 API calls
            lang_bytes[lang] += size

    render_stats_svg(user, total_stars, merged_prs, open_prs)
    render_langs_svg(lang_bytes)
    print("Generated assets/stats.svg and assets/langs.svg")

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
