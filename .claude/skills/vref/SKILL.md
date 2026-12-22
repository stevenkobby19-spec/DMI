---
name: vref
description: Download, transcribe and break down a reference video - shots, pacing, frames, contact sheets, loudness and what is said in each shot. Use when someone gives a video link or file to study, transcribe or copy the style of.
---

# vref

1. Once per machine: `scripts/setup.sh` (about 1.5 GB, a few minutes; run it in the background). Everything goes in `~/.cache/vref`, or `$VREF_HOME`.
2. `scripts/vref URL_OR_FILE [--out DIR] [--lang en] [--threshold 27] [--no-transcript]`. It prints the results folder.
3. Read `report.md`, then look at every `sheet*.jpg`. The numbers say how fast it cuts; only the pictures say why.

Results: `report.md`, `transcript.srt`, `transcript.json`, `shots.json`, `frames/`, `sheet*.jpg`. A downloaded video sits beside them. Run it outside any git repository or pass `--out`, so videos are never committed.

## Limits

- Shot detection misses cuts between similar or very dark shots. On very fast edits treat the count as a minimum, or lower `--threshold`.
- Speech over loud music or a crowd is often transcribed wrongly. Check any quote against the sound before using it.
- Long videos take minutes: run them in the background.
- If the network blocks a site, ask the person to allow it. The video file often comes from a different host than the page, and the error names it. If the site rate-limits or needs a login, ask them for the file.
- Study other people's videos for style. Do not reuse their footage or music.
