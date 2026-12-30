#!/usr/bin/env python3
"""
prep_photo.py <source-photo.jpg>

Optional utility if you ever want to swap the GitHub avatar ASCII art for a
real portrait photo:
  1. Remove the background (rembg) so only the subject remains.
  2. CLAHE contrast boost so a flatly-lit face gets real highlights/shadows.
  3. Composite onto pure white so the background maps to "blank" with --invert.

Output: <name>-prepped.png (then run: python scripts/make_ascii_svg.py <name>-prepped.png --invert)
"""
import sys
import os
import numpy as np
import cv2
from PIL import Image


def prep(path: str) -> str:
    from rembg import remove  # imported lazily; heavy dependency

    with open(path, "rb") as f:
        input_bytes = f.read()

    result_bytes = remove(input_bytes)
    rgba = Image.open(__import__("io").BytesIO(result_bytes)).convert("RGBA")

    white_bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
    composited = Image.alpha_composite(white_bg, rgba).convert("RGB")

    gray = cv2.cvtColor(np.array(composited), cv2.COLOR_RGB2GRAY)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    boosted = clahe.apply(gray)

    out_path = os.path.splitext(path)[0] + "-prepped.png"
    Image.fromarray(boosted).save(out_path)
    print(f"wrote {out_path}")
    return out_path


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: python prep_photo.py <source-photo.jpg>")
        sys.exit(1)
    prep(sys.argv[1])
