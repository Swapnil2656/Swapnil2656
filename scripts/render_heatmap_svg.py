#!/usr/bin/env python3
"""
render_heatmap_svg.py
Read data/contributions.json and write contrib-heatmap.svg.
The SVG is a 53-week × 7-day Sunday-first contribution calendar with:
 - GitHub-green colour ramp
 - Diagonal SMIL reveal animation (works in <img>-embedded SVGs on GitHub)
 - Stats footer (total / current streak / longest streak / best day)
 - Properly aligned Less → More legend
"""

import json
from datetime import datetime, timedelta
from pathlib import Path

DATA_FILE = "data/contributions.json"
OUT_FILE  = "contrib-heatmap.svg"

PALETTE = [
    "#161b22",  # 0 – none
    "#0e4429",  # 1
    "#006d32",  # 2
    "#26a641",  # 3
    "#39d353",  # 4
    "#69f0a0",  # 5 – max
]

BOX  = 12
GAP  = 3
COLS = 53
ROWS = 7

LABEL_LEFT = 36
LABEL_TOP  = 50
PAD_RIGHT  = 29   # 36 + 53*15 + 29 = 860px (matches stats-card.svg & whoami row)

TOTAL_W = LABEL_LEFT + COLS * (BOX + GAP) + PAD_RIGHT
TOTAL_H = LABEL_TOP + ROWS * (BOX + GAP) + 70

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
# Sunday-first row indices (matches GitHub contribution graph)
DAY_LABELS = {1: "Mon", 3: "Wed", 5: "Fri"}


def level_from_count(count: int, max_count: int) -> int:
    if count == 0:
        return 0
    if max_count == 0:
        return 1
    ratio = count / max_count
    if ratio < 0.15:
        return 1
    if ratio < 0.35:
        return 2
    if ratio < 0.60:
        return 3
    if ratio < 0.80:
        return 4
    return 5


def build_grid(days: list[dict]) -> list[list[dict | None]]:
    """Build a [col][row] Sunday-first grid of day dicts (None = padding)."""
    if not days:
        return []

    first = datetime.fromisoformat(days[0]["date"]).date()
    # Python weekday(): Mon=0 .. Sun=6 -> Sunday-first offset: Sun=0, Mon=1, ..., Sat=6
    sun_offset = (first.weekday() + 1) % 7
    start = first - timedelta(days=sun_offset)

    day_map = {d["date"]: d for d in days}
    grid: list[list[dict | None]] = []
    col: list[dict | None] = []

    cursor = start
    while len(grid) < COLS:
        col.append(day_map.get(cursor.isoformat(), None))
        if len(col) == ROWS:
            grid.append(col)
            col = []
        cursor += timedelta(days=1)

    return grid


def month_labels(grid: list[list[dict | None]]) -> list[tuple[int, str]]:
    """Return (col_index, month_name) for each month transition without colliding."""
    labels = []
    prev_month = None
    last_ci = -3
    for ci, col in enumerate(grid):
        for cell in col:
            if cell:
                ym = cell["date"][:7]
                if ym != prev_month:
                    prev_month = ym
                    if ci - last_ci >= 2:
                        m_name = MONTHS[int(cell["date"][5:7]) - 1]
                        labels.append((ci, m_name))
                        last_ci = ci
                break
    return labels


