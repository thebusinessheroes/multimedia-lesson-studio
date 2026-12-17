---
name: lesson-deck-architect
description: >-
  Architect multimedia lessons with Mayer's CTML, Assertion-Evidence slides,
  3-state Cameo choreography, and POE/Peer Instruction outlines (outline.json).
  Use for curriculum planning or slide pedagogy. Don't use for python-pptx code,
  OOXML patching, or OBS/Zoom setup.
---

# Lesson Deck Architect

Design multimedia teaching decks as **cognitive-load-optimized, embodied live instruction** rather than static bullet decks. Every slide blueprint must minimize extraneous load within learners' ~20-second working memory window while maximizing essential and generative processing.

For full empirical benchmarks, Cameo wireframe specs, and active-learning prompt templates, read [CTML & Pedagogy Reference](./references/ctml-and-pedagogy.md).

## 1. Non-Negotiable Slide Design Rules

1. **Assertion-Evidence Structure (Multimedia Principle, d = 1.67):**
   - **Headline:** A single complete-sentence verifiable technical assertion (1–2 lines max, >= 32–36 pt). **Forbid** vague topic labels (e.g., *"MCP Authentication"* or *"Architecture Overview"*).
   - **Body Canvas:** Immediate visual evidence directly supporting the claim — a vector state diagram, trimmed code diff, runtime trace, or native chart. **Forbid** bulleted prose walls.
2. **Modality, Redundancy & Coherence (Coherence d = 0.70):**
   - Pair visual graphics with **spoken narration**; never duplicate full spoken sentences on the slide canvas.
   - Strip decorative stock art, background music, accent lines beneath titles, and boilerplate code imports.
   - Put all full-sentence explanations, narration beats, live pen cues, and active-learning prompts strictly in structured **Speaker Notes**.
3. **Signaling + Spatial & Temporal Contiguity (Signaling d = 0.46):**
   - In AI-generated code snippets, dim surrounding context lines (lower opacity/contrast) and highlight only the mutated/key tokens.
   - Place concise callout badges **directly adjacent** to the referenced expression (Spatial Contiguity) rather than in a separated legend.
   - Sync every reveal/Morph step to the live spoken cue (Temporal Contiguity).
4. **Segmenting & Anti-Transience:**
   - Never specify continuous auto-playing animations (learners with lower spatial working memory lose fleeting states).
   - Require every animation (`clickEffect`) and Morph transition (`advClick="1"`) to be a discrete, instructor-paced click leaving prior structural anchors visible.
5. **Layout Variety Budget:**
   - Vary visual layout structure across consecutive slides (avoid repeating identical multi-column templates back-to-back).

## 2. Three-State PowerPoint Cameo Choreography

Assign every slide in the blueprint one of three intentional instructor-presence states using deterministic `!!instructor_cameo` naming so Morph smoothly animates transitions:

| Cameo State | Layout Geometry | `!!` Object Name | When to Use |
| :--- | :--- | :--- | :--- |
| **1. High Social Presence** | Asymmetric split-column (30/70 or 40/60) with large Cameo frame | `!!instructor_cameo` | Lesson openers, conceptual hooks, Socratic synthesis, module transitions |
| **2. Guided Co-Presence** | Compact corner Cameo badge (Morph-shrunk from State 1) | `!!instructor_cameo` | Architectural diagrams, Predict-Observe-Explain (POE) prompts, Peer Instruction polls |
| **3. Zero-Clutter Embodied Drawing** | Content-only canvas (NO Cameo shape) + live digital pen (`Ctrl+P`) | *(omit)* | High-density code audits, execution traces, diff walkthroughs where live sketching provides human embodiment |

## 3. Interleaving Active-Learning Cycles

Break explanations into short conceptual segments interleaved with structured checks:

- **Predict-Observe-Explain (POE) — Signature AI-Coding Protocol:**
  - *Slide N (Predict):* Show the agent prompt + AI-generated code diff containing a subtle boundary, sandbox, or schema bug. Require learners to commit to a prediction **and explicit rationale**.
  - *Slide N+1 (Observe + Explain):* Trigger an embedded runtime/browser MP4 clip or deterministic Morph trace to make evidence epistemically visible; contrast competing explanations before a transfer check.
- **Peer Instruction (Vote-Discuss-Vote) — Crouch & Mazur (2001) Thresholds:**
  - Include a targeted multiple-choice diagnostic slide with 1–2 min silent individual polling.
  - Embed the decision rule directly in Speaker Notes:
    - `< 35%` correct -> Skip peer debate; press `W` (whiteboard) and re-teach directly.
    - `35%–70%` correct -> Run 2–4 min breakout/paired chat debate, then re-poll.
    - `> 70%` correct -> Briefly confirm reasoning and advance.
- **Chat Waterfall:** Pose an open question, pause silently while everyone types without pressing Enter, then call `"Go"` for simultaneous responses.
- **Summary Zoom Menu:** Optionally include a PowerPoint Summary Zoom landing slide so learners vote on module sequence.

## 4. Required `outline.json` Deliverable Schema

Before writing any slide-generation code (and ideally reviewed via `/plan`), produce a structured `outline.json` containing for every slide:

```json
{
  "deckTitle": "Lesson Title",
  "canvas": "16:9",
  "theme": {
    "primary": "#1E293B",
    "secondary": "#334155",
    "accent": "#0284C7",
    "light": "#F8FAFC",
    "bg": "#FFFFFF"
  },
  "slides": [
    {
      "index": 1,
      "module": "Hook",
      "assertionHeadline": "One complete verifiable sentence claiming the core takeaway.",
      "visualEvidence": "Asymmetric 40/60 opener with architecture preview diagram.",
      "cameoState": "high-social-presence",
      "layoutPattern": "asymmetric-split-40-60",
      "motion": {
        "type": "morph-source",
        "pairedObjects": ["!!instructor_cameo", "!!arch_box_1"]
      },
      "activeProtocol": "none",
      "mediaAsset": null,
      "speakerNotes": {
        "narration": ["Spoken point 1", "Spoken point 2"],
        "penCues": ["Ctrl+P: circle the boundary check on line 14"],
        "activePrompt": "Chat Waterfall: type what fails if timeout=0, wait for Go.",
        "chapterMarker": "Module 1: Core Architecture"
      }
    }
  ]
}
```

## 5. Automated Outline Validation & Handoff

Run the bundled validator before handing `outline.json` off to `pptx-slide-as-code`:
```bash
python3 scripts/validate_outline.py outline.json --strict
```
Verify:
- [ ] Zero vague topic headlines; every content slide has a complete-sentence assertion.
- [ ] Zero bulleted prose walls; visual evidence specified for every slide.
- [ ] Every slide explicitly specifies `cameoState` and `layoutPattern` (no two consecutive identical layouts unless intentional Morph/step-build).
- [ ] Every active-learning checkpoint (POE, Peer Instruction, Chat Waterfall) has explicit speaker-note cues and OBS chapter-marker labels.
