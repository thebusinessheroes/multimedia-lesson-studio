---
name: live-recording-delivery
description: >-
  Configure PowerPoint Presenter View shortcuts (Win/macOS), Zoom/Teams/Meet
  code-safe sharing, OBS Studio v30.2+ Virtual Camera and 60 FPS Hybrid MP4
  4-track audio isolation, and FERPA evergreen reuse. Use for live teaching or
  recording rigs. Don't use for .pptx authoring or QA.
---

# Live Teaching Delivery, OBS Studio Hub & FERPA Production

Delivering an AI-compiled multimedia `.pptx` deck like a real teacher requires three synchronized systems: **keyboard-driven Presenter View fluency**, **text-preserving conferencing transmission**, and **zero-conflict OBS Studio 60 FPS multi-track recording** with built-in FERPA privacy separation.

For complete Windows/macOS shortcut tables, platform-specific audio quirks, StreamUP chapter exports, and legal checklists, read [Presenter, OBS & FERPA Runbook](./references/presenter-obs-ferpa-runbook.md).

## 1. Pre-Class Live Teaching Setup

### Presenter View Cockpit
- **Dual-Screen:** `Slide Show > Use Presenter View`, press `F5` (private speaker notes + pacing timer + upcoming build on laptop; clean Slide Show canvas on second monitor).
- **Single-Screen Laptop (CRITICAL):** Do **NOT** use standard `F5` full-screen share. Launch separate resizable Presenter View and Slide Show windows with **`Alt+F5`** (or `Alt+Shift+F5`) on Windows or **`Option+Return`** on macOS, then Window Share **only** the clean Slide Show window.
- **Digital Inking Nuance:** PowerPoint's native pen (`Ctrl+P` / `Cmd+P`) renders inside the Slide Show window and transmits cleanly over Window Share. Third-party OS overlay tools (e.g., SHARA `Ctrl+Space`) draw on an OS overlay excluded from Window Share and require sharing the entire monitor.

### Essential Live Keyboard Fluency (Quick Card)
- **Digital Pen / Laser:** `Ctrl+P` / `Ctrl+L` (Win) | `Cmd+P` / `Cmd+L` (macOS)
- **Highlighter / Arrow / Erase Ink:** `Ctrl+I` (Win; note `Cmd+I` hides cursor on macOS!) | `Ctrl+A` / `Cmd+A` | `E`
- **Toggle Ink Visibility:** `Ctrl+M` / `Cmd+M`
- **Black Screen (debate) / Whiteboard (re-teach):** `B` (or `.`) / `W` (or `,`)
- **Non-Linear Slide Jump:** `[Slide #]` + `Enter`
- **Cameo Camera Switch:** `Alt+X` (M365 Win) | Camera Format toolbar (macOS)
- **Video Play/Pause, Bookmark Seek & ±0.25s Frame Step (Win):** `Alt+P` / `Alt+End` / `Alt+Shift+Left|Right`

### Conferencing Platform Transmission Rules (Prevent Blurry Code!)
- **Zoom:** Window Share the Slide Show window -> enable **Share sound** (`Stereo high-fidelity`) -> **KEEP "Optimize for video clip" UNCHECKED** during static slides and code! (Leaving it checked aggressively blurs static code text and adds a green border; toggle ON strictly for full-screen motion clips and uncheck immediately after.) If presenting slides via **OBS Virtual Camera** instead of Window Share, enable HD + Original Ratio and click **Spotlight for Everyone** so students do not receive a downscaled gallery tile.
- **Microsoft Teams:** Present via **Share > PowerPoint Live** (vector streaming at low bandwidth, unified notes + chat via `Ctrl+Shift+X`, inherits Teams camera background into Cameo). **Lock private attendee navigation** during POE prediction slides (or use Window Share when strict reveal gating is mandatory).
- **Google Meet:** Presenting a **Chrome Tab** (PowerPoint for Web) delivers crisp 1080p @ 30 FPS with automatic tab audio and up to 10 co-presenters. If presenting desktop PowerPoint via Window/Entire Screen for frame-stepping shortcuts, system audio requires **Chrome 142+ on Win 11 / macOS 14.2+**, defaults to OFF on every share, and is unavailable when adaptive merged audio is active.

## 2. OBS Studio (v30.2+) Zero-Conflict 60 FPS Multi-Track Hub

