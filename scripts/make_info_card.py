#!/usr/bin/env python3
"""
make_info_card.py
Generate a neofetch-style info-card SVG for Swapnil2656 that fades in line by line.
Height is matched to swapnil-ascii.svg (370px when displayed at 490px wide).
Output: info-card.svg
"""

import os
import html as _html


def esc(s: str) -> str:
    """Escape XML special characters for safe embedding in SVG text nodes."""
    return _html.escape(str(s), quote=False)


TITLE = "swapnil2656@github"

# Pure quick-glance developer specs (no overlap with About Me bio, hobbies,
# social badges, or Tech Stack grid!)
DATA = [
    ("Name",      "Swapnil Sen"),
    ("Role",      "Full Stack Dev · AI/ML Student"),
    ("Degree",    "B.Tech CSE (AI & ML)"),
    ("Campus",    "Parul University · Vadodara, IN"),
    ("Timezone",  "IST (UTC+05:30)"),
    ("Focus",     "Web Apps · AI/ML · DSA"),
    ("Status",    "Building Full Stack & AI Projects"),
    ("Open To",   "Open Source · Hackathons"),
    ("Goal",      "Software Development Engineer"),
    ("Motto",     "Curiosity · Purpose · No Limits"),
]

W, H = 490, 370
H_LINE = 24
PADDING_X = 24
PADDING_TOP = 38
KEY_COLOR  = "#58a6ff"
VAL_COLOR  = "#e6edf3"
TTL_COLOR  = "#39d353"
DIV_COLOR  = "#30363d"
BG_COLOR   = "#0d1117"
BORDER_COL = "#30363d"

STATIC = os.environ.get("STATIC", "0") == "1"


def row_svg(key: str, value: str, y: int, delay: float) -> str:
    kx = PADDING_X
    vx = PADDING_X + 108
    if STATIC:
        return (
            f'  <g>\n'
            f'    <text x="{kx}" y="{y}" class="key">{esc(key)}</text>\n'
            f'    <text x="{vx}" y="{y}" class="val">{esc(value)}</text>\n'
            f'  </g>\n'
        )
    smil = (
        f'<animate attributeName="opacity" from="0" to="1" '
        f'dur="0.4s" begin="{delay:.2f}s" fill="freeze"/>'
    )
    return (
        f'  <g opacity="0">\n'
        f'    {smil}\n'
        f'    <text x="{kx}" y="{y}" class="key">{esc(key)}</text>\n'
        f'    <text x="{vx}" y="{y}" class="val">{esc(value)}</text>\n'
        f'  </g>\n'
    )


def build_svg() -> str:
    css = f"""
  <style>
    .root  {{ font-family: ui-monospace,'Cascadia Code','Source Code Pro',
              Menlo,Consolas,'DejaVu Sans Mono',monospace; font-size: 12px; }}
    .title {{ font-size: 14px; font-weight: bold; fill: {TTL_COLOR}; }}
    .key   {{ fill: {KEY_COLOR}; font-weight: bold; }}
    .val   {{ fill: {VAL_COLOR}; }}
  </style>
"""
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" class="root">\n'
        f'  <rect width="100%" height="100%" fill="{BG_COLOR}" rx="8" '
        f'stroke="{BORDER_COL}" stroke-width="1"/>\n'
        f'{css}'
    ]

    # Decorative macOS-style terminal dots (subtle, matching GitHub dark)
    dots = [("#ff5f56", 24), ("#ffbd2e", 40), ("#27c93f", 56)]
    for color, cx in dots:
        lines.append(f'  <circle cx="{cx}" cy="20" r="4.5" fill="{color}" opacity="0.85"/>\n')

    # Title
    ty = PADDING_TOP + 22
    t_smil = "" if STATIC else '<animate attributeName="opacity" from="0" to="1" dur="0.4s" begin="0s" fill="freeze"/>'
    t_op = "" if STATIC else ' opacity="0"'
    lines.append(
        f'  <text x="{PADDING_X}" y="{ty}" class="title"{t_op}>{esc(TITLE)}{t_smil}</text>\n'
    )

    # Divider line spanning neatly across the card
    dy = ty + 14
    d_smil = "" if STATIC else '<animate attributeName="opacity" from="0" to="1" dur="0.4s" begin="0.1s" fill="freeze"/>'
    d_op = "" if STATIC else ' opacity="0"'
    lines.append(
        f'  <line x1="{PADDING_X}" y1="{dy}" x2="{W - PADDING_X}" y2="{dy}" '
        f'stroke="{DIV_COLOR}" stroke-width="1"{d_op}>{d_smil}</line>\n'
    )

    # Data rows
    for i, (key, value) in enumerate(DATA):
        y = dy + 28 + i * H_LINE
        delay = 0.16 + i * 0.08
        lines.append(row_svg(key, value, y, delay))

    # Color palette swatches at bottom (classic neofetch touch)
    swatches_y = H - 28
    swatches = ["#30363d", "#ff7b72", "#39d353", "#d29922", "#58a6ff", "#bc8cff", "#39c5cf", "#e6edf3"]
    for i, col in enumerate(swatches):
        sx = PADDING_X + i * 24
        lines.append(f'  <rect x="{sx}" y="{swatches_y}" width="18" height="10" rx="2" fill="{col}"/>\n')

    lines.append("</svg>\n")
    return "".join(lines)


def main():
    svg = build_svg()
    with open("info-card.svg", "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Written info-card.svg ({len(svg):,} bytes)")


if __name__ == "__main__":
    main()
