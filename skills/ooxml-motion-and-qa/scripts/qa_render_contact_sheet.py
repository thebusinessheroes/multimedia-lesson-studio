#!/usr/bin/env python3
"""
Tier 2 Visual QA Renderer & 4-Column Contact Sheet Assembler.

Pipeline:
  1. Convert .pptx -> .pdf via headless LibreOffice (soffice --headless --convert-to pdf)
  2. Rasterize PDF slides to 150 DPI JPEGs via Poppler (pdftoppm -jpeg -r 150)
     Supports selective re-rendering (--first N --last M) during fix loops.
  3. Assemble labeled 4-column contact sheets (contact_sheet_1.jpg, ...) so an
     agent can inspect the entire deck efficiently with read_file / view_image.

Usage:
  python3 qa_render_contact_sheet.py deck.pptx --out-dir ./qa_frames
  python3 qa_render_contact_sheet.py deck.pptx --out-dir ./qa_frames --first 3 --last 4
"""

from __future__ import annotations

import argparse
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Optional


def find_soffice() -> Optional[str]:
    found = shutil.which("soffice") or shutil.which("libreoffice")
    if found:
        return found
    mac_path = Path("/Applications/LibreOffice.app/Contents/MacOS/soffice")
    if mac_path.is_file():
        return str(mac_path)
    return None


def find_pdftoppm() -> Optional[str]:
    return shutil.which("pdftoppm")


def run_cmd(cmd: List[str]) -> None:
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"Command failed ({proc.returncode}): {' '.join(cmd)}\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )


def natural_slide_key(p: Path) -> int:
    m = re.search(r"(\d+)\.jpg$", p.name)
    return int(m.group(1)) if m else 0


def build_contact_sheets(slide_imgs: List[Path], out_dir: Path, cols: int = 4, rows_per_sheet: int = 3) -> List[Path]:
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print(
            "NOTE: Pillow (PIL) is not installed; skipping contact-sheet stitching. "
            "Inspect individual slide JPEGs directly or install Pillow (`pip install pillow`).",
            file=sys.stderr,
        )
        return []

    if not slide_imgs:
        return []

    per_sheet = cols * rows_per_sheet
    thumb_w = 480
    pad = 16
    label_h = 28

    with Image.open(slide_imgs[0]) as sample:
        aspect = sample.height / max(sample.width, 1)
    thumb_h = int(round(thumb_w * aspect))

    sheets: List[Path] = []
    num_sheets = math.ceil(len(slide_imgs) / per_sheet)

    for s_idx in range(num_sheets):
        chunk = slide_imgs[s_idx * per_sheet : (s_idx + 1) * per_sheet]
        n_rows = math.ceil(len(chunk) / cols)
        sheet_w = cols * thumb_w + (cols + 1) * pad
        sheet_h = n_rows * (thumb_h + label_h) + (n_rows + 1) * pad

        canvas = Image.new("RGB", (sheet_w, sheet_h), (241, 245, 249))
        draw = ImageDraw.Draw(canvas)

        for i, img_path in enumerate(chunk):
            r = i // cols
            c = i % cols
            x = pad + c * (thumb_w + pad)
            y = pad + r * (thumb_h + label_h + pad)

            with Image.open(img_path) as im:
                im_resized = im.convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
                canvas.paste(im_resized, (x, y + label_h))

            # Subtle border & slide number label
            draw.rectangle([x - 1, y + label_h - 1, x + thumb_w, y + label_h + thumb_h], outline=(148, 163, 184), width=1)
            slide_num = natural_slide_key(img_path)
            draw.text((x + 4, y + 6), f"Slide {slide_num} ({img_path.name})", fill=(15, 23, 42))

        out_path = out_dir / f"contact_sheet_{s_idx + 1}.jpg"
        canvas.save(out_path, "JPEG", quality=90)
        sheets.append(out_path)

    return sheets


def main() -> int:
    parser = argparse.ArgumentParser(description="Tier 2 headless LibreOffice + Poppler visual QA renderer.")
    parser.add_argument("pptx", type=Path, help="Path to .pptx file")
    parser.add_argument("--out-dir", type=Path, default=Path("./qa_frames"), help="Output directory for PDF, JPEGs, and contact sheets")
    parser.add_argument("--dpi", type=int, default=150, help="Rasterization DPI (default: 150)")
    parser.add_argument("--first", type=int, default=None, help="First slide number to rasterize (selective re-render)")
    parser.add_argument("--last", type=int, default=None, help="Last slide number to rasterize (selective re-render)")
    parser.add_argument("--cols", type=int, default=4, help="Columns per contact sheet (default: 4)")
    args = parser.parse_args()

    if not args.pptx.is_file():
        print(f"Error: file not found: {args.pptx}", file=sys.stderr)
        return 2

    soffice = find_soffice()
    pdftoppm = find_pdftoppm()
    if not soffice:
        print(
            "Error: LibreOffice (`soffice`) not found on PATH or in /Applications/LibreOffice.app.\n"
            "Install via Homebrew (`brew install --cask libreoffice`) or apt (`sudo apt install libreoffice`).",
            file=sys.stderr,
        )
        return 3
    if not pdftoppm:
        print(
            "Error: Poppler (`pdftoppm`) not found on PATH.\n"
            "Install via Homebrew (`brew install poppler`) or apt (`sudo apt install poppler-utils`).",
            file=sys.stderr,
        )
        return 3

    args.out_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: PPTX -> PDF via headless LibreOffice
    run_cmd([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(args.out_dir), str(args.pptx)])
    pdf_path = args.out_dir / f"{args.pptx.stem}.pdf"
    if not pdf_path.is_file():
        print(f"Error: expected PDF output not found at {pdf_path}", file=sys.stderr)
        return 4

    # Step 2: PDF -> 150 DPI JPEG frames via pdftoppm
    ppm_cmd = [pdftoppm, "-jpeg", "-r", str(args.dpi)]
    if args.first is not None:
        ppm_cmd += ["-f", str(args.first)]
    if args.last is not None:
        ppm_cmd += ["-l", str(args.last)]
    prefix = args.out_dir / "slide"
    ppm_cmd += [str(pdf_path), str(prefix)]
    run_cmd(ppm_cmd)

    slide_imgs = sorted(args.out_dir.glob("slide-*.jpg"), key=natural_slide_key)
    sheets = build_contact_sheets(slide_imgs, args.out_dir, cols=args.cols)

    print(f"Rendered {len(slide_imgs)} slide JPEGs at {args.dpi} DPI in {args.out_dir}")
    for s in sheets:
        print(f"  Contact sheet: {s}")
    print("Reminder: LibreOffice renders static frames & may substitute fonts — verify Morph/timing/media in desktop PowerPoint.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
