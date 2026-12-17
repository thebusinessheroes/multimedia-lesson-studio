# Slide Engines, Pitfalls, and Agent Workflow Reference

## 1. Programmatic Slide Engine Scorecard

| Generation Engine | Editable Code & Text | Media & Speaker Notes | Native `<p:timing>` API | Deterministic `!!` Morph | Headless Linux / macOS | Layout Fidelity |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`python-pptx`** | Native | Native | Via XML Patch | Via XML Patch | Native | Via Static Linter |
| **`PptxGenJS`** | Native | Native | Via XML Patch | Via XML Patch | Native | Via Static Linter |
| **Open XML SDK .NET / Clippit** | Native | Native | Native | Native | Native | Via Static Linter |
| **Dual COM + OOXML MCP** (`powerpoint_mcp` / `Diapo`) | Native | Native | Windows Only | Native | Windows Only | Native |
| **Image-Baked PPT Skills** *(ANTI-PATTERN)* | Baked Image (uneditable) | Unsupported | Unsupported | Unsupported | Native | Run-Dependent |

## 2. Eleven Production Pitfalls in `python-pptx` (SlideForge Engineering)

1. **No public animation or transition API:** Must use OOXML injection (`lxml` / `inject_ooxml_motion.py`) or slide-per-step disclosure.
2. **Naive XML slide copying breaks `rId`s:** Deep-copying slide XML without remapping media relationships corrupts embedded images/videos.
3. **Default canvas is 4:3 (`10" × 7.5"`):** Must explicitly set `prs.slide_width = Inches(13.333)` and `prs.slide_height = Inches(7.5)` for 16:9 widescreen.
4. **Unconstrained coordinate placement clips right edges:** LLM coordinate errors produce ~12% broken slides without a pre-execution static linter (<1% with linter + retry).
5. **Native charts restricted to 6 basic families:** Compose waterfall latency charts, swimlanes, heatmaps, and architecture cards from grouped native vector rectangles + text runs.
6. **Unembedded fonts silently substitute on playback machines:** Stick to cross-platform PowerPoint-safe stacks (`Aptos`, `Calibri`, `Arial`, `Consolas`, `Courier New`).
7. **`add_picture()` rejects remote HTTPS URLs:** Always download images locally first.
8. **`chart.replace_data()` fails on mismatched series shapes:** Rebuild chart data cleanly when series count changes.
9. **Full XML round-tripping can strip Slide Master media or flatten SmartArt:** Mutate text/fills in place when editing designer templates; never delete and recreate animated shapes.
10. **Non-linear memory growth past 1,000 slides:** Modularize per-lecture decks rather than mega-decks.
11. **No built-in PDF/image renderer:** Requires headless LibreOffice (`soffice`) + Poppler (`pdftoppm`) for Tier 2 pixel inspection.

## 3. Google Antigravity vs. OpenAI Codex Workflow Matrix

| Dimension | Google Antigravity | OpenAI Codex (`codex-rs`) | Lesson Engineering Pattern |
| :--- | :--- | :--- | :--- |
| **Core Runtime & Memory** | Multi-step orchestrator, `/compact`, `AGENTS.md` / `GEMINI.md` | Rust runtime (`gpt-5.3-codex` + `gpt-5.1-codex-mini`), 2-phase SQLite memory (`memory_summary.md`, 5k cap) | Persist course palettes, font stacks, and layout rules across lectures. |
| **Skill Packaging** | `.agents/skills/<name>/SKILL.md` & `~/.gemini/config/plugins/` (24 KB preload cap; 800-line / 46,080-byte read cap) | TOML plugins & `SKILL.md` bundles (`~/.codex/config.toml`, `$skill-installer`, `npx skills add`) | Keep `SKILL.md` lean; offload OOXML & linters to executable `scripts/`. |
| **Parallel Slide Authoring** | Subagents (`invoke_subagent` / `run_workflow`) | `spawn_agent` / `wait_agent` (max depth 1, up to 6 parallel threads) | Fan out per-slide modules in waves of 5–6 slides, then compile. |
| **Sandbox & Execution** | Isolated terminal sandbox | `bwrap` / Seatbelt / `WinSta0`; `js_repl` Node kernel; bans bare `python -e` / `bash -c` | Use `js_repl` or packaged CLI scripts (`build_deck.py`, `deck.py`). |
| **Multimodal & Live Features** | `/browser` Chrome DevTools MCP (MP4 session capture), MCP Apps HTML views, Voice Mode | Built-in `view_image` full-res inspection, `codex exec` CI automation | Use Antigravity for browser MP4 capture & live demos; Codex for CI deck rebuilds. |

## 4. Minimal Safe Boilerplate Patterns

### `python-pptx` Widescreen + Cameo + Poster-Frame Helper
```python
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)

slide = prs.slides.add_slide(prs.slide_layouts[6])  # Blank layout

# Assertion headline (>= 0.5" margins, >= 32pt bold, left-aligned)
tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.45), Inches(12.1), Inches(0.95))
tb.name = "assertion_headline"
tf = tb.text_frame
tf.word_wrap = True
p = tf.paragraphs[0]
p.text = "Static layout linting cuts broken AI-generated slides from 12% to under 1%."
p.font.name = "Aptos"
p.font.size = Pt(32)
p.font.bold = True
p.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

# Cameo placeholder shape (exact !! name for deterministic Morph across slides)
cameo_box = slide.shapes.add_shape(1, Inches(9.2), Inches(1.7), Inches(3.5), Inches(4.8))
cameo_box.name = "!!instructor_cameo"

# Always pass poster_frame_image when embedding MP4
# slide.shapes.add_movie("demo.mp4", Inches(0.6), Inches(1.7), Inches(8.0), Inches(4.5),
#                        poster_frame_image="demo_poster.png", mime_type="video/mp4")

# Structured speaker notes
slide.notes_slide.notes_text_frame.text = (
    "[NARRATION] Walk through the defect-rate drop before revealing the linter rules.\n"
    "[PEN CUES] Ctrl+P: circle the <1% bar.\n"
    "[ACTIVE PROMPT] Chat Waterfall: which geometry bug do you hit most often?\n"
    "[OBS CHAPTER] 02 - Static Linting Gate"
)
```

### `PptxGenJS` Modular Slide Module (`slides/slide_01.js`)
```javascript
// Remember: LAYOUT_16x9 in PptxGenJS is 10.0" x 5.625"!
export function createSlide(pres, theme) {
  const slide = pres.addSlide();
  slide.background = { color: theme.bg };

  slide.addText(
    "Static layout linting cuts broken AI-generated slides from 12% to under 1%.",
    {
      x: 0.5, y: 0.35, w: 9.0, h: 0.75,
      fontFace: "Aptos", fontSize: 24, bold: true,
      color: theme.primary, align: "left", valign: "top",
      objectName: "assertion_headline",
    }
  );

  // Matching !! objectName enables cross-slide p159:morph
  slide.addShape(pres.ShapeType.roundRect, {
    x: 6.8, y: 1.3, w: 2.7, h: 3.6,
    fill: { color: theme.light },
    line: { color: theme.accent, width: 1.5 },
    objectName: "!!instructor_cameo",
  });

  slide.addNotes(
    "[NARRATION] Introduce the closed-loop compilation pipeline.\n" +
    "[PEN CUES] Ctrl+P: underline the linter gate.\n" +
    "[ACTIVE PROMPT] Ask learners to predict what fails without margins.\n" +
    "[OBS CHAPTER] 01 - Deck-as-Code Overview"
  );
}
```
