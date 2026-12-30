#!/usr/bin/env python3
"""
make_stats_card.py
Generate a self-hosted GitHub stats SVG using the GitHub REST API (no token
required for public data).
Shows Stars, Forks, Repos, Followers, and Languages + language breakdown bar
(deliberately avoids repeating the Contributions total already shown in
contrib-heatmap.svg!).
Output: stats-card.svg
"""

import math
from datetime import datetime, timezone
from pathlib import Path

import requests

USERNAME = "Swapnil2656"
API_BASE = "https://api.github.com"
HEADERS  = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "profile-stats-card/1.0",
}

W, H = 860, 162
PAD  = 24

BG     = "#0d1117"
BORDER = "#30363d"
BLUE   = "#58a6ff"
MUTED  = "#8b949e"
WHITE  = "#e6edf3"

FONT = ("ui-monospace,'Cascadia Code','Source Code Pro',"
        "Menlo,Consolas,'DejaVu Sans Mono',monospace")

LANG_COLORS = {
    "TypeScript": "#3178c6",
    "JavaScript": "#f1e05a",
    "Python": "#3572A5",
    "Java": "#b07219",
    "Swift": "#F05138",
    "Rust": "#dea584",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "C": "#555555",
    "C++": "#f34b7d",
    "Kotlin": "#A97BFF",
    "Go": "#00ADD8",
    "Shell": "#89e051",
    "Ruby": "#701516",
    "Dart": "#00B4AB",
    "Other": "#6e7681",
}


def fetch_user() -> dict:
    r = requests.get(f"{API_BASE}/users/{USERNAME}", headers=HEADERS, timeout=15)
    r.raise_for_status()
    return r.json()


def fetch_repos() -> list:
    repos, page = [], 1
    while True:
        r = requests.get(
            f"{API_BASE}/users/{USERNAME}/repos",
            headers=HEADERS,
            params={"per_page": 100, "page": page, "type": "owner"},
            timeout=15,
        )
        r.raise_for_status()
        data = r.json()
        if not data:
            break
        repos.extend(data)
        page += 1
    return repos


def lang_bar(langs: dict[str, int], bar_w: int, bar_h: int = 10) -> tuple[str, list]:
    total = sum(langs.values()) or 1
    sorted_all = sorted(langs.items(), key=lambda kv: (-kv[1], kv[0]))
    top = sorted_all[:6]
    rest_count = sum(c for _, c in sorted_all[6:])
    if rest_count > 0:
        top.append(("Other", rest_count))

    parts = [
        f'<clipPath id="bar-clip"><rect x="0" y="0" width="{bar_w}" height="{bar_h}" rx="5"/></clipPath>',
        f'<g clip-path="url(#bar-clip)">',
    ]
    legend = []
    x = 0.0
    for i, (lang, count) in enumerate(top):
        pct = count / total
        seg_w = (bar_w - x) if i == len(top) - 1 else round(pct * bar_w, 2)
        color = LANG_COLORS.get(lang, "#8b949e")
        parts.append(
            f'<rect x="{x:.2f}" y="0" width="{seg_w:.2f}" height="{bar_h}" fill="{color}"/>'
        )
        x += seg_w
        legend.append((lang, color, f"{pct * 100:.1f}%"))
    parts.append("</g>")
    return "\n    ".join(parts), legend


def make_svg(user: dict, repos: list) -> str:
    stars = sum(r.get("stargazers_count", 0) for r in repos)
    forks = sum(r.get("forks_count", 0) for r in repos)
    pub = user.get("public_repos", len(repos))
    followers = user.get("followers", 0)

    langs: dict[str, int] = {}
    for r in repos:
        lang = r.get("language")
        if lang:
            langs[lang] = langs.get(lang, 0) + 1

    bar_w = W - 2 * PAD
    bar_svg, legend = lang_bar(langs, bar_w=bar_w)

    # Zero overlap with contrib-heatmap.svg (which shows Total, Streaks, Best Day)
    metrics = [
        (f"{stars:,}", "Stars"),
        (f"{forks:,}", "Forks"),
        (f"{pub:,}", "Public Repos"),
        (f"{followers:,}", "Followers"),
        (f"{len(langs)}", "Languages"),
    ]
    col_w = bar_w / len(metrics)
    metric_rows = []
    for i, (val, lbl) in enumerate(metrics):
        cx = PAD + (i + 0.5) * col_w
        metric_rows.append(
            f'<g>'
            f'<text x="{cx:.0f}" y="58" text-anchor="middle" '
            f'font-size="20" font-weight="bold" fill="{WHITE}">{val}</text>'
            f'<text x="{cx:.0f}" y="75" text-anchor="middle" '
            f'font-size="10" fill="{MUTED}">{lbl}</text>'
            f'</g>'
        )

    # Evenly spaced legend row across bar_w
    leg_parts = []
    if legend:
        leg_step = bar_w / len(legend)
        for i, (lang, color, pct) in enumerate(legend):
            lx = PAD + i * leg_step
            leg_parts.append(
                f'<rect x="{lx:.0f}" y="118" width="9" height="9" rx="2" fill="{color}"/>'
                f'<text x="{lx + 14:.0f}" y="126" font-size="10" fill="{MUTED}">'
                f'{lang} <tspan fill="{WHITE}">{pct}</tspan></text>'
            )

    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    return f"""<svg xmlns="http://www.w3.org/2000/svg"
     width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <rect width="100%" height="100%" fill="{BG}" rx="8"
        stroke="{BORDER}" stroke-width="1"/>
  <style>
    text {{ font-family: {FONT}; }}
  </style>

  <!-- title -->
  <text x="{PAD}" y="26" font-size="11" fill="{BLUE}" letter-spacing="0.6">
    swapnil@github ~ $ git stats --overview</text>

  <!-- metrics -->
  {"".join(metric_rows)}

  <!-- language bar -->
  <g transform="translate({PAD}, 92)">
    {bar_svg}
  </g>

  <!-- legend -->
  {"".join(leg_parts)}

  <!-- updated stamp -->
  <text x="{W - PAD}" y="{H - 10}" text-anchor="end"
        font-size="9" fill="#484f58">updated {updated}</text>
</svg>
"""


def main():
    print(f"Fetching GitHub stats for {USERNAME}…")
    user = fetch_user()
    repos = fetch_repos()

    print(
        f"  → {user.get('public_repos')} repos, "
        f"{sum(r.get('stargazers_count', 0) for r in repos)} stars, "
        f"{user.get('followers')} followers"
    )

    svg = make_svg(user, repos)
    Path("stats-card.svg").write_text(svg, encoding="utf-8")
    print(f"  → written stats-card.svg ({len(svg):,} bytes)")


if __name__ == "__main__":
    main()
