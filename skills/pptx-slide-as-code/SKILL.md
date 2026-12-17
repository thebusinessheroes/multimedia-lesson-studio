---
name: pptx-slide-as-code
description: >-
  Compile editable PowerPoint (.pptx) decks as modular code with python-pptx,
  PptxGenJS, or Open XML SDK, including SVG/charts, video poster frames, and
  Antigravity/Codex workflows. Use for slide compilation scripts. Don't use for
  pedagogy planning, OOXML patching/QA, or OBS setup.
---

# PPTX Slide-as-Code Compilation

Treat every multimedia lesson deck as **compiled software** inside a 5-stage closed loop:
1. **Structured Sources** (`outline.json`, markdown notes, live code demos)
2. **Modular Compiler Code** (`python-pptx`, `PptxGenJS`, or `.NET Open XML SDK`)
3. **OOXML Motion Layer** (`!!` Morph + click-paced `<p:timing>` via `ooxml-motion-and-qa`)
4. **Two-Tier Automated Visual QA Gate** (Tier 1 static linter -> Tier 2 LibreOffice/Poppler 150 DPI vision loop)
5. **Desktop PowerPoint Final Walkthrough** (verify fonts, Morph curves, timing, video triggers)

**Never** generate full-slide raster images with baked-in text — text must remain native, copyable, editable vectors.

For engine comparisons, 11 `python-pptx` production pitfalls, and Antigravity vs. Codex architecture details, read [Engines & Agent Workflows Reference](./references/engines-and-agent-workflows.md).

## 1. Choose the Right Compilation Engine

| Engine | Canvas Default (16:9) | Strengths | Motion Path |
| :--- | :--- | :--- | :--- |
| **`python-pptx`** (Python) | `13.333" × 7.5"` (set explicitly!) | Cleanest Python ecosystem; pairs directly with `lxml` and bundled Python QA/OOXML scripts | Post-process via `inject_ooxml_motion.py` (`!!` Morph / `<p:timing>`) or slide-per-step |
| **`PptxGenJS`** (Node/JS) | **`10.0" × 5.625"`** (`LAYOUT_16x9`!) | Native SVG, GIF, video (`addMedia`), `objectName: "!!key"`, modular `createSlide(pres, theme)` + Codex `js_repl` | Post-process via `inject_ooxml_motion.py` or slide-per-step |
| **`.NET Open XML SDK` / `Clippit`** | Explicit EMU | Native strongly-typed `Presentation.Timing` & `p159:morph` APIs on Linux/macOS/Windows | Native OOXML APIs |
| **Dual COM/OOXML MCP** (Windows only) | Native PPT | Exposes `TimeLine.MainSequence.AddEffect` directly in desktop PowerPoint | Native COM (Windows only) |

> **CRITICAL COORDINATE TRAP:** `PptxGenJS` `LAYOUT_16x9` is **`10" × 5.625"`**, whereas `python-pptx` widescreen is **`13.333" × 7.5"`** (and default `python-pptx` is 4:3 `10" × 7.5"` unless you set `prs.slide_width = Inches(13.333)` and `prs.slide_height = Inches(7.5)`!). Always reconcile coordinates to your exact canvas before emitting layout code.

## 2. Modular Deck Architecture

Structure multi-slide decks as modular, independently testable units:

- **Strict 5-key theme object:** Enforce `primary`, `secondary`, `accent`, `light`, `bg` across every slide module.
- **Per-slide modules:**
  - *PptxGenJS:* One synchronous JS module per slide exporting `createSlide(pres, theme)`, compiled via `slides/compile.js` (enables parallel subagent fan-out in waves of 5–6 slides).
  - *python-pptx:* Shared `theme.py` + `helpers.py` (margin-safe grids, syntax-highlighted code blocks with dimmed context lines, callout badges, speaker-note serializer) + modular `slides/slide_01_*.py` compiled by `build_deck.py`.
