# Presenter View, Conferencing, OBS Multi-Track, and FERPA Runbook

## 1. Complete PowerPoint Presenter View Keyboard Matrix

| Live Teaching Action | Windows Shortcut | macOS Shortcut | Pedagogical & Delivery Application |
| :--- | :--- | :--- | :--- |
| **Single-Screen Presenter View** | `Alt+F5` (or `Alt+Shift+F5`) | `Option+Return` | Run private speaker notes alongside a clean window-shared Slide Show on one laptop screen. |
| **Digital Pen / Laser Pointer** | `Ctrl+P` / `Ctrl+L` | `Cmd+P` / `Cmd+L` | Draw live over code diffs/diagrams (`Ctrl+P`) or guide gaze (`Ctrl+L`). |
| **Highlighter / Pointer Hide Note** | `Ctrl+I` (Highlighter) | `Cmd+I` (**Hides pointer**; use toolbar for Highlighter) | Highlight key code tokens on Windows; avoid `Cmd+I` on macOS if you want highlighter. |
| **Restore Arrow / Erase Slide Ink** | `Ctrl+A` / `E` (or `Ctrl+E`) | `Cmd+A` / `E` (or `Ctrl+E`) | Return from pen to clickable cursor (`Ctrl+A`) or wipe ink clean (`E`). |
| **Toggle Ink Markup Visibility** | `Ctrl+M` | `Cmd+M` | Temporarily hide and restore hand-drawn annotations during comparisons. |
| **Black Screen / Whiteboard Toggle** | `B` (or `.`) / `W` (or `,`) | `B` (or `.`) / `W` (or `,`) | Redirect 100% attention to human dialogue (`B`) or open instant blank chalkboard (`W`) when Peer Instruction < 35%. |
| **Non-Linear Slide Jump** | `[Slide #]` + `Enter` | `[Slide #]` + `Enter` | Jump invisibly to backup deep-dive or student-voted slides. |
| **Switch Cameo Camera Source** | `Alt+X` (M365) | *(Camera Format / Toolbar)* | Toggle live between face webcam, overhead sketch camera, or OBS Virtual Camera. |
| **Play/Pause & Bookmark Seek** | `Alt+P` / `Alt+End` | *(Toolbar / Click)* | Control embedded runtime MP4s and jump directly to OOXML media bookmarks. |
| **Quarter-Second Video Frame-Step** | `Alt+Shift+Left` / `Right` | *(Toolbar / Scrub)* | Step ±0.25 s (and pause) through rapid terminal logs or UI state transitions. |

## 2. Live Active-Delivery Choreography Checklist

- **POE Code Audits:** Present AI prompt + diff -> silent prediction + rationale -> play embedded MP4 or click Morph trace -> synthesize edge case.
- **Peer Instruction (Crouch & Mazur):** `< 35%` -> press `W` & re-teach; `35%–70%` -> 2–4 min peer debate + re-poll; `> 70%` -> confirm & advance.
- **Live Agent Coding in Antigravity:** Enable **Voice Mode** to speak prompts aloud to both class and agent (destructive commands still require manual click); display structured outputs via MCP Apps; always keep a pre-embedded MP4 fallback slide in case live inference lags.

## 3. Conferencing Client Configuration Details

### Microsoft Teams
- Use **Share > PowerPoint Live** (available for authenticated meetings; unsupported for anonymous presenters or Teams Live Events).
- Toggle Presenter View with `Ctrl+Shift+X`.
- **Lock private slide navigation** (eye icon in presenter bar) before POE slides so learners cannot peek ahead at observation slides; fall back to Window Share if strict gating is critical.

### Zoom
- **Share Screen -> Window -> PowerPoint Slide Show window**.
- Check **Share sound** and select **Stereo (high-fidelity)** from the dropdown arrow when playing demo audio.
- **UNCHECK "Optimize for video clip"** while teaching slides and code (prevents severe text downsampling/blur and green screen border). Check it only during full-screen motion playback and uncheck immediately after.
- Backup cloud recording safety settings (if enabled): enable `Record active speaker with shared screen`, `Recording Disclaimer`, and `Multiple audio notifications`; **disable** `Record gallery view` and `Display participants' names`.

