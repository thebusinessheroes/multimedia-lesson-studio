---
name: ooxml-motion-and-qa
description: >-
  Inject deterministic !! OOXML Morph (p159:morph) and click-paced <p:timing>
  animations into .pptx packages and run Two-Tier Visual QA (static linter +
  headless LibreOffice/Poppler contact sheets). Use after compiling .pptx decks.
  Don't use for lesson outlines or live OBS setup.
---

# OOXML Motion Engineering & Two-Tier Visual QA

Mainstream open-source libraries (`python-pptx`, `PptxGenJS`) expose **no public API** for slide transitions or object animations, and unlinted LLM slide scripts fail ~12% of slides via clipping or overlap. Use the four motion patterns and bundled executable scripts below to guarantee deterministic, anti-transient motion and <1% layout defects.

For raw OOXML schemas (`p159:morph`, `<p:timing>`, `asvg:svgBlip`, media bookmark extensions) and linting rule details, read [OOXML Patterns Reference](./references/ooxml-patterns.md).

## 1. Choose the Right Motion Pattern

| Goal | Recommended Pattern | Why |
| :--- | :--- | :--- |
| Spatial zoom, execution pointer movement, expanding data structure, resizing `!!instructor_cameo` | **Pattern A: Deterministic `!!` OOXML Morph (`p159:morph`)** | Cleanest and least brittle; interpolates position, size, color, and opacity across consecutive slides when shapes share exact OOXML container type and `p:cNvPr/@name="!!<key>"`. |
| Sequential code builds or multi-step terminal traces (no spatial motion) | **Pattern B: Slide-per-Step Progressive Disclosure** | Zero-risk: emit 1 slide per reveal state (`for k in range(1, len(STEPS)+1)`). Never breaks from orphaned `spid` and exposes every intermediate state to headless PDF/JPEG visual QA. |
| Intra-slide entrances, emphasis, exits, or staggered reveals on a single canvas | **Pattern C: Click-Paced `<p:timing>` Injection or Template Mutation** | Mutate designer template text/fills *in place* (NEVER delete/recreate animated shapes or `shape_id` orphans `<p:spTgt spid="..."/>`), OR inject click-gated `mainSeq` `<p:timing>` via `inject_ooxml_motion.py`. |
| Desktop Windows PowerPoint automation | **Pattern D: Dual COM/OOXML MCP** (`powerpoint_mcp` / `Diapo`) | Direct access to `TimeLine.MainSequence.AddEffect` on Windows hosts with Office installed. |

> **Anti-Transience Rule:** Always set `advClick="1"` on Morph transitions and `nodeType="clickEffect"` on primary animation triggers (optional `withEffect` / `afterEffect` stagger delays in ms for tightly paired companion elements). Never create continuous auto-playing loops.

## 2. Executable OOXML & QA Scripts

All scripts run with Python 3 (`scripts/` inside this skill directory):

### Inspect Shape IDs, `!!` Morph Keys, and Existing Timing
```bash
python3 scripts/inject_ooxml_motion.py inspect deck.pptx
```

### Inject Deterministic OOXML Morph (`p159:morph` + `p:fade` Fallback)
Automatically detects consecutive slides sharing `!!<key>` shape names (or targets explicit `--slides 2,3,5`), injecting an Office 2015 `mc:AlternateContent` Choice block (`<p159:morph option="byObject"/>`, `p14:dur="1200"`, `advClick="1"`) with `<p:fade/>` fallback:
```bash
python3 scripts/inject_ooxml_motion.py morph deck.pptx -o deck_morph.pptx --auto --dur 1200
```

### Inject Click-Paced `<p:timing>` Object Animations
Applies discrete click-gated entrance (`entr`), emphasis (`emph`), or exit (`exit`) effects targeting shape names or numeric `spid`s via a JSON spec file:
```bash
python3 scripts/inject_ooxml_motion.py animate deck_morph.pptx -o deck_final.pptx --spec motion_spec.json
```
See [OOXML Patterns Reference](./references/ooxml-patterns.md) for the `motion_spec.json` schema.

## 3. Mandatory Two-Tier Visual QA Gate

Run BOTH tiers before delivering any `.pptx` file:

### Tier 1 — Static Geometry, Style, Contrast & Pedagogical Linter
Checks canvas coordinate reconciliation (`10"×5.625"` vs `13.333"×7.5"`), margins (`>= 0.5"`), off-canvas clipping, bounding-box overlaps (`< 15%`), PowerPoint-safe font stacks, font sizes (`>= 14pt` body / `>= 32pt` headline), WCAG foreground/background contrast, banned AI giveaways (title accent bars, consecutive identical layouts, vague topic titles), `!!` Morph container pairing, speaker notes presence, and video poster frames:
```bash
python3 scripts/lint_pptx.py deck_final.pptx --format text
# Use --format json for automated LLM repair loops (exits 1 if errors exist)
```
Fix every reported `ERROR` (and review `WARN` items) in the source generator script, recompile, and re-run `lint_pptx.py` until exit code is `0`.

### Tier 2 — Pixel-Level Multimodal Visual Inspection
1. Render slides to 150 DPI JPEGs and assemble 4-column labeled contact sheets:
   ```bash
   python3 scripts/qa_render_contact_sheet.py deck_final.pptx --out-dir ./qa_frames --dpi 150
   # After patching specific slides (e.g., slide 4), selectively re-render only that range:
   python3 scripts/qa_render_contact_sheet.py deck_final.pptx --out-dir ./qa_frames --first 4 --last 4
   ```
2. Visually inspect every generated contact sheet (`qa_frames/contact_sheet_*.jpg`) — and individual full-resolution slide JPEGs (`qa_frames/slide-*.jpg`) whenever text looks tight — using `read_file` (or Codex `view_image`).
3. Verify: zero clipped text, zero colliding labels, crisp code readability, clean margins, clear Cameo framing, and high contrast. Loop back to code edits until zero visual defects remain.

### Final Desktop PowerPoint Caveat (Always Communicate to User)
Headless LibreOffice silently substitutes missing local fonts and renders only **static resting frames** — it cannot validate dynamic `p159:morph` interpolation curves, `<p:timing>` click triggers, PowerPoint Cameo live camera feeds, or embedded MP4 playback/bookmarks. Always prompt the instructor to run a quick final walkthrough in **desktop PowerPoint Slide Show mode** prior to live broadcast.
