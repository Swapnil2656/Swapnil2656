#!/usr/bin/env python3
"""
make_ascii_svg.py <image-path> [--invert]

Downsamples an avatar or prepped photo to a character grid, maps brightness
to an ASCII density ramp, and writes a monochrome SVG where each row wipes in
left-to-right like a terminal typing animation, then freezes.

Use default mode for dark-background images (like Swapnil's astronaut bear avatar:
dark pixels -> blank space, bright pixels -> dense characters).
Use --invert for white-background prepped portraits from prep_photo.py.

Output: swapnil-ascii.svg
"""
import sys
import numpy as np
from PIL import Image

RAMP = " .`:-=+*cs#%@"   # sparse -> dense
COLS = 80
ROWS = 45
CHAR_W = 6.0
CHAR_H = 10.6
FONT_SIZE = 10
FILL = "#8fd3ff"
BG = "#0d1117"
BORDER = "#30363d"
ROW_DURATION = 0.50
ROW_STAGGER = 0.04


def image_to_rows(path: str, invert: bool = False) -> list[str]:
    img = Image.open(path).convert("L")
    # Gently zoom square avatars with lots of empty top/bottom margin
    w, h = img.size
    if not invert and w == h:
        margin_x, margin_y = int(w * 0.08), int(h * 0.14)
        img = img.crop((margin_x, margin_y, w - margin_x, h - int(h * 0.06)))
    img = img.resize((COLS, ROWS), Image.Resampling.LANCZOS)
    arr = np.array(img, dtype=np.float32) / 255.0

    # Gentle contrast stretch so subtle midtones read sharply in ASCII
    lo, hi = np.percentile(arr, [2, 98])
    if hi - lo > 0.05:
        arr = np.clip((arr - lo) / (hi - lo), 0.0, 1.0)

    if invert:
        arr = 1.0 - arr

    # Suppress tiny background noise speckles (e.g. faint space compression)
    arr = np.where(arr < 0.06, 0.0, arr)

    rows = []
    for r in range(ROWS):
        line = []
        for c in range(COLS):
            idx = int(arr[r, c] * (len(RAMP) - 1))
            line.append(RAMP[idx])
        rows.append("".join(line))
    return rows


def escape(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def build_svg(rows: list[str]) -> str:
    pad_x = 18
    pad_y = 20
    width = COLS * CHAR_W + pad_x * 2
    height = ROWS * CHAR_H + pad_y * 2

    parts = [
        f'<svg viewBox="0 0 {width:.0f} {height:.0f}" '
        f'width="{width:.0f}" height="{height:.0f}" '
        f'xmlns="http://www.w3.org/2000/svg" '
        f'font-family="ui-monospace, Menlo, Consolas, monospace" font-size="{FONT_SIZE}">',
        f'<rect width="100%" height="100%" fill="{BG}" rx="10" stroke="{BORDER}" stroke-width="1.4"/>',
        "<style>",
        f"text {{ fill: {FILL}; white-space: pre; }}",
        "</style>",
    ]

    for r, text in enumerate(rows):
        y = pad_y + (r + 1) * CHAR_H - 2
        row_width = len(text) * CHAR_W
        start = ROW_STAGGER * r
        clip_id = f"clip{r}"
        parts.append(
            f'<clipPath id="{clip_id}">'
            f'<rect x="{pad_x}" y="{y - FONT_SIZE:.1f}" width="0" height="{CHAR_H:.1f}">'
            f'<animate attributeName="width" from="0" to="{row_width:.1f}" '
            f'begin="{start:.3f}s" dur="{ROW_DURATION}s" fill="freeze" '
            f'calcMode="spline" keySplines="0.25 0.1 0.25 1"/>'
            f"</rect>"
            f"</clipPath>"
        )
        parts.append(
            f'<text x="{pad_x}" y="{y:.1f}" clip-path="url(#{clip_id})">{escape(text)}</text>'
        )
        # Cursor wipe edge only for rows containing visible characters
        if text.strip():
            parts.append(
                f'<rect x="{pad_x}" y="{y - FONT_SIZE:.1f}" width="5" height="{CHAR_H:.1f}" fill="{FILL}" opacity="0.85">'
                f'<animate attributeName="x" from="{pad_x}" to="{pad_x + row_width:.1f}" '
                f'begin="{start:.3f}s" dur="{ROW_DURATION}s" fill="freeze" '
                f'calcMode="spline" keySplines="0.25 0.1 0.25 1"/>'
                f'<animate attributeName="opacity" from="0.85" to="0" '
                f'begin="{start + ROW_DURATION:.3f}s" dur="0.15s" fill="freeze"/>'
                f"</rect>"
            )

    parts.append("</svg>\n")
    return "\n".join(parts)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--invert"]
    invert = "--invert" in sys.argv[1:]
    src = args[0] if args else "avatar.png"
    rows = image_to_rows(src, invert=invert)
    svg = build_svg(rows)
    with open("swapnil-ascii.svg", "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Written swapnil-ascii.svg ({len(svg):,} bytes)")
