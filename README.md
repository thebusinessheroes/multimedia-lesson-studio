# Multimedia Lesson Studio — AI-Generated PowerPoint & Live Recording OS

Developed by [Business Heroes®](https://thebusinessheroes.com) · Repository: [thebusinessheroes/multimedia-lesson-studio](https://github.com/thebusinessheroes/multimedia-lesson-studio)

Production-grade **Open Agent Skills (`SKILL.md`)** bundle and global Antigravity plugin for **Architecting and Delivering Live-Recorded Multimedia Lessons with AI-Generated PowerPoint Code** — uniting agentic Slide-as-Code compilation, OOXML Morph (`p159:morph`) and `<p:timing>` motion engineering, Mayer's Cognitive Theory of Multimedia Learning (CTML) + Assertion-Evidence pedagogy, Two-Tier Automated Visual QA, and OBS Studio v30.2+ 60 FPS multi-track FERPA-compliant live recording.

## Quick Install

### Via Antigravity CLI
```bash
git clone https://github.com/thebusinessheroes/multimedia-lesson-studio.git
agy plugin validate --strict ./multimedia-lesson-studio
agy plugin install ./multimedia-lesson-studio
```

### Direct Global Plugin Install (macOS / Linux)
```bash
git clone https://github.com/thebusinessheroes/multimedia-lesson-studio.git \
  ~/.gemini/config/plugins/multimedia-lesson-studio
```

Compatible with **Google Antigravity**, **OpenAI Codex / ChatGPT**, **Claude Code / Claude**, **Cursor**, and **GitHub / VS Code** via the Open Agent Skills (`SKILL.md`) standard.

## Architecture Overview

- **Model-Decision Guardrail Rules (`rules/multimedia-lessons.md`)**: Enforces editable vector compilation (forbidding baked full-slide raster images), Assertion-Evidence + CTML cognitive-load rules, anti-transient click-paced motion (`advClick="1"`, `clickEffect`), and the mandatory Two-Tier Visual QA Gate before deck delivery.
- **3 Specialist Subagents (`agents/`)**:
  1. `lesson-pedagogy-architect` — Instructional design grounded in Mayer's CTML (`d = 1.67` Multimedia, `d = 0.70` Coherence, `d = 0.46` Signaling), Assertion-Evidence headlines, 3-state PowerPoint Cameo choreography (`!!instructor_cameo`), POE code audits, Peer Instruction (Crouch & Mazur 35%–70% rule), and Chat Waterfalls.
  2. `slide-code-engineer` — Closed-loop Deck-as-Code compilation (`python-pptx`, `PptxGenJS`, `.NET Open XML SDK / Clippit`), deterministic `!!` OOXML Morph & `<p:timing>` injection, explicit video poster frames, and Two-Tier Visual QA execution.
  3. `live-broadcast-producer` — Single/dual-screen Presenter View cockpit, Windows/macOS keyboard fluency, Zoom/Teams/Meet text-preserving transmission, OBS v30.2+ Virtual Camera + 60 FPS Hybrid MP4 + 4-track audio isolation + chapter markers, and FERPA single-take evergreen reuse.

## 4 Modular Procedural Skills (`skills/`)

Every skill follows progressive disclosure (lean `SKILL.md` with positive + negative triggers, 1-level `references/`, stdlib-only deterministic Python validators/processors in `scripts/`, and benchmark prompts in `evals/evals.json`):

| # | Skill Name | Primary Subagent | Deterministic Scripts |
| :--- | :--- | :--- | :--- |
| 1 | `lesson-deck-architect` | `lesson-pedagogy-architect` | `scripts/validate_outline.py` |
| 2 | `pptx-slide-as-code` | `slide-code-engineer` | *(hands off to `ooxml-motion-and-qa`)* |
| 3 | `ooxml-motion-and-qa` | `slide-code-engineer` | `scripts/lint_pptx.py`, `scripts/inject_ooxml_motion.py`, `scripts/qa_render_contact_sheet.py` |
| 4 | `live-recording-delivery` | `live-broadcast-producer` | `scripts/obs_slideshow_reconnect.lua`, `scripts/post_export_evergreen.sh` |

## End-to-End 5-Stage Production Pipeline

1. **Blueprint (`lesson-deck-architect`)**: Author and validate `outline.json` (`validate_outline.py`) with complete-sentence Assertion headlines, visual evidence specs, 3-state Cameo placement, POE/Peer Instruction checkpoints, and structured speaker notes.
2. **Compile (`pptx-slide-as-code`)**: Generate modular `python-pptx` (`13.333" × 7.5"`) or `PptxGenJS` (`10" × 5.625"`) slide modules with native charts/SVGs, dimmed-context code diffs, explicit MP4 poster frames, `!!` Morph keys, and structured speaker notes.
3. **Animate (`ooxml-motion-and-qa`)**: Post-process `.pptx` with `inject_ooxml_motion.py` to add deterministic Office 2015 `p159:morph` transitions (`advClick="1"` + `<p:fade/>` fallback) and click-paced `<p:timing>` effects (or emit slide-per-step builds).
4. **Two-Tier Visual QA (`ooxml-motion-and-qa`)**: Run `lint_pptx.py` (Tier 1 static geometry, bounds, overlap, font, WCAG contrast, AI-giveaway, and Morph-pair linter) followed by `qa_render_contact_sheet.py` (Tier 2 headless LibreOffice PDF -> Poppler 150 DPI JPEGs -> 4-column contact sheets) and multimodal inspection until zero flaws remain. Finish with a quick desktop PowerPoint Slide Show check.
5. **Deliver & Record (`live-recording-delivery`)**: Teach live via Presenter View (`Alt+F5` / `Option+Return`) + native pen (`Ctrl+P`), keep Zoom's *"Optimize for video clip"* unchecked for code clarity, record 60 FPS Hybrid MP4 with 4 isolated OBS audio tracks + chapter markers, upload Track 1 to authenticated LMS, and mute Tracks 1 & 4 for FERPA-safe evergreen reuse.

## License

MIT License — © 2026 [Business Heroes®](https://thebusinessheroes.com)
