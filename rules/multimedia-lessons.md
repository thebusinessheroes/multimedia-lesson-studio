---
trigger: model_decision
description: Guardrails for creating, compiling, animating, QA-checking, or preparing live-recorded multimedia PowerPoint lessons (python-pptx, PptxGenJS, Open XML SDK, CTML/Assertion-Evidence, OBS/FERPA).
---

# Multimedia Lesson Studio Guardrails

When building or preparing multimedia teaching decks and live-recorded online coding lessons, follow these non-negotiable standards and load the matching skill from `multimedia-lesson-studio`:

1. **Compile editable vector code, never full-slide raster images.** Generate slides programmatically (`python-pptx`, `PptxGenJS`, or `.NET Open XML SDK / Clippit`) with native editable text, native charts, SVG/vector diagrams, and explicit video poster frames. Never bake slide copy into AI-generated full-slide images.
2. **Apply CTML + Assertion-Evidence pedagogy.** Every content slide needs a single complete-sentence verifiable assertion headline paired with visual evidence—never vague topic titles or wall-of-text bullet lists. Place full-sentence spoken narration, live pen (`Ctrl+P`) cues, and active-learning prompts (POE, Peer Instruction, Chat Waterfall) exclusively in structured speaker notes.
3. **Eliminate transient motion.** Every OOXML Morph transition (`p159:morph` via `!!`-prefixed matching shape names) and intra-slide `<p:timing>` animation MUST be discrete and instructor-paced (`advClick="1"`, `clickEffect`)—never auto-playing continuous motion.
4. **Enforce the Two-Tier Visual QA Gate before delivery.** Before handing back any `.pptx`:
   - **Tier 1:** Run the bundled `lint_pptx.py` static geometry/style/contrast linter and fix every violation.
   - **Tier 2:** Convert via headless LibreOffice (`soffice`) + Poppler (`pdftoppm -jpeg -r 150`), assemble contact sheets, and inspect rendered frames visually until zero text cutoffs, overlaps, or contrast defects remain. Always remind the instructor to do a final desktop PowerPoint Slide Show check for fonts, Morph curves, `<p:timing>`, and video triggers.
5. **Skill Routing:**
   - Curriculum, Assertion-Evidence, CTML, Cameo choreography, POE/Peer Instruction -> `lesson-deck-architect`
   - `python-pptx` / `PptxGenJS` / Open XML SDK slide compilation, `/browser` MP4 capture, Codex modular patterns -> `pptx-slide-as-code`
   - `!!` Morph XML injection, `<p:timing>` animations, slide-per-step builds, Tier 1/2 QA scripts -> `ooxml-motion-and-qa`
   - Presenter View shortcuts, Zoom/Teams/Meet settings, OBS v30.2+ 4-track Hybrid MP4, FERPA evergreen reuse -> `live-recording-delivery`
