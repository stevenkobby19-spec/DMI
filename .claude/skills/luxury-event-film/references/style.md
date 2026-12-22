# Measured style

Source: one reel, a 2:54 Nigerian white-wedding film by Civilized Visuals (instagram.com/reel/Dg9YaK3zNek), 1276x718, 30 fps. One film is a small sample: treat numbers as this film's habits, not laws. "Measured" came from the file; "seen" is a judgement from looking at three frames of every shot.

## Cuts and pacing (measured)

At least 242 shots; median 0.6 s, mean 0.7 s. A few cuts between dark after-party shots were not detected, so the true count is a little higher.

| Time | Section | Median shot | Notes |
| --- | --- | --- | --- |
| 0-13 s | Prologue | 0.23 s | ~46 shots; runs of 4-frame shots between holds of 0.4-0.7 s |
| 13-15 s | Studio card | | picture fades to black as the card fades up |
| 15-19 s | Place | 0.95 s | city, hotel, shoes and flowers |
| 19-20 s | Names card | | cuts to black, names fade up |
| 20-54 s | Getting ready, couple, arrival | 0.7 s | irregular on purpose |
| 54-64 s | Ceremony | 0.7 s | |
| 64-85 s | Party portraits, speech | 1.0 s | the breather |
| 85-120 s | Venue, reception, dance | 0.6 s | on the beat |
| 120-159 s | Tribute, cake, family, second outfit | 0.67 s | one 2.1 s and one 2.5 s hold |
| 159.4 s | Black, 8 frames | | then the light turns to club colour |
| 160-172 s | After-party | ~0.6 s | handheld, flashing light |
| 172-174 s | End card | | small logo on black |

**Music:** before 71 s the cuts show no clear lock to a beat; speech and movement lead. After 85 s they follow a grid of about 0.584 s (103 BPM) far better than chance. Most shots last one beat, some two.

## Structure (seen)

- The film opens on a voice wishing the couple well while the whole day flashes past. Many prologue shots return at full length later.
- Order: place, details, bride and groom apart, couple, car, church, wedding party, venue empty, venue full, entrance, dance, family, second outfit, after-party.
- Speech comes in three blocks: 0-37 s, 72-84 s and 120-158 s. Music fills the gaps. Speakers appear for one shot each; the rest plays over pictures.
- Each scene goes wide, then detail, then face or reaction. Guest reactions sit between couple shots.

## Text (measured size, seen style)

- **No captions of the speech.**
- Studio card: small light serif "A FILM BY" and the name in bold sans; about 25% of the width, 18 px high.
- Names card: thin sans capitals, very widely spaced; about 32% of the width. Fades up over roughly 0.35 s, no movement.
- One vendor credit, bold white capitals with a soft shadow, bottom left, for the length of one shot.

## Zooms, animation and transitions

- Movement comes from the camera (gimbal, slider, drone). Typical size change is 3-5% per second, both in and out. No punch-in zooms seen.
- No speed ramps found in 211 shots tested. The footage often looks slowed down, but a finished file cannot prove it.
- Hard cuts almost everywhere. Exceptions seen: a fade into the studio card, a dissolve at 94 s, one blurred frame at 104 s, an 8-frame black at 159 s and a fade to the end card.

## Look

- **Every shot sits in a black frame with rounded corners**: about 11 px inset and 28 px radius on a 718 px high picture. This is the signature.
- Average brightness 83 of 255, saturation 0.38, slightly warm (measured). Soft contrast, olive greens, deep reds, warm skin, dark receptions (seen).
- The grade in `render.py` is matched by eye; the original's ungraded footage is not available to match against. Judge it on skin tones and use `"grade": false` where it hurts.

## Fonts

Mulish, Cinzel, Archivo and Cabin (SIL Open Font License, texts included) stand in for the originals, which could not be identified.
