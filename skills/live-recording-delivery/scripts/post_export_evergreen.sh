#!/usr/bin/env bash
# Single-Take OBS Hybrid MP4 -> Privacy-Safe Evergreen Master Exporter
# Tested on macOS Bash 3.2+ and Linux Bash 4+ with ffmpeg/ffprobe.
#
# Expected OBS 4-Track Layout (Settings > Output > Recording > Hybrid MP4):
#   Audio stream 0 (Track 1): Full Cohort Mix (Mic + Slide Media + Meeting Students) -> Cohort LMS
#   Audio stream 1 (Track 2): Clean Instructor Mic Only
#   Audio stream 2 (Track 3): Clean PowerPoint / Slide Media Only
#   Audio stream 3 (Track 4): Meeting Student Voices Only (DROPPED here!)
#
# Usage:
#   ./post_export_evergreen.sh input_obs_hybrid.mp4
#   ./post_export_evergreen.sh input_obs_hybrid.mp4 --trim-end 00:41:30
#   ./post_export_evergreen.sh input_obs_hybrid.mp4 --trim-start 00:00:12 --trim-end 00:41:30 -o lesson_evergreen.mp4

set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <obs_hybrid.mp4> [--trim-start HH:MM:SS] [--trim-end HH:MM:SS] [-o output.mp4]" >&2
  exit 2
fi

INPUT="$1"
shift

TRIM_START=""
TRIM_END=""
OUTPUT=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --trim-start) TRIM_START="$2"; shift 2 ;;
    --trim-end)   TRIM_END="$2"; shift 2 ;;
    -o|--output)  OUTPUT="$2"; shift 2 ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
done

if [[ ! -f "$INPUT" ]]; then
  echo "Error: input file not found: $INPUT" >&2
  exit 2
fi

if [[ -z "$OUTPUT" ]]; then
  STEM="${INPUT%.*}"
  OUTPUT="${STEM}_evergreen_clean.mp4"
fi

# Verify input has at least 3 audio streams (Tracks 1, 2, 3)
AUDIO_STREAMS=$(ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$INPUT" | wc -l | tr -d ' ')
if [[ "$AUDIO_STREAMS" -lt 3 ]]; then
  echo "Error: expected OBS multi-track MP4 with >= 3 audio tracks (found $AUDIO_STREAMS)." >&2
  echo "Check OBS Output > Recording > Audio Tracks 1-4 and Advanced Audio Properties." >&2
  exit 3
fi

TRIM_ARGS=()
[[ -n "$TRIM_START" ]] && TRIM_ARGS+=(-ss "$TRIM_START")
[[ -n "$TRIM_END" ]]   && TRIM_ARGS+=(-to "$TRIM_END")

# Note: ${TRIM_ARGS[@]+"${TRIM_ARGS[@]}"} avoids unbound-variable errors on macOS Bash 3.2 with set -u
echo "Exporting privacy-safe evergreen master (keeping Track 2 Instructor Mic + Track 3 Slide Media; dropping Track 1 Mix & Track 4 Student Voices)..."
ffmpeg -y -hide_banner -loglevel warning \
  ${TRIM_ARGS[@]+"${TRIM_ARGS[@]}"} \
  -i "$INPUT" \
  -filter_complex "[0:a:1][0:a:2]amix=inputs=2:duration=longest:dropout_transition=0:normalize=0[evergreen_a]" \
  -map 0:v:0 \
  -map "[evergreen_a]" \
  -map_chapters 0 \
  -c:v copy \
  -c:a aac -b:a 192k \
  -movflags +faststart \
  "$OUTPUT"

echo "Done! Privacy-safe evergreen lesson saved to: $OUTPUT"
echo "Track 1 (Full Cohort Mix) and Track 4 (Student Voices) were completely excluded."
echo "Reminder: stream-copy trimming snaps to keyframes; review audio for any student PII spoken into Track 2."
