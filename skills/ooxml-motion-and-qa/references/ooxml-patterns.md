# OOXML Motion, Media Extensions, and Static Linting Reference

## 1. Deterministic `!!` OOXML Morph (`p159:morph`)

PowerPoint's Morph engine interpolates position, size, rotation, color, and opacity across consecutive slides whenever two shapes share:
1. The **same OOXML container type** (e.g., `p:sp` to `p:sp`, `p:pic` to `p:pic`, `p:grpSp` to `p:grpSp`), AND
2. Identical Selection Pane names prefixed with double exclamation marks: `p:cNvPr/@name="!!<key>"` (e.g., `!!instructor_cameo`, `!!focus_highlight`, `!!ast_node_1`).

### Required Slide XML Block (Office 2015 `mc:AlternateContent`)
Inject immediately after `</p:cSld>` / `</p:clrMapOvr>` and before `<p:timing>` inside `ppt/slides/slideN.xml` (on the **destination** slide `N` transitioning from `N-1`):

```xml
<mc:AlternateContent
    xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"
    xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"
    xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main"
    xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main">
  <mc:Choice Requires="p159">
    <p:transition spd="med" p14:dur="1200" advClick="1">
      <p159:morph option="byObject"/>
    </p:transition>
  </mc:Choice>
  <mc:Fallback>
    <p:transition spd="med" advClick="1">
      <p:fade/>
    </p:transition>
  </mc:Fallback>
</mc:AlternateContent>
```

> **Note:** Setting `advClick="1"` enforces Mayer's Segmenting Principle (instructor-paced click advance). Typical lesson Morph durations are `700`–`1500` ms (`2000` ms max for dramatic structural zooms).

## 2. Click-Paced Intra-Slide `<p:timing>` Architecture (ECMA-376 §19.5)

- **Template-Mutation Rule:** `python-pptx` preserves existing `<p:timing>` trees untouched across open/save round-trips **only if you mutate existing shapes in place** (`.text_frame`, fills, coordinates). Deleting and recreating an animated shape assigns a new `shape_id`, leaving `<p:spTgt spid="..."/>` pointing at a dead ID.
- **Programmatic `<p:timing>` Structure:**
  - Root `<p:timing>` -> `<p:tnLst>` -> `<p:par>` (`nodeType="tmRoot"`) -> `<p:seq concurrent="1" nextAc="seek">` (`nodeType="mainSeq"`).
  - Each click group is a `<p:par>` with `<p:stCondLst><p:cond delay="indefinite"/></p:stCondLst>`.
  - Primary trigger inside a click group uses `nodeType="clickEffect"`; synchronized or staggered companions chain via `nodeType="withEffect"` or `nodeType="afterEffect"` with millisecond `<p:cond delay="800"/>` offsets.
  - PowerPoint automatically hides shapes targeted by an entrance (`presetClass="entr"`) effect until their click trigger fires.
  - Common `presetID` values (`presetClass="entr"`): `1` (Appear), `10` (Fade), `2` (Fly In), `22` (Wipe). Emphasis (`presetClass="emph"`): `26` (Pulse). Exit (`presetClass="exit"`): `10` (Fade Out).

### `motion_spec.json` Schema for `scripts/inject_ooxml_motion.py animate`
```json
{
  "slides": [
    {
      "slide": 3,
      "steps": [
        {
          "target": "code_callout_1",
          "effect": "fade",
          "class": "entr",
          "trigger": "clickEffect",
          "delay_ms": 0,
          "duration_ms": 400
        },
        {
          "target": "code_callout_2",
          "effect": "fade",
          "class": "entr",
          "trigger": "withEffect",
          "delay_ms": 800,
          "duration_ms": 400
        }
      ]
    }
  ]
}
```
`target` may be either the shape's `p:cNvPr/@name` string or its integer `spid` (`p:cNvPr/@id`).

## 3. SVG & Media Extension GUIDs

- **Native SVG in `python-pptx`:** Standard `python-pptx` historically lacked native SVG recognition; use either `PptxGenJS` (native SVG), PR #1115 SVG pipeline, or raw OOXML `<a:ext uri="{96DAC541-7B7A-43D3-8B79-37D633B846F1}"><asvg:svgBlip r:embed="rId..."/></a:ext>` paired with a PNG fallback blip.
- **Media Trim & Video Bookmarks (`Alt+End` live seek):** Embed inside the `<p:nvPicPr><p:nvPr><p:extLst>` media extension URI `{DAA4B4D4-6D71-4841-9C94-3DE7FCFB9230}` (`p14:media`) using `<p14:trim st="..." end="..."/>` and `<p14:bmkLst><p14:bmk name="..." time="..."/></p14:bmkLst>` (milliseconds).
- **Mandatory Poster Frame:** Every embedded MP4 must carry a real still image relationship (`poster_frame_image`) so PowerPoint never falls back to a stretched speaker icon.

## 4. Static Linter Categories (`scripts/lint_pptx.py`)

Inspired by SlideForge's 46-rule pre-execution static linter (reducing broken slides from ~12% to <1%):
1. **Canvas & Bounds:** Detect `10"×5.625"` vs `13.333"×7.5"` canvas; flag off-canvas clipping (`< 0"` or `> width/height`) and margin violations (`< 0.5"` scaled proportionally on `10"` canvas).
2. **Pairwise Bounding-Box Overlap:** Compute intersection-over-min-area across non-background content shapes; flag overlaps `>= 15%` (ignoring intentional background cards that fully contain child labels).
3. **Typography & Font Safety:** Flag non-PowerPoint-safe fonts (allowlist: `Aptos`, `Calibri`, `Arial`, `Consolas`, `Courier New`, `Segoe UI`, `Helvetica`, `Helvetica Neue`, `Menlo`, `Georgia`, `Cambria`, `Verdana`, `Tahoma`), body text `< 14 pt` (scaled on 10" canvas), and missing large assertion headline.
4. **Contrast Check:** Calculate WCAG 2.1 relative luminance contrast ratio between explicit shape fill/slide background and explicit text run color; flag `< 4.5:1` for normal text or `< 3.0:1` for large text (`>= 18 pt bold` / `>= 24 pt`).
5. **AI-Slide Giveaways & CTML Checks:**
   - Thin decorative accent lines (`height <= 0.08"`, `width >= 1.5"`) directly under headlines.
   - Consecutive slides with identical quantized layout signatures (unless linked by `p159:morph` or slide-per-step).
   - Vague 1–3 word topic-only headlines or heavy bullet walls (`>= 5` bullets or `>= 90` body words on canvas).
   - Non-ASCII typographic dashes in code blocks (require ASCII hyphens `-`).
6. **Motion & Media Integrity:**
   - Verify `!!`-prefixed Morph shapes match container types (`p:sp` vs `p:pic`) across consecutive slides and warn if a `!!` pair lacks `p159:morph`.
   - Verify every slide contains structured Speaker Notes (`notesSlide`).
   - Verify embedded video shapes reference an image poster frame.