Never rely solely on Zoom/Teams/Meet cloud recordings (low FPS, irreversibly mixed audio, student PII baked in) or PowerPoint's built-in Record Slide Show alongside Zoom (causes Windows webcam lock contention). Configure OBS once:

1. **Split Physical Webcam via OBS Virtual Camera:**
   - Add physical camera as `Video Capture Device` -> click gear beside **Start Virtual Camera** -> set output to that camera source/scene -> start Virtual Camera.
   - Select **OBS Virtual Camera** inside BOTH PowerPoint Cameo (`Alt+X`) and Zoom/Teams/Meet (zero hardware lockups).
2. **Capture Clean Slide Show at 60 FPS in Hybrid MP4:**
   - Add `Window Capture` / `macOS Screen Capture` targeting **only** the clean PowerPoint Slide Show window at `1920×1080` or `4K 60 FPS` (unassign the capture source's own audio so PowerPoint audio is not duplicated). Load [obs_slideshow_reconnect.lua](./scripts/obs_slideshow_reconnect.lua) in `Tools > Scripts` so OBS auto-reconnects PowerPoint's changing macOS window ID at Recording Start without continuous window-polling lag.
   - `Settings > Output > Recording (Advanced)` -> **Hybrid MP4** (OBS 30.2+/33+, crash-resilient; Apple VT H.264 on macOS or NVENC/x264; or MKV + lossless remux). Minimize OBS while teaching to cut preview rendering lag while keeping recording and Virtual Camera active.
3. **Tag Modules Live with Chapter Markers:**
   - Bind a physical hotkey (e.g., `F9` / `Fn+F9` on Mac) for **Add Chapter Marker** (or install `StreamUP Chapter Marker Manager` dock) and tap at every assertion/POE/Q&A boundary. On macOS, enable **Input Monitoring** for OBS and restart OBS so physical background hotkeys fire while PowerPoint is focused; always stop recording cleanly so markers finalize.
4. **Isolate Four Audio Tracks (Disable Global Desktop Audio + Wear Headphones!):**
   - Disable global `Desktop Audio` in `Settings > Audio` and **wear headphones/earbuds** during live class so meeting speakers cannot acoustically bleed student voices into Track 2. Add per-app sources (`Application Audio Capture` on Win 10 v2004+/11; `macOS Audio Capture` on macOS 13+ / OBS 30+):
     - **Track 1:** Full Cohort Mix (`Instructor Mic` + `Slide/Browser Media` + `Meeting Student Audio`)
     - **Track 2:** Clean `Instructor Mic` only (for AI cleanup & accurate transcription)
     - **Track 3:** Clean `PowerPoint / Browser Sandbox Audio` only
     - **Track 4:** Clean `Zoom / Teams / Meet Student Audio` only (muted for evergreen reuse!)

## 3. FERPA Compliance & Single-Take Evergreen Reuse

- **Legal Boundary (20 U.S.C. § 1232g; 34 C.F.R. § 99.3 & § 99.33(a)):** An instructor-only recording is **not** a student education record. Any identifiable student **voice**, webcam, display name, or presentation **is** protected. **Blurring faces/names alone does NOT satisfy FERPA if a student's voice remains identifiable.**
- **Live Habits:** Set `Participant Video to Off` by default; wear headphones; practice **verbal de-identification** (never say student names aloud when reading chat waterfalls/polls); cluster open-mic Q&A into chapter-marked blocks.
- **Single-Take Dual Publishing:**
  1. **Enrolled Cohort Replay (Immediate):** Upload raw Hybrid MP4 (playing **Track 1**) strictly inside an institutionally governed 2FA LMS (Canvas + Panopto/Kaltura or institutional Google Shared Drive) — never an unrestricted link or public YouTube.
  2. **FERPA-Safe Evergreen Lesson (Next Semester / Public):** Run the bundled 1-command exporter (Bash 3.2+ safe, lossless 60 FPS video copy, retains chapters, drops Tracks 1 & 4):
     ```bash
     bash scripts/post_export_evergreen.sh raw_obs_hybrid.mp4 --trim-end HH:MM:SS -o lesson_evergreen.mp4
     ```
     *(Stream-copy trimming snaps to keyframes; for frame-exact Q&A edits, drop into your NLE, mute Tracks 1 & 4, retain Tracks 2 + 3, and review Track 2 for any spoken student PII.)*