def make_svg(data: dict) -> str:
    days = data["days"]
    stats = data["stats"]

    max_count = max((d["count"] for d in days), default=1)
    grid = build_grid(days)

    max_diag = (COLS - 1) + (ROWS - 1)
    anim_dur = 1.6
    anim_delay_per_diag = anim_dur / max_diag

    parts: list[str] = []

    css = """
    <style>
      .hm-root { font-family: ui-monospace,'Cascadia Code','Source Code Pro',
                  Menlo,Consolas,'DejaVu Sans Mono',monospace; }
      .label      { font-size: 9px;  fill: #8b949e; }
      .stat-val   { font-size: 14px; fill: #e6edf3; font-weight: bold; }
      .stat-lbl   { font-size: 9px;  fill: #8b949e; }
      .title      { font-size: 11px; fill: #58a6ff; letter-spacing: 0.6px; }
      .legend-lbl { font-size: 9px;  fill: #8b949e; }
    </style>
"""
    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{TOTAL_W}" height="{TOTAL_H}" '
        f'viewBox="0 0 {TOTAL_W} {TOTAL_H}" class="hm-root">\n'
        f'  <rect width="100%" height="100%" fill="#0d1117" rx="8" '
        f'stroke="#30363d" stroke-width="1"/>\n'
        f'{css}'
    )

    parts.append(
        f'  <text x="{LABEL_LEFT}" y="22" class="title">'
        f'swapnil@github ~ $ ./contributions.sh</text>\n'
    )

    # Month labels
    for ci, mname in month_labels(grid):
        x = LABEL_LEFT + ci * (BOX + GAP)
        parts.append(f'  <text x="{x}" y="{LABEL_TOP - 8}" class="label">{mname}</text>\n')

    # Day labels
    for row_i, lbl in DAY_LABELS.items():
        y = LABEL_TOP + row_i * (BOX + GAP) + BOX - 2
        parts.append(f'  <text x="10" y="{y}" class="label">{lbl}</text>\n')

    # Grid cells
    for ci, col in enumerate(grid):
        for ri, cell in enumerate(col):
            x = LABEL_LEFT + ci * (BOX + GAP)
            y = LABEL_TOP + ri * (BOX + GAP)
            if cell is None:
                continue

            cnt = cell["count"]
            lv = cell.get("level")
            if lv is None:
                lv = level_from_count(cnt, max_count)
            color = PALETTE[min(max(lv, 0), 5)]
            tip = f'{cnt} contribution{"s" if cnt != 1 else ""} on {cell["date"]}'

            delay = round((ci + ri) * anim_delay_per_diag, 3)
            smil = (
                f'<animate attributeName="opacity" from="0" to="1" '
                f'dur="0.28s" begin="{delay}s" fill="freeze"/>'
            )
            parts.append(
                f'  <rect x="{x}" y="{y}" rx="2" ry="2" '
                f'width="{BOX}" height="{BOX}" fill="{color}" opacity="0">'
                f'<title>{tip}</title>{smil}</rect>\n'
            )

    # Legend (properly right-aligned "Less" label)
    legend_y = LABEL_TOP + ROWS * (BOX + GAP) + 8
    grid_right = LABEL_LEFT + COLS * (BOX + GAP) - GAP
    legend_w = len(PALETTE) * (BOX + GAP) - GAP
    legend_x0 = grid_right - legend_w - 34

    parts.append(
        f'  <text x="{legend_x0 - 6}" y="{legend_y + BOX - 2}" '
        f'text-anchor="end" class="legend-lbl">Less</text>\n'
    )
    for i, col in enumerate(PALETTE):
        lx = legend_x0 + i * (BOX + GAP)
        parts.append(
            f'  <rect x="{lx}" y="{legend_y}" rx="2" ry="2" '
            f'width="{BOX}" height="{BOX}" fill="{col}"/>\n'
        )
    parts.append(
        f'  <text x="{legend_x0 + legend_w + 6}" y="{legend_y + BOX - 2}" '
        f'class="legend-lbl">More</text>\n'
    )

    # Stats footer
    best_date = stats["best_day"]["date"]
    best_cnt = stats["best_day"]["count"]
    best_lbl = f'best day ({best_date})' if best_date else "best day"

    footer_y = legend_y + BOX + 24
    stat_items = [
        (f'{stats["total"]:,}', "contributions"),
        (f'{stats["current_streak"]}d', "current streak"),
        (f'{stats["longest_streak"]}d', "longest streak"),
        (f'{best_cnt}', best_lbl),
    ]
    col_w = TOTAL_W / len(stat_items)
    for i, (val, lbl) in enumerate(stat_items):
        cx = (i + 0.5) * col_w
        parts.append(
            f'  <text x="{cx:.0f}" y="{footer_y}" '
            f'text-anchor="middle" class="stat-val">{val}</text>\n'
        )
        parts.append(
            f'  <text x="{cx:.0f}" y="{footer_y + 14}" '
            f'text-anchor="middle" class="stat-lbl">{lbl}</text>\n'
        )

    parts.append("</svg>\n")
    return "".join(parts)


def main():
    with open(DATA_FILE, encoding="utf-8") as f:
        data = json.load(f)

    svg = make_svg(data)
    Path(OUT_FILE).write_text(svg, encoding="utf-8")
    print(f"Written {OUT_FILE} ({len(svg):,} bytes)")


if __name__ == "__main__":
    main()