### Google Meet
- **Chrome Tab** (PowerPoint for Web): streams up to 1080p @ 30 FPS, crops browser chrome/bookmarks, supports up to 10 co-presenters, shares tab audio automatically.
- **Window / Entire Screen** (Desktop PowerPoint): system/device audio sharing requires Google Chrome 142+ on Windows 11 or macOS 14.2+, starts **OFF by default** on every share (toggle manually), and is unavailable when adaptive merged audio is active.

## 4. OBS Studio (v30.2+) Routing Architecture

```text
[Physical Webcam] ──► OBS Video Capture ──► OBS Virtual Camera ──► PowerPoint Cameo + Zoom/Teams/Meet
[PowerPoint Show] ──► Window Capture ─────► 60 FPS Hybrid MP4 + Chapter Markers
[Instructor Mic]  ──► Mic Source ─────────► Track 1 (Mix) + Track 2 (Clean Voice)
[PPT / Browser]   ──► App Audio Capture ──► Track 1 (Mix) + Track 3 (Clean Media)
[Zoom/Teams/Meet] ──► App Audio Capture ──► Track 1 (Mix) + Track 4 (Student Voices - Mute for Reuse)
```

### Chapter Markers, macOS OBS 33+ Field Hardening & NLE Export
- Bind a physical key (`F9` / `Fn+F9` on Mac keyboards with media keys) to `Add Chapter Marker` in `OBS Settings > Hotkeys` or install **StreamUP Chapter Marker Manager**.
- **macOS Background Hotkey Permission:** Enable **System Settings > Privacy & Security > Input Monitoring** for OBS and restart OBS so physical `F9` presses write chapter markers even while PowerPoint is the active foreground window. Always stop recording cleanly so Hybrid MP4 finalizes chapter atoms.
- **Zero-Lag Slideshow Reconnection:** PowerPoint assigns a fresh macOS window ID every time Slide Show starts. Load `scripts/obs_slideshow_reconnect.lua` (`Tools > Scripts`) to reconnect automatically on `OBS_FRONTEND_EVENT_RECORDING_STARTING` without continuous window-enumeration polling loops. Minimize the OBS window during class to minimize preview rendering lag (~1% vs. elevated frame lag under active UI rendering), and unassign the slideshow window capture's own audio track to avoid duplicating PowerPoint audio.
- **Acoustic Bleed Prevention:** Wear headphones/earbuds during live Zoom/Teams/Meet sessions so student audio playing from laptop speakers does not bleed acoustically into Track 2 (Instructor Mic).
- **1-Command Evergreen Export (`scripts/post_export_evergreen.sh`):** Uses macOS Bash 3.2-safe array expansion (`${TRIM_ARGS[@]+"${TRIM_ARGS[@]}"}`), lossless `-c:v copy`, mixes Tracks 2 + 3 (`amix=normalize=0`), drops Tracks 1 & 4, and retains chapter markers. Note: stream-copy trimming snaps to keyframes (~2s intervals); for frame-exact cuts in DaVinci Resolve, import the color-coded **EDL** from StreamUP (since Resolve parses native Hybrid MP4 chapters inconsistently), or XML for Premiere/Final Cut.

## 5. FERPA Single-Take Privacy Checklist

- [ ] Default meeting setting: `Participant Video to Off` (never compel webcam use).
- [ ] Verbal de-identification enforced during instruction (*"A great question in chat asks why `p159:morph` fell back to fade..."* — never state a student's name).
- [ ] Open-mic Q&A clustered into chapter-marked blocks (or recording paused during open Q&A).
- [ ] Raw Hybrid MP4 (**Track 1**) uploaded **strictly** to institutionally governed 2FA LMS (Canvas + Panopto/Kaltura or institutional Shared Drive) restricted to the same enrolled section.
- [ ] Evergreen reuse export: mute **Track 1** and **Track 4 (Student Voices)**, retain **Track 2 (Instructor Mic)** + **Track 3 (Slide Media)** + 60 FPS video, trim chapter-marked Q&A gaps, verify zero identifiable student faces, names, or voices remain.
