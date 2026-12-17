#!/usr/bin/env python3
"""
Deterministic OOXML Motion Post-Processor for PowerPoint (.pptx).

Capabilities:
  1. inspect  - Dump slide shape IDs (spid), names (including !! Morph keys),
                container types, existing transitions, and <p:timing> status.
  2. morph    - Inject Office 2015 mc:AlternateContent <p159:morph option="byObject"/>
                paired with <p:fade/> fallback and advClick="1" onto specified slides
                or automatically wherever consecutive slides share !!<key> shapes.
  3. animate  - Inject discrete click-paced <p:timing> trees (clickEffect, withEffect,
                afterEffect) targeting shape names or spids from a JSON spec file.

Usage:
  python3 inject_ooxml_motion.py inspect deck.pptx
  python3 inject_ooxml_motion.py morph deck.pptx -o deck_morph.pptx --auto --dur 1200
  python3 inject_ooxml_motion.py animate deck_morph.pptx -o deck_final.pptx --spec motion_spec.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

try:
    from lxml import etree as ET
    USING_LXML = True
except ImportError:
    import xml.etree.ElementTree as ET
    USING_LXML = False

NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "mc": "http://schemas.openxmlformats.org/markup-compatibility/2006",
    "p14": "http://schemas.microsoft.com/office/powerpoint/2010/main",
    "p15": "http://schemas.microsoft.com/office/powerpoint/2012/main",
    "p159": "http://schemas.microsoft.com/office/powerpoint/2015/09/main",
    "a14": "http://schemas.microsoft.com/office/drawing/2010/main",
    "asvg": "http://schemas.microsoft.com/office/drawing/2016/SVG/main",
    "c": "http://schemas.openxmlformats.org/drawingml/2006/chart",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
}

if not USING_LXML:
    for prefix, uri in NS.items():
        if prefix != "rel":
            ET.register_namespace(prefix, uri)

EFFECT_PRESETS = {
    ("entr", "appear"): (1, 0),
    ("entr", "fade"): (10, 0),
    ("entr", "fly"): (2, 4),
    ("entr", "wipe"): (22, 4),
    ("entr", "zoom"): (23, 16),
    ("emph", "pulse"): (26, 0),
    ("emph", "teeter"): (14, 0),
    ("exit", "disappear"): (1, 0),
    ("exit", "fade"): (10, 0),
}


def qn(prefix: str, local: str) -> str:
    return f"{{{NS[prefix]}}}{local}"


def parse_xml(data: bytes):
    return ET.fromstring(data)


def serialize_xml(root) -> bytes:
    if USING_LXML:
        return ET.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def get_slide_order(zf: zipfile.ZipFile) -> List[str]:
    pres_xml = parse_xml(zf.read("ppt/presentation.xml"))
    rels_xml = parse_xml(zf.read("ppt/_rels/presentation.xml.rels"))
    rid_to_target = {
        rel.attrib["Id"]: rel.attrib["Target"]
        for rel in rels_xml.findall(qn("rel", "Relationship"))
    }
    slide_paths: List[str] = []
    sld_id_lst = pres_xml.find(qn("p", "sldIdLst"))
    if sld_id_lst is not None:
        for sld_id in sld_id_lst.findall(qn("p", "sldId")):
            rid = sld_id.attrib.get(qn("r", "id"))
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
    return slide_paths


def extract_slide_shapes(root) -> List[Dict[str, str]]:
    sp_tree = root.find(f"{qn('p','cSld')}/{qn('p','spTree')}")
    if sp_tree is None:
        return []
    out: List[Dict[str, str]] = []
    valid_tags = {
        qn("p", "sp"): "p:sp",
        qn("p", "pic"): "p:pic",
        qn("p", "grpSp"): "p:grpSp",
        qn("p", "graphicFrame"): "p:graphicFrame",
    }
    for child in sp_tree:
        if child.tag not in valid_tags:
            continue
        c_nv_pr = child.find(f".//{qn('p', 'cNvPr')}")
        if c_nv_pr is None:
            continue
        out.append({
            "spid": c_nv_pr.attrib.get("id", ""),
            "name": c_nv_pr.attrib.get("name", ""),
            "tag": valid_tags[child.tag],
        })
    return out


def remove_existing_transitions(root) -> None:
    to_remove = []
    for child in list(root):
        if child.tag == qn("p", "transition"):
            to_remove.append(child)
        elif child.tag == qn("mc", "AlternateContent"):
            if child.find(f".//{qn('p', 'transition')}") is not None:
                to_remove.append(child)
    for elem in to_remove:
        root.remove(elem)


def build_morph_block(dur_ms: int, option: str = "byObject"):
    xml_str = (
        f'<mc:AlternateContent '
        f'xmlns:mc="{NS["mc"]}" '
        f'xmlns:p="{NS["p"]}" '
        f'xmlns:p14="{NS["p14"]}" '
        f'xmlns:p159="{NS["p159"]}">'
        f'  <mc:Choice Requires="p159">'
        f'    <p:transition spd="med" p14:dur="{dur_ms}" advClick="1">'
        f'      <p159:morph option="{option}"/>'
        f'    </p:transition>'
        f'  </mc:Choice>'
        f'  <mc:Fallback>'
        f'    <p:transition spd="med" advClick="1">'
        f'      <p:fade/>'
        f'    </p:transition>'
        f'  </mc:Fallback>'
        f'</mc:AlternateContent>'
    )
    return parse_xml(xml_str.encode("utf-8"))


def insert_transition_in_order(root, trans_elem) -> None:
    """Place transition after clrMapOvr/cSld and before timing/extLst per ECMA-376."""
    insert_idx = len(root)
    for i, child in enumerate(root):
        if child.tag in (qn("p", "timing"), qn("p", "extLst")):
            insert_idx = i
            break
    root.insert(insert_idx, trans_elem)


def build_timing_tree(steps: List[Dict], name_to_spid: Dict[str, str]):
    """Build a valid click-paced ECMA-376 <p:timing> subtree."""
    next_id = 1

    def alloc_id() -> str:
        nonlocal next_id
        val = str(next_id)
        next_id += 1
        return val

    # Group steps into click groups (each clickEffect starts a new click group)
    click_groups: List[List[Dict]] = []
    for step in steps:
        trigger = step.get("trigger", "clickEffect")
        if trigger == "clickEffect" or not click_groups:
            click_groups.append([step])
        else:
            click_groups[-1].append(step)

    root_id = alloc_id()
    seq_id = alloc_id()

    group_xmls: List[str] = []
    bld_spids: List[str] = []

    for grp in click_groups:
        grp_par_id = alloc_id()
        inner_par_id = alloc_id()
        effect_blocks: List[str] = []

        for step in grp:
            raw_target = str(step["target"])
            if raw_target.isdigit():
                spid = raw_target
            elif raw_target in name_to_spid:
                spid = name_to_spid[raw_target]
            else:
                raise ValueError(f"Target shape '{raw_target}' not found on slide.")

            preset_cls = step.get("class", "entr")
            effect_name = step.get("effect", "fade").lower()
            preset_id, preset_subtype = EFFECT_PRESETS.get((preset_cls, effect_name), (10, 0))
            trigger = step.get("trigger", "clickEffect")
            delay_ms = int(step.get("delay_ms", 0))
            dur_ms = int(step.get("duration_ms", 400))

            if spid not in bld_spids:
                bld_spids.append(spid)

            eff_par_id = alloc_id()
            set_id = alloc_id()
            anim_id = alloc_id()

            if preset_cls == "entr":
                vis_val = "visible"
                behavior_xml = (
                    f'<p:set>'
                    f'  <p:cBhvr>'
                    f'    <p:cTn id="{set_id}" dur="1" fill="hold">'
                    f'      <p:stCondLst><p:cond delay="0"/></p:stCondLst>'
                    f'    </p:cTn>'
                    f'    <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
                    f'    <p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>'
                    f'  </p:cBhvr>'
                    f'  <p:to><p:strVal val="{vis_val}"/></p:to>'
                    f'</p:set>'
                )
                if effect_name != "appear":
                    behavior_xml += (
                        f'<p:animEffect transition="in" filter="{effect_name}">'
                        f'  <p:cBhvr>'
                        f'    <p:cTn id="{anim_id}" dur="{dur_ms}"/>'
                        f'    <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
                        f'  </p:cBhvr>'
                        f'</p:animEffect>'
                    )
            elif preset_cls == "exit":
                behavior_xml = ""
                if effect_name != "disappear":
                    behavior_xml += (
                        f'<p:animEffect transition="out" filter="{effect_name}">'
                        f'  <p:cBhvr>'
                        f'    <p:cTn id="{anim_id}" dur="{dur_ms}"/>'
                        f'    <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
                        f'  </p:cBhvr>'
                        f'</p:animEffect>'
                    )
                behavior_xml += (
                    f'<p:set>'
                    f'  <p:cBhvr>'
                    f'    <p:cTn id="{set_id}" dur="1" fill="hold">'
                    f'      <p:stCondLst><p:cond delay="{dur_ms if effect_name != "disappear" else 0}"/></p:stCondLst>'
                    f'    </p:cTn>'
                    f'    <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
                    f'    <p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>'
                    f'  </p:cBhvr>'
                    f'  <p:to><p:strVal val="hidden"/></p:to>'
                    f'</p:set>'
                )
            else:
                # Emphasis (pulse via opacity dip/restore)
                behavior_xml = (
                    f'<p:animEffect transition="in" filter="fade">'
                    f'  <p:cBhvr>'
                    f'    <p:cTn id="{anim_id}" dur="{dur_ms}"/>'
                    f'    <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
                    f'  </p:cBhvr>'
                    f'</p:animEffect>'
                )

            effect_blocks.append(
                f'<p:par>'
                f'  <p:cTn id="{eff_par_id}" presetID="{preset_id}" presetClass="{preset_cls}" '
                f'         presetSubtype="{preset_subtype}" fill="hold" nodeType="{trigger}">'
                f'    <p:stCondLst><p:cond delay="{delay_ms}"/></p:stCondLst>'
                f'    <p:childTnLst>{behavior_xml}</p:childTnLst>'
                f'  </p:cTn>'
                f'</p:par>'
            )

        group_xmls.append(
            f'<p:par>'
            f'  <p:cTn id="{grp_par_id}" fill="hold">'
            f'    <p:stCondLst><p:cond delay="indefinite"/></p:stCondLst>'
            f'    <p:childTnLst>'
            f'      <p:par>'
            f'        <p:cTn id="{inner_par_id}" fill="hold">'
            f'          <p:stCondLst><p:cond delay="0"/></p:stCondLst>'
            f'          <p:childTnLst>{"".join(effect_blocks)}</p:childTnLst>'
            f'        </p:cTn>'
            f'      </p:par>'
            f'    </p:childTnLst>'
            f'  </p:cTn>'
            f'</p:par>'
        )

    bld_xml = "".join(f'<p:bldP spid="{s}" grpId="0"/>' for s in bld_spids)
    timing_xml = (
        f'<p:timing xmlns:p="{NS["p"]}">'
        f'  <p:tnLst>'
        f'    <p:par>'
        f'      <p:cTn id="{root_id}" dur="indefinite" restart="never" nodeType="tmRoot">'
        f'        <p:childTnLst>'
        f'          <p:seq concurrent="1" nextAc="seek">'
        f'            <p:cTn id="{seq_id}" dur="indefinite" nodeType="mainSeq">'
        f'              <p:childTnLst>{"".join(group_xmls)}</p:childTnLst>'
        f'            </p:cTn>'
        f'            <p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
        f'            <p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>'
        f'          </p:seq>'
        f'        </p:childTnLst>'
        f'      </p:cTn>'
        f'    </p:par>'
        f'  </p:tnLst>'
        f'  <p:bldLst>{bld_xml}</p:bldLst>'
        f'</p:timing>'
    )
    return parse_xml(timing_xml.encode("utf-8"))


def rewrite_pptx(in_path: Path, out_path: Path, replacements: Dict[str, bytes]) -> None:
    tmp_path = out_path.with_suffix(".pptx.tmp")
    with zipfile.ZipFile(in_path, "r") as zin, zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename in replacements:
                zout.writestr(item, replacements[item.filename])
            else:
                zout.writestr(item, zin.read(item.filename))
    tmp_path.replace(out_path)


def cmd_inspect(args: argparse.Namespace) -> int:
    with zipfile.ZipFile(args.pptx, "r") as zf:
        slides = get_slide_order(zf)
        report = []
        for idx, spath in enumerate(slides, start=1):
            root = parse_xml(zf.read(spath))
            shapes = extract_slide_shapes(root)
            morph = root.find(f".//{qn('p159', 'morph')}") is not None
            timing = root.find(qn("p", "timing")) is not None
            report.append({
                "slide": idx,
                "path": spath,
                "has_morph": morph,
                "has_timing": timing,
                "morph_keys": [s["name"] for s in shapes if s["name"].startswith("!!")],
                "shapes": shapes,
            })
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for s in report:
            print(
                f"Slide {s['slide']} ({s['path']}) | morph={s['has_morph']} | "
                f"timing={s['has_timing']} | !!keys={s['morph_keys']}"
            )
            for sh in s["shapes"]:
                print(f"    spid={sh['spid']:>4}  {sh['tag']:<14}  name={sh['name']}")
    return 0


def cmd_morph(args: argparse.Namespace) -> int:
    out_path = args.output or args.pptx
    target_slides: Set[int] = set()
    if args.slides:
        for tok in args.slides.split(","):
            tok = tok.strip()
            if tok:
                target_slides.add(int(tok))

    replacements: Dict[str, bytes] = {}
    injected: List[int] = []

    with zipfile.ZipFile(args.pptx, "r") as zf:
        slides = get_slide_order(zf)
        prev_keys: Set[str] = set()
        for idx, spath in enumerate(slides, start=1):
            root = parse_xml(zf.read(spath))
            shapes = extract_slide_shapes(root)
            cur_keys = {s["name"] for s in shapes if s["name"].startswith("!!")}

            should_inject = idx in target_slides or (args.auto and bool(prev_keys & cur_keys))
            if should_inject:
                remove_existing_transitions(root)
                insert_transition_in_order(root, build_morph_block(args.dur, args.option))
                replacements[spath] = serialize_xml(root)
                injected.append(idx)
            prev_keys = cur_keys

    rewrite_pptx(args.pptx, out_path, replacements)
    print(f"Injected p159:morph (dur={args.dur}ms, option={args.option}, advClick=1) on slides {injected} -> {out_path}")
    return 0


def cmd_animate(args: argparse.Namespace) -> int:
    out_path = args.output or args.pptx
    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    slide_specs = {int(entry["slide"]): entry["steps"] for entry in spec.get("slides", [])}

    replacements: Dict[str, bytes] = {}
    animated: List[int] = []

    with zipfile.ZipFile(args.pptx, "r") as zf:
        slides = get_slide_order(zf)
        for idx, spath in enumerate(slides, start=1):
            if idx not in slide_specs:
                continue
            root = parse_xml(zf.read(spath))
            shapes = extract_slide_shapes(root)
            name_to_spid = {s["name"]: s["spid"] for s in shapes if s["name"]}

            existing = root.find(qn("p", "timing"))
            if existing is not None:
                root.remove(existing)

            timing_elem = build_timing_tree(slide_specs[idx], name_to_spid)
            ext_lst = root.find(qn("p", "extLst"))
            if ext_lst is not None:
                root.insert(list(root).index(ext_lst), timing_elem)
            else:
                root.append(timing_elem)

            replacements[spath] = serialize_xml(root)
            animated.append(idx)

    rewrite_pptx(args.pptx, out_path, replacements)
    print(f"Injected click-paced <p:timing> on slides {animated} -> {out_path}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Deterministic OOXML Morph and <p:timing> injector for .pptx")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ins = sub.add_parser("inspect", help="Inspect slide shape IDs, !! Morph keys, and timing")
    p_ins.add_argument("pptx", type=Path)
    p_ins.add_argument("--json", action="store_true")
    p_ins.set_defaults(func=cmd_inspect)

    p_m = sub.add_parser("morph", help="Inject p159:morph with p:fade fallback")
    p_m.add_argument("pptx", type=Path)
    p_m.add_argument("-o", "--output", type=Path, default=None)
    p_m.add_argument("--auto", action="store_true", help="Auto-detect consecutive slides sharing !! keys")
    p_m.add_argument("--slides", type=str, default="", help="Comma-separated 1-based destination slide numbers")
    p_m.add_argument("--dur", type=int, default=1200, help="Transition duration in ms (default: 1200)")
    p_m.add_argument("--option", choices=["byObject", "byWord", "byChar"], default="byObject")
    p_m.set_defaults(func=cmd_morph)

    p_a = sub.add_parser("animate", help="Inject click-paced <p:timing> from JSON spec")
    p_a.add_argument("pptx", type=Path)
    p_a.add_argument("-o", "--output", type=Path, default=None)
    p_a.add_argument("--spec", type=Path, required=True, help="JSON animation specification file")
    p_a.set_defaults(func=cmd_animate)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
