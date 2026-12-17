# CTML, Assertion-Evidence, and Active Pedagogy Reference

## Empirical Multimedia Learning Benchmarks (Mayer, 2017)

Working memory processes input through dual, capacity-limited **verbal** and **visuospatial** channels and must actively organize incoming traces within roughly **20 seconds** before decay.

| Principle | Median Effect Size (Cohen's *d*) | Slide-as-Code Enforcement Rule |
| :--- | :--- | :--- |
| **Multimedia Principle** (Words + Graphics vs. Words Alone) | `d = 1.67` (Large; >100% transfer gain in exemplar studies) | Pair one complete-sentence Assertion headline with native diagram, chart, or trimmed code diff. |
| **Coherence Principle** (Exclude Extraneous Visuals, Text & Audio) | `d = 0.70` (Medium-to-large) | Ban decorative stock photos, background audio, title accent lines, boilerplate imports, and prose bullets. |
| **Signaling Principle** (Visual Cues, Arrows & Code Highlights) | `d = 0.46` (Medium) | Dim context code lines, highlight mutated tokens, use adjacent callout badges, and draw live with `Ctrl+P`. |
| **Modality & Redundancy Principles** | High transfer gain | Graphics + live spoken narration beats graphics + narration + redundant on-screen text. Keep prose in `NotesSlide`. |
| **Spatial & Temporal Contiguity** | Eliminates visual split-attention | Place callouts immediately beside code tokens; trigger clicks/Morph simultaneously with spoken explanation. |
| **Segmenting & Anti-Transience** | Protects lower spatial-WM learners | Replace auto-playing continuous animations with click-gated `advClick="1"` Morph and `clickEffect` steps keeping anchors visible. |

## Assertion-Evidence Examples for Technical & AI-Coding Lessons

| Bad Topic Headline (FORBIDDEN) | Good Assertion Headline (REQUIRED) | Paired Visual Evidence |
| :--- | :--- | :--- |
| `OOXML Morph Transitions` | `Prefixing matching shapes with !! makes PowerPoint Morph interpolate cleanly across slides.` | Side-by-side slide wireframes showing `!!focus_highlight` moving from box A to box B. |
| `Python-pptx Limitations` | `Adding a pre-execution static layout linter cuts AI-generated broken slides from ~12% to <1%.` | Native horizontal bar chart comparing unlinted (~12%) vs. 46-rule linted (<1%) defect rates. |
| `Code Audit Demo` | `Mutating text in place preserves <p:timing> links, whereas recreating shapes orphans spid targets.` | Dimmed Python snippet highlighting `.text_frame.text = ...` (green) vs. `remove + add_shape` (red crossed). |

## Three-State Cameo Spatial Layouts (16:9 Canvas)

### State 1: High Social Presence (Asymmetric Split-Column)
- **30/70 or 40/60 split:** Right or left column holds a large rounded-rectangle or circular PowerPoint Cameo placeholder named `!!instructor_cameo`.
- **Use for:** Welcome hooks, framing questions, conceptual synthesis, transition anchors.

### State 2: Guided Co-Presence (Compact Corner Badge)
- **Morph transition:** Keep exact `!!instructor_cameo` object name and container type so `p159:morph` smoothly shrinks the live webcam into a bottom-right or top-right unobtrusive badge (~1.6"–2.0" on 13.33"×7.5" canvas, >= 0.5" margin).
- **Use for:** System architecture walkthroughs, POE prediction prompts, Peer Instruction polls.

### State 3: Zero-Clutter Embodied Drawing (Content-Only)
- **Omit `!!instructor_cameo`** completely so dense code diffs or execution traces get 100% of the visual field.
- **Embodiment via Drawing (Fiorella & Mayer, 2015):** Live hand-drawn arrows, underlined edge cases, and variable traces via PowerPoint Digital Pen (`Ctrl+P` / `Cmd+P`) deliver human social agency without talking-head split-attention.

## Active-Learning Protocol Templates

### 1. Predict-Observe-Explain (POE) Sequence
1. **Predict Slide:** Present the AI prompt + generated diff (e.g., subtle off-by-one, sandbox rule, or schema edge case). Ask: *"What happens on input X, and WHY?"* Collect written predictions via Chat Waterfall or poll before running.
2. **Observe Slide:** Play embedded runtime/browser MP4 (with explicit poster frame and `Alt+Shift+Left/Right` quarter-second stepping) OR advance deterministic Morph execution pointer.
3. **Explain Slide / Discussion:** Contrast the most common wrong mental model against the actual runtime trace; press `B` (black screen) for open synthesis, then present a brief transfer variation.

### 2. Peer Instruction (Crouch & Mazur, 2001) Decision Matrix
| Initial Individual Poll Accuracy | Classification | Live Instructor Action |
| :--- | :--- | :--- |
| **0% – 35% Correct** | Too Difficult | Skip peer debate (minimal gain); press `W` for blank whiteboard and re-teach core mechanism directly. |
| **35% – 70% Correct** | Optimal Peer Instruction Zone | Launch 2–4 min breakout rooms or paired chat debate (*"Convince your partner"*), then re-poll and debrief. |
| **70% – 100% Correct** | Mastery Achieved | Briefly confirm the underlying reasoning and advance immediately. |

### 3. Chat Waterfall Script (for Speaker Notes)
> "Type your 1-sentence answer in chat — DO NOT press Enter yet. [Wait 20–30 s silently.] Ready... 3, 2, 1, GO!"
> **FERPA habit:** Synthesize themes verbally without reading student names aloud (*"Several answers point out..."*).
