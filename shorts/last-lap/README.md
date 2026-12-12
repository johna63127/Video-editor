# "LAP 8/1" — pump track loop Short

An 18-second vertical Short (1080×1920, 30 fps) cut from the 10 Dec pump-track clips. It's built as a
**loop**: the last caption, "…one more", flows back into "ok last lap", and the counter resets to LAP 1/1.

**The joke:** a racing-game style lap counter that keeps counting past the total, **LAP 2/1, LAP 3/1 … LAP 8/1**,
while the captions escalate:

| Lap | Clip | Caption |
|---|---|---|
| 1/1 | rolling in, then the wooden drop | ok last lap |
| 2/1 | rhythm-section jump | ok ACTUAL last lap |
| 3/1 | the drop in 0.5× slow-mo (the beat cuts out, then hits on the landing) | last lap. no more. |
| 4/1 | jump over the rollers | this one doesn't count |
| 5/1 | drop off the deck | my legs have left the chat |
| 6/1 | close fly-by | LAST lap (fr fr) |
| 7/1 | jump, camera follows | ok THAT was the last lap |
| 8/1 | rolling back up | …one more → loops |

## Files (MP4s are gitignored)
- `LastLap_Short_beat.mp4`: ready to post. It has an **original** 120 BPM phonk-style beat synthesized in `src/beat.py`,
  so there's nothing for Content ID to claim. It also has a beep on every lap change, a slow-mo drop, and the natural riding sound. About -15 LUFS.
- `LastLap_Short_for-trending-sound.mp4`: natural sound plus lap beeps only, kept quiet so you can **add a trending sound in the
  YouTube app**. Cuts fall on a 0.5 s grid (120 BPM).

## Adding a trending sound (the legit way)
Don't screen-record a song into the video. Content ID will claim, mute or block it, and a ripped copy doesn't link your Short
to the sound's page, which is where the trend traffic comes from. Do this instead:
1. In the YouTube app, tap **+ → Short**, then pick `LastLap_Short_for-trending-sound.mp4` from your gallery.
2. Tap **Add sound** and open the trending/top picks. Pick a sound with a clear drop.
3. Slide the start point so the drop lands on **0:05 → 0:08** (the slow-mo drop, LAP 3/1). Then set **Volume → Original sound** to about 30%.

## Title options
- every rider has said "last lap" at least 8 times 💀 #mtb #pumptrack #404carvon
- LAP 8/1 #mtb #pumptrack #bikelife #404carvon
- "ok last lap" (it was not the last lap) #mtb #pumptrack #shorts

## Rebuild
`python3 src/segments.py && python3 src/beat.py && python3 src/overlay.py && ./src/mix.sh`
(The paths in the scripts point to the session scratchpad and the uploaded clips. Edit `U`/`R` to rebuild elsewhere.)
