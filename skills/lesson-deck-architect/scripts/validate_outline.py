#!/usr/bin/env python3
"""
Deterministic Pre-Compilation Validator for Lesson outline.json Blueprints.

Enforces CTML + Assertion-Evidence pedagogy, 5-key theme completeness,
3-state PowerPoint Cameo choreography, layout variety, anti-transient motion,
active-learning cues, and structured speaker notes before .pptx compilation.

Usage:
  python3 validate_outline.py outline.json
  python3 validate_outline.py outline.json --format json --strict
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REQUIRED_THEME_KEYS = {"primary", "secondary", "accent", "light", "bg"}
VALID_CAMEO_STATES = {
    "high-social-presence",
    "guided-co-presence",
    "zero-clutter-drawing",
}
VALID_PROTOCOLS = {
    "none",
    "poe-predict",
    "poe-observe",
    "poe-explain",
    "peer-instruction",
    "chat-waterfall",
    "summary-zoom",
}


@dataclass
class Issue:
    slide: int
    severity: str  # "ERROR" | "WARN"
    rule: str
    message: str


def validate_outline(data: Dict) -> Tuple[Dict, List[Issue]]:
    issues: List[Issue] = []

    if not data.get("deckTitle"):
        issues.append(Issue(0, "ERROR", "missing-deck-title", "Top-level 'deckTitle' is required."))

    theme = data.get("theme", {})
    missing_theme = REQUIRED_THEME_KEYS - set(theme.keys())
    if missing_theme:
        issues.append(Issue(
            0, "ERROR", "incomplete-theme",
            f"Theme must define all 5 keys (primary, secondary, accent, light, bg); missing: {sorted(missing_theme)}."
        ))

    slides = data.get("slides", [])
    if not isinstance(slides, list) or not slides:
        issues.append(Issue(0, "ERROR", "no-slides", "outline.json must contain a non-empty 'slides' array."))
        return {"slides": 0, "errors": len(issues), "warnings": 0}, issues

    prev_layout: Optional[str] = None
    prev_cameo: Optional[str] = None
    active_count = 0

    for idx, s in enumerate(slides, start=1):
        s_num = int(s.get("index", idx))
        headline = str(s.get("assertionHeadline", "")).strip()
        evidence = str(s.get("visualEvidence", "")).strip()
        cameo = str(s.get("cameoState", "")).strip()
        layout = str(s.get("layoutPattern", "")).strip()
        protocol = str(s.get("activeProtocol", "none")).strip()
        motion = s.get("motion") or {}
        notes = s.get("speakerNotes") or {}

        # 1. Assertion-Evidence Headline (skip slide 1 cover check for length)
        if not headline:
            issues.append(Issue(s_num, "ERROR", "missing-headline", "Slide is missing 'assertionHeadline'."))
        elif idx > 1 and len(headline.split()) < 5:
            issues.append(Issue(
                s_num, "ERROR", "vague-topic-headline",
                f"Assertion headline '{headline}' has <5 words; write a complete verifiable sentence."
            ))

        # 2. Visual Evidence
        if not evidence:
            issues.append(Issue(s_num, "ERROR", "missing-visual-evidence", "Every slide must specify 'visualEvidence' (diagram, chart, trimmed diff, or trace)."))
        elif "bullet" in evidence.lower() and "no bullet" not in evidence.lower():
            issues.append(Issue(
                s_num, "WARN", "bullet-evidence-risk",
                "visualEvidence mentions bullets; replace bulleted prose with graphics/diagrams + spoken notes."
            ))

        # 3. Three-State Cameo Choreography
        if cameo not in VALID_CAMEO_STATES:
            issues.append(Issue(
                s_num, "ERROR", "invalid-cameo-state",
                f"cameoState '{cameo}' must be one of {sorted(VALID_CAMEO_STATES)}."
            ))
        elif cameo == "guided-co-presence" and prev_cameo == "high-social-presence":
            paired = motion.get("pairedObjects", []) if isinstance(motion, dict) else []
            if "!!instructor_cameo" not in paired:
                issues.append(Issue(
                    s_num, "WARN", "cameo-morph-unpaired",
                    "Transitioning from high-social-presence to guided-co-presence without '!!instructor_cameo' in motion.pairedObjects."
                ))

        # 4. Layout Variety
        if not layout:
            issues.append(Issue(s_num, "WARN", "missing-layout-pattern", "Specify 'layoutPattern' to prevent repetitive consecutive layouts."))
        elif prev_layout and layout == prev_layout and motion.get("type") not in ("morph-target", "slide-per-step"):
            issues.append(Issue(
                s_num, "WARN", "repetitive-layout",
                f"Consecutive slides share layoutPattern '{layout}' without Morph or slide-per-step progression."
            ))

        # 5. Anti-Transience Motion Check
        if isinstance(motion, dict):
            m_type = str(motion.get("type", "")).lower()
            if "auto" in m_type or motion.get("autoPlay") is True:
                issues.append(Issue(
                    s_num, "ERROR", "transient-autoplay-motion",
                    "Auto-playing continuous motion violates Mayer's Segmenting Principle; use discrete click-paced Morph or clickEffect."
                ))

        # 6. Active-Learning Protocol Check
        if protocol not in VALID_PROTOCOLS:
            issues.append(Issue(
                s_num, "WARN", "unknown-active-protocol",
                f"activeProtocol '{protocol}' not in standard set {sorted(VALID_PROTOCOLS)}."
            ))
        elif protocol != "none":
            active_count += 1

        # 7. Structured Speaker Notes Check
        if not isinstance(notes, dict) or not notes.get("narration"):
            issues.append(Issue(
                s_num, "ERROR", "missing-speaker-notes",
                "speakerNotes.narration is required on every slide (Modality Principle)."
            ))
        elif cameo == "zero-clutter-drawing" and not notes.get("penCues"):
            issues.append(Issue(
                s_num, "WARN", "missing-pen-cues",
                "zero-clutter-drawing slide should include speakerNotes.penCues (Ctrl+P live annotation reminders)."
            ))

        prev_layout = layout or None
        prev_cameo = cameo or None

    if len(slides) >= 6 and active_count == 0:
        issues.append(Issue(
            0, "WARN", "no-active-learning",
            f"Deck has {len(slides)} slides with zero active-learning protocols (add POE, Peer Instruction, or Chat Waterfall)."
        ))

    summary = {
        "deckTitle": data.get("deckTitle", ""),
        "slides": len(slides),
        "active_learning_slides": active_count,
        "errors": sum(1 for i in issues if i.severity == "ERROR"),
        "warnings": sum(1 for i in issues if i.severity == "WARN"),
    }
    return summary, issues


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate lesson outline.json against CTML & Assertion-Evidence rules.")
    parser.add_argument("outline", type=Path, help="Path to outline.json")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--strict", action="store_true", help="Fail on warnings too")
    args = parser.parse_args()

    if not args.outline.is_file():
        print(f"Error: file not found: {args.outline}", file=sys.stderr)
        return 2

    data = json.loads(args.outline.read_text(encoding="utf-8"))
    summary, issues = validate_outline(data)

    if args.format == "json":
        print(json.dumps({"summary": summary, "issues": [asdict(i) for i in issues]}, indent=2))
    else:
        print(
            f"Outline Summary: {summary['deckTitle']} | {summary['slides']} slides | "
            f"Active checkpoints: {summary['active_learning_slides']} | "
            f"Errors: {summary['errors']} | Warnings: {summary['warnings']}"
        )
        for i in issues:
            loc = f"Slide {i.slide}" if i.slide > 0 else "Deck"
            print(f"  [{i.severity}] {loc} ({i.rule}): {i.message}")
        if not issues:
            print("  PASS: Outline satisfies Assertion-Evidence, CTML, Cameo, and active-learning contracts.")

    if summary["errors"] > 0 or (args.strict and summary["warnings"] > 0):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
