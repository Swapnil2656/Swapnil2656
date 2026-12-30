#!/usr/bin/env python3
"""
fetch_contributions.py
Scrape the public GitHub contribution calendar for Swapnil2656.
No personal access token required — uses the same public endpoint the
profile page uses.
Output: data/contributions.json
"""

import json
import re
from datetime import datetime, date, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup

USERNAME = "Swapnil2656"
URL = f"https://github.com/users/{USERNAME}/contributions"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml",
    "X-Requested-With": "XMLHttpRequest",
}


def fetch_days() -> list[dict]:
    resp = requests.get(URL, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    # Map tooltip IDs (for="...") to tooltip text in case GitHub nests/separates them
    tips_by_for = {}
    for tip in soup.select("tool-tip[for]"):
        tips_by_for[tip["for"]] = tip.get_text(" ", strip=True)

    days = []
    for td in soup.select("td[data-date]"):
        date_str = td["data-date"]
        level = int(td.get("data-level", 0))

        count = 0
        tip_text = ""
        td_id = td.get("id")
        if td_id and td_id in tips_by_for:
            tip_text = tips_by_for[td_id]
        else:
            tip = td.find("tool-tip") or td.find_next_sibling("tool-tip")
            if tip:
                tip_text = tip.get_text(" ", strip=True)

        if tip_text:
            m = re.search(r"(\d[\d,]*)\s+contribution", tip_text)
            if m:
                count = int(m.group(1).replace(",", ""))

        days.append({"date": date_str, "level": level, "count": count})

    days.sort(key=lambda d: d["date"])
    return days


def compute_stats(days: list[dict]) -> dict:
    total = sum(d["count"] for d in days)
    active_days = sum(1 for d in days if d["count"] > 0)

    # Current streak (backwards from today; allow today to be 0 if yesterday was active)
    today = date.today().isoformat()
    past_or_today = [d for d in days if d["date"] <= today]
    streak = 0
    for idx, d in enumerate(reversed(past_or_today)):
        if d["count"] > 0:
            streak += 1
        elif idx == 0:
            continue
        else:
            break

    # Longest streak
    longest = cur = 0
    for d in days:
        if d["count"] > 0:
            cur += 1
            longest = max(longest, cur)
        else:
            cur = 0

    # Best day
    best = max(days, key=lambda d: d["count"], default={"date": "", "count": 0})

    # Monthly totals
    monthly: dict[str, int] = {}
    for d in days:
        month = d["date"][:7]
        monthly[month] = monthly.get(month, 0) + d["count"]

    return {
        "total": total,
        "active_days": active_days,
        "current_streak": streak,
        "longest_streak": longest,
        "best_day": best,
        "monthly": monthly,
    }


def main():
    print(f"Fetching contributions for {USERNAME}…")
    days = fetch_days()
    stats = compute_stats(days)

    out = {
        "username": USERNAME,
        "fetched_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "stats": stats,
        "days": days,
    }

    Path("data").mkdir(exist_ok=True)
    with open("data/contributions.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    print(f"  → {len(days)} days, {stats['total']:,} total contributions, {stats['active_days']} active days")
    print(f"  → current streak {stats['current_streak']} days, longest {stats['longest_streak']} days")
    print("  → written to data/contributions.json")


if __name__ == "__main__":
    main()
