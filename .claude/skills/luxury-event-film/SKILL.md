---
name: luxury-event-film
description: Edit wedding and event footage into a fast, cinematic highlight film - flash-forward opening under a spoken message, tiny title cards, 0.6-second hard cuts that lock to the music, rounded black frame, after-party finish. Use when someone wants a wedding film, event recap, highlight reel or trailer cut from their own clips in this style. Not for talking-head videos or videos that need speech captions.
---

# Luxury event film

Read `references/style.md` first: it holds the measured style and what makes it work.

## Setup

Needs `ffmpeg` and Python 3 with `numpy`, `opencv-python-headless` and `pillow`:
`python3 -m venv .venv && .venv/bin/pip install -r <skill>/requirements.txt`. Run the scripts with that Python. Fonts are included.

## Before you start

You need the footage, the couple's or event's name, the studio name for the credit, music, and ideally recorded speech (vows, toasts, a letter, guest messages). Ask only for what is missing. Use music the person has the right to publish; never lift it from a reference film. If there is no speech, say the opening will be weaker, and let music carry it.

## Work loop

1. **Index**: `catalog.py FOOTAGE -o catalog`, then look at every sheet. Note for each clip its role, best moment (seconds) and quality. For many clips, view the sheets in batches.
2. **Speech**: transcribe it, then choose one 10-14 s message for the opening, one or two warm lines for the middle and a blessing or wish for the last third. Keep each line whole.
3. **Plan**: `plan.py --length 90 --names "A & B" --studio "NAME" --music song.mp3 -o edit.json`. It finds the beat and lays out empty slots with a role each. Under 45 s, write `edit.json` by hand from the same rhythms.
4. **Fill** each slot's `clip` and `in`. Rules:
   - Neighbouring shots change subject or shot size. Never put two similar framings together.
   - Start on movement already under way; leave before it finishes.
   - Prologue slots are flash-forwards: reuse the best later moments. Group each run of 4-frame slots by one idea (decor, dancing, couple).
   - Outside the prologue, use a moment once.
   - `role` is a suggestion. Drop or swap a section the day did not have, and keep the total length.
   - Let one or two emotional shots run 1.8-2.5 s in the last two thirds.
5. **Sound**: add `voices`. Move speech so it starts inside the first half second.
6. **Draft**: `render.py edit.json -o draft.mp4 --draft`, then `check.py edit.json draft.mp4`. Look at a contact sheet of the draft yourself, fix, and repeat.
7. **Final**: `render.py edit.json -o film.mp4`. On 4 cores 1080p takes about twice the film's length, so run long films in the background. Run `check.py` on the final file too.

## edit.json

`{"fps":30, "size":[1920,1080], "music":{"file","in","gain_db"}, "voices":[{"file","in","seconds","at"}], "look":{"frame":true,"grade":true}, "shots":[...]}`
Paths are relative to `edit.json`. `at` is film seconds, `in` is source seconds.

| Shot field | Meaning |
| --- | --- |
| `frames` | length at the film's frame rate |
| `clip`, `in` | source file and start second |
| `speed` | 0.5 is half speed; only smooth if the clip was shot at 50/60 fps or more |
| `push` | slow zoom in percent across the shot: 3 in, -3 out. Use on static clips only |
| `focus` | `[x, y]` 0-1, which part survives a crop. For vertical output set `size` to `[1080,1920]` |
| `fix` | ffmpeg video filter run first on this shot, to correct flat log footage or a color cast before the style's grade |
| `start` | `"whip"` (one smeared frame) or `"dissolve"` (8 frames); leave out for a hard cut |
| `end` | `"fade"` to black. Use before the studio card and the end card |
| `credit` | small vendor name, bottom left |
| `grade` | `false` for footage that is already graded |
| `title`, `text` | a card in place of a clip: `studio`, `names` or `end` |
| `black` | `true` for a plain black beat |

## Do not

Add speech captions, big or animated titles, stickers, 3D, glitch or light-leak packs, speed ramps, or more than two or three transitions that are not hard cuts. The style is quick cutting of calm footage.
