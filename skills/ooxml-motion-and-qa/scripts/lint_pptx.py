#!/usr/bin/env python3
"""
Tier 1 Static Geometry, Style, Contrast & Pedagogical Linter for .pptx Decks.

Inspects compiled PowerPoint (.pptx) packages directly from OOXML (stdlib only)
to catch off-canvas clipping, tight margins, >15% shape overlaps, unsafe fonts,
low WCAG contrast, AI-slide giveaways (title accent bars, repetitive layouts,
vague topic headlines, bullet walls), !! Morph container mismatches, missing
speaker notes, and videos without explicit poster frames.

Usage:
  python3 lint_pptx.py deck.pptx
  python3 lint_pptx.py deck.pptx --format json
  python3 lint_pptx.py deck.pptx --strict
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

EMU_PER_INCH = 914400.0

NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "mc": "http://schemas.openxmlformats.org/markup-compatibility/2006",
    "p14": "http://schemas.microsoft.com/office/powerpoint/2010/main",
    "p159": "http://schemas.microsoft.com/office/powerpoint/2015/09/main",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
}

SAFE_FONTS = {
    "aptos", "aptos display", "aptos mono", "calibri", "calibri light",
    "arial", "arial narrow", "consolas", "courier new", "segoe ui",
    "helvetica", "helvetica neue", "menlo", "georgia", "cambria",
    "verdana", "tahoma", "trebuchet ms", "times new roman",
}


@dataclass
class Issue:
    slide: int
    severity: str  # "ERROR" | "WARN"
    rule: str
    message: str
    shape: Optional[str] = None


@dataclass
class Box:
    name: str
    spid: str
    tag: str  # "p:sp", "p:pic", "p:grpSp", "p:graphicFrame"
    x: float
    y: float
    w: float
    h: float
    text: str
    is_placeholder: bool
    fill_rgb: Optional[Tuple[int, int, int]]
    font_sizes_pt: List[float]
    font_names: List[str]
    text_rgbs: List[Tuple[int, int, int]]
    bullet_count: int
    is_video: bool
    has_poster_blip: bool


def hex_to_rgb(hex_str: str) -> Optional[Tuple[int, int, int]]:
    s = hex_str.strip().lstrip("#")
    if len(s) != 6:
        return None
    try:
        return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
    except ValueError:
        return None


def rel_luminance(rgb: Tuple[int, int, int]) -> float:
    def ch(v: int) -> float:
        c = v / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast_ratio(c1: Tuple[int, int, int], c2: Tuple[int, int, int]) -> float:
    l1 = rel_luminance(c1)
    l2 = rel_luminance(c2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def parse_srgb(elem: Optional[ET.Element]) -> Optional[Tuple[int, int, int]]:
    if elem is None:
        return None
    srgb = elem.find(".//a:srgbClr", NS)
    if srgb is not None and "val" in srgb.attrib:
        return hex_to_rgb(srgb.attrib["val"])
    return None


def get_slide_order(zf: zipfile.ZipFile) -> Tuple[List[str], float, float]:
    pres_xml = ET.fromstring(zf.read("ppt/presentation.xml"))
    rels_xml = ET.fromstring(zf.read("ppt/_rels/presentation.xml.rels"))
    rid_to_target: Dict[str, str] = {}
    for rel in rels_xml.findall("rel:Relationship", NS):
        rid_to_target[rel.attrib["Id"]] = rel.attrib["Target"]

    sld_sz = pres_xml.find("p:sldSz", NS)
    if sld_sz is not None:
        w_in = int(sld_sz.attrib.get("cx", int(13.333 * EMU_PER_INCH))) / EMU_PER_INCH
        h_in = int(sld_sz.attrib.get("cy", int(7.5 * EMU_PER_INCH))) / EMU_PER_INCH
    else:
        w_in, h_in = 13.333, 7.5

    slide_paths: List[str] = []
    sld_id_lst = pres_xml.find("p:sldIdLst", NS)
    if sld_id_lst is not None:
        for sld_id in sld_id_lst.findall("p:sldId", NS):
            rid = sld_id.attrib.get(f"{{{NS['r']}}}id")
            if rid and rid in rid_to_target:
                target = rid_to_target[rid].lstrip("/")
                if not target.startswith("ppt/"):
                    target = f"ppt/{target}"
                slide_paths.append(target)

    if not slide_paths:
        slide_paths = sorted(
            [n for n in zf.namelist() if re.match(r"^ppt/slides/slide\d+\.xml$", n)],
            key=lambda p: int(re.search(r"slide(\d+)\.xml$", p).group(1)),
        )
    return slide_paths, w_in, h_in


def extract_slide_bg(root: ET.Element) -> Tuple[int, int, int]:
    bg = root.find("p:cSld/p:bg", NS)
    rgb = parse_srgb(bg)
    return rgb if rgb is not None else (255, 255, 255)


def has_morph_transition(root: ET.Element) -> bool:
    return root.find(".//p159:morph", NS) is not None


def extract_shapes(root: ET.Element) -> List[Box]:
    sp_tree = root.find("p:cSld/p:spTree", NS)
    if sp_tree is None:
        return []
    boxes: List[Box] = []
    tag_map = {
        f"{{{NS['p']}}}sp": "p:sp",
        f"{{{NS['p']}}}pic": "p:pic",
        f"{{{NS['p']}}}grpSp": "p:grpSp",
        f"{{{NS['p']}}}graphicFrame": "p:graphicFrame",
    }

    for child in sp_tree:
        short_tag = tag_map.get(child.tag)
        if not short_tag:
            continue

        c_nv_pr = child.find(".//p:cNvPr", NS)
        name = c_nv_pr.attrib.get("name", "") if c_nv_pr is not None else ""
        spid = c_nv_pr.attrib.get("id", "") if c_nv_pr is not None else ""
        is_placeholder = child.find(".//p:ph", NS) is not None

        xfrm = child.find("p:spPr/a:xfrm", NS)
        if xfrm is None:
            xfrm = child.find("p:grpSpPr/a:xfrm", NS)
        if xfrm is None:
            xfrm = child.find("p:xfrm", NS)
        if xfrm is None:
            continue

        off = xfrm.find("a:off", NS)
        ext = xfrm.find("a:ext", NS)
        if off is None or ext is None:
            continue
        x = int(off.attrib.get("x", 0)) / EMU_PER_INCH
        y = int(off.attrib.get("y", 0)) / EMU_PER_INCH
        w = int(ext.attrib.get("cx", 0)) / EMU_PER_INCH
        h = int(ext.attrib.get("cy", 0)) / EMU_PER_INCH

        fill_rgb = None
        solid_fill = child.find("p:spPr/a:solidFill", NS)
        if solid_fill is not None:
            fill_rgb = parse_srgb(solid_fill)

        texts: List[str] = []
        font_sizes: List[float] = []
        font_names: List[str] = []
        text_rgbs: List[Tuple[int, int, int]] = []
        bullet_count = 0

        for para in child.findall(".//a:p", NS):
            p_pr = para.find("a:pPr", NS)
            p_text = "".join(t.text or "" for t in para.findall(".//a:t", NS)).strip()
            if p_text:
                texts.append(p_text)
                if p_pr is not None and (
                    p_pr.find("a:buChar", NS) is not None
                    or p_pr.find("a:buAutoNum", NS) is not None
                ):
                    bullet_count += 1
                elif p_text.startswith(("- ", "• ", "* ")):
                    bullet_count += 1

            for r_pr in para.findall(".//a:rPr", NS):
                if "sz" in r_pr.attrib:
                    font_sizes.append(int(r_pr.attrib["sz"]) / 100.0)
                latin = r_pr.find("a:latin", NS)
                if latin is not None and "typeface" in latin.attrib:
                    font_names.append(latin.attrib["typeface"])
                r_rgb = parse_srgb(r_pr.find("a:solidFill", NS))
                if r_rgb is not None:
                    text_rgbs.append(r_rgb)

        is_video = (
            child.find(".//a:videoFile", NS) is not None
            or child.find(".//p14:media", NS) is not None
        )
        blip = child.find(".//a:blip", NS)
        has_poster_blip = bool(
            blip is not None and f"{{{NS['r']}}}embed" in blip.attrib
        )

        boxes.append(
            Box(
                name=name,
                spid=spid,
                tag=short_tag,
                x=x,
                y=y,
                w=w,
                h=h,
                text="\n".join(texts),
                is_placeholder=is_placeholder,
                fill_rgb=fill_rgb,
                font_sizes_pt=font_sizes,
                font_names=font_names,
                text_rgbs=text_rgbs,
                bullet_count=bullet_count,
                is_video=is_video,
                has_poster_blip=has_poster_blip,
            )
        )
    return boxes


def check_slide_notes(zf: zipfile.ZipFile, slide_path: str) -> str:
    slide_name = Path(slide_path).name
    rels_path = f"ppt/slides/_rels/{slide_name}.rels"
    if rels_path not in zf.namelist():
        return ""
    rels_xml = ET.fromstring(zf.read(rels_path))
    for rel in rels_xml.findall("rel:Relationship", NS):
        if rel.attrib.get("Type", "").endswith("/notesSlide"):
            target = rel.attrib["Target"]
            notes_path = str((Path("ppt/slides") / target).as_posix())
            # Normalize ../notesSlides/notesSlideN.xml
            parts: List[str] = []
            for part in notes_path.split("/"):
                if part == "..":
                    if parts:
                        parts.pop()
                elif part and part != ".":
                    parts.append(part)
            norm = "/".join(parts)
            if norm in zf.namelist():
                n_root = ET.fromstring(zf.read(norm))
                # Exclude slide number placeholder text where possible
                all_t = [t.text.strip() for t in n_root.findall(".//a:t", NS) if t.text and t.text.strip()]
                # Filter out standalone trailing slide number
                filtered = [t for t in all_t if not re.fullmatch(r"\d+", t)]
                return " ".join(filtered).strip()
    return ""


def is_full_bg(b: Box, canvas_w: float, canvas_h: float) -> bool:
    return b.w >= canvas_w * 0.92 and b.h >= canvas_h * 0.92


def overlap_fraction(a: Box, b: Box) -> float:
    ix1 = max(a.x, b.x)
    iy1 = max(a.y, b.y)
    ix2 = min(a.x + a.w, b.x + b.w)
    iy2 = min(a.y + a.h, b.y + b.h)
    if ix2 <= ix1 or iy2 <= iy1:
        return 0.0
    inter = (ix2 - ix1) * (iy2 - iy1)
    area_a = a.w * a.h
    area_b = b.w * b.h
    min_area = min(area_a, area_b)
    if min_area <= 1e-6:
        return 0.0
    return inter / min_area


def contains(outer: Box, inner: Box, tol: float = 0.05) -> bool:
    return (
        outer.x - tol <= inner.x
        and outer.y - tol <= inner.y
        and outer.x + outer.w + tol >= inner.x + inner.w
        and outer.y + outer.h + tol >= inner.y + inner.h
    )


def layout_signature(boxes: List[Box], canvas_w: float, canvas_h: float) -> Tuple[Tuple[int, int, int, int], ...]:
    sig = []
    for b in boxes:
        if is_full_bg(b, canvas_w, canvas_h):
            continue
        sig.append((
            round((b.x / canvas_w) * 10),
            round((b.y / canvas_h) * 10),
            round((b.w / canvas_w) * 10),
            round((b.h / canvas_h) * 10),
        ))
    return tuple(sorted(sig))


def lint_deck(pptx_path: Path) -> Tuple[Dict, List[Issue]]:
    issues: List[Issue] = []
    with zipfile.ZipFile(pptx_path, "r") as zf:
        slide_paths, canvas_w, canvas_h = get_slide_order(zf)
        scale = canvas_w / 13.333  # ~0.75 for PptxGenJS 10" canvas, 1.0 for python-pptx 13.333"
        min_margin = round(0.45 * scale, 3)  # ~0.5" target with tiny tolerance
        min_body_pt = round(14.0 * scale, 1)
        min_title_pt = round(28.0 * scale, 1)

        prev_morph_map: Dict[str, str] = {}
        prev_sig: Optional[Tuple] = None
        morph_pairs_found = 0

        for idx, spath in enumerate(slide_paths, start=1):
            root = ET.fromstring(zf.read(spath))
            bg_rgb = extract_slide_bg(root)
            boxes = extract_shapes(root)
            has_morph = has_morph_transition(root)

            # 1. Canvas bounds & margins
            content_boxes: List[Box] = []
            top_text_boxes: List[Box] = []
            total_bullets = 0
            total_body_words = 0
            cur_morph_map: Dict[str, str] = {}

            for b in boxes:
                if b.name.startswith("!!"):
                    cur_morph_map[b.name] = b.tag

                if is_full_bg(b, canvas_w, canvas_h):
                    continue
                content_boxes.append(b)

                # Off-canvas clipping (ERROR)
                if b.x < -0.02 or b.y < -0.02 or (b.x + b.w) > canvas_w + 0.02 or (b.y + b.h) > canvas_h + 0.02:
                    issues.append(Issue(
                        slide=idx, severity="ERROR", rule="off-canvas-clip",
                        shape=b.name or b.spid,
                        message=f"Shape extends outside {canvas_w:.2f}\"x{canvas_h:.2f}\" canvas "
                                f"(x={b.x:.2f}, y={b.y:.2f}, right={b.x+b.w:.2f}, bottom={b.y+b.h:.2f})."
                    ))
                # Tight outer margins (WARN for decorative/cameo, ERROR for text shapes)
                elif b.text and (
                    b.x < min_margin - 0.1
                    or (canvas_w - (b.x + b.w)) < min_margin - 0.1
                    or b.y < min_margin * 0.6
                    or (canvas_h - (b.y + b.h)) < min_margin * 0.6
                ):
                    issues.append(Issue(
                        slide=idx, severity="WARN", rule="margin-tight",
                        shape=b.name or b.spid,
                        message=f"Text shape breaches safe outer margin (~{min_margin:.2f}\" on this canvas): "
                                f"x={b.x:.2f}, y={b.y:.2f}, right={b.x+b.w:.2f}, bottom={b.y+b.h:.2f}."
                    ))

                # Decorative accent bar beneath title (AI giveaway)
                if (
                    not b.text
                    and b.tag == "p:sp"
                    and b.h <= 0.08 * scale
                    and b.w >= 1.5 * scale
                    and 0.8 * scale <= b.y <= 2.2 * scale
                ):
                    issues.append(Issue(
                        slide=idx, severity="WARN", rule="ai-giveaway-accent-line",
                        shape=b.name or b.spid,
                        message="Detected thin horizontal accent bar beneath title (classic AI-slide giveaway; remove for CTML Coherence)."
                    ))

                # Fonts & Typography
                for fname in set(b.font_names):
                    if fname.startswith("+"):  # theme font (+mj-lt / +mn-lt)
                        continue
                    if fname.lower() not in SAFE_FONTS:
                        issues.append(Issue(
                            slide=idx, severity="WARN", rule="unsafe-font",
                            shape=b.name or b.spid,
                            message=f"Font '{fname}' is not in the PowerPoint-safe stack (Aptos/Calibri/Arial/Consolas/Courier New) and may substitute."
                        ))

                if b.text and b.font_sizes_pt:
                    smallest = min(b.font_sizes_pt)
                    if smallest < min_body_pt - 0.5:
                        issues.append(Issue(
                            slide=idx, severity="ERROR", rule="font-too-small",
                            shape=b.name or b.spid,
                            message=f"Minimum font size {smallest:.1f}pt is below floor ({min_body_pt:.1f}pt for {canvas_w:.2f}\" canvas)."
                        ))

                # Contrast check when explicit text color is present
                if b.text and b.text_rgbs:
                    effective_bg = b.fill_rgb if b.fill_rgb is not None else bg_rgb
                    max_sz = max(b.font_sizes_pt) if b.font_sizes_pt else 16.0
                    min_ratio = 3.0 if max_sz >= 22.0 * scale else 4.5
                    for t_rgb in set(b.text_rgbs):
                        ratio = contrast_ratio(t_rgb, effective_bg)
                        if ratio < min_ratio:
                            issues.append(Issue(
                                slide=idx, severity="ERROR", rule="low-contrast",
                                shape=b.name or b.spid,
                                message=f"Contrast ratio {ratio:.2f}:1 between text {t_rgb} and bg {effective_bg} is below {min_ratio:.1f}:1."
                            ))

                # Video poster frame check
                if b.is_video and not b.has_poster_blip:
                    issues.append(Issue(
                        slide=idx, severity="ERROR", rule="video-missing-poster",
                        shape=b.name or b.spid,
                        message="Embedded video has no still poster_frame_image blip; PowerPoint will display a stretched speaker icon."
                    ))

                # Track headline candidates & body density
                if b.text:
                    if b.y <= canvas_h * 0.25:
                        top_text_boxes.append(b)
                    else:
                        total_bullets += b.bullet_count
                        total_body_words += len(b.text.split())

            # 2. Pairwise bounding-box overlap (>15%)
            for i in range(len(content_boxes)):
                for j in range(i + 1, len(content_boxes)):
                    a, b = content_boxes[i], content_boxes[j]
                    # Skip background container cards that wrap text labels inside
                    if (not a.text and contains(a, b)) or (not b.text and contains(b, a)):
                        continue
                    # Only enforce strict overlap when at least one has text or both are media/text
                    if not a.text and not b.text:
                        continue
                    frac = overlap_fraction(a, b)
                    if frac >= 0.15:
                        issues.append(Issue(
                            slide=idx, severity="ERROR", rule="shape-overlap",
                            shape=f"{a.name or a.spid} <> {b.name or b.spid}",
                            message=f"Shapes overlap by {frac*100:.1f}% (>=15% threshold)."
                        ))

            # 3. Assertion-Evidence headline & CTML density checks (skip Slide 1 cover)
            if idx > 1:
                if top_text_boxes:
                    headline = sorted(top_text_boxes, key=lambda s: s.y)[0]
                    words = headline.text.strip().split()
                    if len(words) < 5:
                        issues.append(Issue(
                            slide=idx, severity="WARN", rule="vague-topic-headline",
                            shape=headline.name or headline.spid,
                            message=f"Headline '{headline.text.strip()}' has only {len(words)} words; Assertion-Evidence requires a complete verifiable sentence."
                        ))
                    if headline.font_sizes_pt and max(headline.font_sizes_pt) < min_title_pt:
                        issues.append(Issue(
                            slide=idx, severity="WARN", rule="headline-too-small",
                            shape=headline.name or headline.spid,
                            message=f"Headline max size {max(headline.font_sizes_pt):.1f}pt is below recommended {min_title_pt:.1f}pt+."
                        ))
                if total_bullets >= 5 or total_body_words >= 95:
                    issues.append(Issue(
                        slide=idx, severity="WARN", rule="ctml-text-overload",
                        message=f"Slide body has {total_bullets} bullets and {total_body_words} words; move prose explanations into Speaker Notes."
                    ))

            # 4. Consecutive identical layout check (AI giveaway)
            cur_sig = layout_signature(boxes, canvas_w, canvas_h)
            if prev_sig is not None and cur_sig and cur_sig == prev_sig and not has_morph:
                issues.append(Issue(
                    slide=idx, severity="WARN", rule="repetitive-layout",
                    message="Slide repeats exact geometry of previous slide without a Morph transition (vary visual layout unless doing intentional slide-per-step)."
                ))
            prev_sig = cur_sig

            # 5. Deterministic !! Morph pairing check
            shared_keys = set(prev_morph_map.keys()) & set(cur_morph_map.keys())
            if shared_keys:
                morph_pairs_found += len(shared_keys)
                for key in sorted(shared_keys):
                    if prev_morph_map[key] != cur_morph_map[key]:
                        issues.append(Issue(
                            slide=idx, severity="ERROR", rule="morph-type-mismatch",
                            shape=key,
                            message=f"Morph pair '{key}' changes OOXML container type ({prev_morph_map[key]} -> {cur_morph_map[key]}); Morph will fail to interpolate."
                        ))
                if not has_morph:
                    issues.append(Issue(
                        slide=idx, severity="WARN", rule="morph-transition-missing",
                        message=f"Slide shares !! Morph key(s) {sorted(shared_keys)} with slide {idx-1} but lacks <p159:morph>; run inject_ooxml_motion.py morph."
                    ))
            prev_morph_map = cur_morph_map

            # 6. Structured Speaker Notes presence
            notes = check_slide_notes(zf, spath)
            if not notes:
                issues.append(Issue(
                    slide=idx, severity="WARN", rule="missing-speaker-notes",
                    message="Slide has empty speaker notes; add [NARRATION], [PEN CUES], [ACTIVE PROMPT], and [OBS CHAPTER]."
                ))

        summary = {
            "file": str(pptx_path),
            "slide_count": len(slide_paths),
            "canvas_inches": [round(canvas_w, 3), round(canvas_h, 3)],
            "morph_pairs_detected": morph_pairs_found,
            "errors": sum(1 for i in issues if i.severity == "ERROR"),
            "warnings": sum(1 for i in issues if i.severity == "WARN"),
        }
        return summary, issues


def main() -> int:
    parser = argparse.ArgumentParser(description="Tier 1 static geometry, style, contrast & CTML linter for .pptx decks.")
    parser.add_argument("pptx", type=Path, help="Path to .pptx file")
    parser.add_argument("--format", choices=["text", "json"], default="text", help="Output format")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on warnings as well as errors")
    args = parser.parse_args()

    if not args.pptx.is_file():
        print(f"Error: file not found: {args.pptx}", file=sys.stderr)
        return 2

    summary, issues = lint_deck(args.pptx)

    if args.format == "json":
        print(json.dumps({"summary": summary, "issues": [asdict(i) for i in issues]}, indent=2))
    else:
        print(
            f"Lint Summary: {summary['file']} | {summary['slide_count']} slides | "
            f"Canvas {summary['canvas_inches'][0]}\"x{summary['canvas_inches'][1]}\" | "
            f"Morph pairs: {summary['morph_pairs_detected']} | "
            f"Errors: {summary['errors']} | Warnings: {summary['warnings']}"
        )
        for i in issues:
            shape_str = f" [{i.shape}]" if i.shape else ""
            print(f"  [{i.severity}] Slide {i.slide} ({i.rule}){shape_str}: {i.message}")
        if not issues:
            print("  PASS: Zero geometry, contrast, font, Morph, or CTML issues detected.")

    if summary["errors"] > 0 or (args.strict and summary["warnings"] > 0):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