- **Codex Sandbox Portability:** Wrap builds in a clean CLI entrypoint (e.g., `python3 build_deck.py` or `node slides/compile.js` / `js_repl`) rather than fragile inline `python -e` or `bash -c` one-liners.

## 3. Typography, Layout & Asset Contracts

Enforce these defaults in code so Tier 1 linting passes on the first build:

- **Safe Margins & Spacing:** Outer margins `>= 0.5"`; consistent `0.3"` or `0.5"` inter-block gaps; `< 15%` bounding-box overlap; zero off-canvas overflow.
- **Typography:**
  - Assertion headline: `32–36 pt+` bold, left-aligned, PowerPoint-safe sans-serif (`Aptos`, `Calibri`, or `Arial`).
  - Body / labels: `14–16 pt` minimum, left-aligned, high WCAG contrast (`>= 4.5:1`).
  - Code blocks: `Consolas` or `Courier New`, `>= 13–14 pt`, dimmed context lines + accent-highlighted mutated tokens, ASCII hyphens (`-`).
  - **Ban AI giveaways:** No decorative thin horizontal accent bars beneath titles; no repetitive identical layouts across consecutive slides.
- **Vector Diagrams & Quantitative Charts:**
  - Use **SVG** graphics for architecture/control-flow diagrams (sharp up to 8× zoom). Native in PptxGenJS (`addImage`); in `python-pptx`, use PNG high-DPI fallback or `asvg:svgBlip` XML extension (`{96DAC541-7B7A-43D3-8B79-37D633B846F1}`).
  - Keep quantitative data as **native PowerPoint charts** where supported (note `python-pptx` supports 6 core chart families; build specialized swimlanes, waterfall latency charts, heatmaps, and architecture cards from **grouped native vector rectangles + editable text runs**).
- **Local Assets Only:** Download remote images locally before calling `python-pptx` `add_picture()` (which rejects HTTPS URLs). Never copy slides via naive XML cloning (silently breaks embedded image relationship IDs `rId`).
- **Runtime Videos & Poster Frames:**
  - When demonstrating live web/UI/API behavior in Antigravity, delegate capture to the `browser` subagent (`/browser` Chrome DevTools) to record screenshots, console/network traces, and MP4 clips.
  - When embedding MP4 videos via `slide.shapes.add_movie()` (`python-pptx`) or `slide.addMedia()` (`PptxGenJS`), **ALWAYS pass an explicit still `poster_frame_image`** (otherwise PowerPoint renders a stretched generic speaker icon!).
  - Optionally name media shapes cleanly so `ooxml-motion-and-qa` can attach click triggers or bookmarks (`Alt+End`).
- **Deterministic Morph Naming:**
  - Assign `shape.name = "!!<key>"` (`python-pptx`) or `objectName: "!!<key>"` (`PptxGenJS`) on every element participating in cross-slide Morph (`!!instructor_cameo`, `!!focus_highlight`, `!!ast_node_1`), matching the exact OOXML container type across consecutive slides.
- **Structured Speaker Notes on Every Slide:**
  - Populate `slide.notes_slide.notes_text_frame.text` (`python-pptx`) or `slide.addNotes(...)` (`PptxGenJS`) with four labeled sections: `[NARRATION]`, `[PEN CUES]`, `[ACTIVE PROMPT]`, `[OBS CHAPTER]`.

## 4. Mandatory Handoff to Motion & QA

After compiling the raw `.pptx`:
1. Activate `ooxml-motion-and-qa` to inject `p159:morph` / `<p:timing>` XML (if using animations/Morph) and run the **Two-Tier Visual QA Gate** (`lint_pptx.py` + `qa_render_contact_sheet.py` + multimodal image inspection).
2. Iterate on code fixes until Tier 1 exits `0` and Tier 2 visual inspection shows zero clipping, overlap, or contrast flaws.
3. Recommend `/compact` if context grows large across multi-round visual QA loops.
