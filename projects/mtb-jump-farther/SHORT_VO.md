# Short: "Stop yanking your bars" (0:32, 9:16)

`output/short_stop_yanking.mp4`, built by `src/short.py`, taken from the takeoff section of the long form (2:27–2:58).

## Why this section
A Short has to make sense without the rest of the video. Ranked spans from the long form:

| # | Span | Length | First line in the long form | Why it does or doesn't stand alone |
|---|---|---|---|---|
| **1** | **2:27–2:58 Takeoff** | 31 s | "At the lip, your pop comes from your legs, not your arms." | **Built.** Myth → your on-camera line → why it loops you out → the fix → payoff. Has your real face and voice. |
| 2 | 1:54–2:27 Preload | 33 s | "Now the part that actually adds distance: preload." | Strong (the crouch analogy plus too early / too late), but needs a new first line, and the footage has no clear compression shot yet (P01, P03 in the shot list). |
| 3 | 0:52–1:27 Approach speed | 35 s | "Speed decides your distance more than anything else." | Good claim, but the proof is the run ladder (S02), which hasn't been filmed yet. |
| 4 | 3:52–4:38 Four mistakes | 46 s | "Casing. You came up short…" | Listicle that holds attention, but it ends on a soft line and has no mistake footage yet. |
| 5 | 0:08–0:20 + 4:38 Hook + recap | ~30 s | "Want to jump farther?" | Works as a teaser, but it's a summary, so there's no turn in it. |

## New first line
The long form's line ("At the lip, your pop comes from…") assumes you've just been told about the lip.
- **Used:** "Stop yanking your bars to jump."
- Alt: "If your bike keeps looping out, this is why."
- Alt: "Your pop doesn't come from your arms."

**On-screen text, first 2 s** (different words from the spoken line): **WHY YOU / LOOP OUT**

**Loop:** the last line, "And it all starts with one thing:", runs straight back into "Stop yanking your bars to jump." The end is a POV run-in, so the loop lands on the takeoff.

**Vertical framing:** the 4K side cams are cropped to 9:16 and follow you (same tracks as the long form), so nothing important is lost. The on-camera clip is 720p cropped to vertical, so it's a little soft, with a punch-in on "That's not what you're supposed to do." The rest are your vertical phone clips at full frame.

## Voice-over: read each line so it starts at its time
Your on-camera line plays as is, so don't read over it. Captions already show these words; they get re-timed to your actual read.

| Starts | Window | Line | On screen |
|---|---|---|---|
| 0:00.2 | 1.9 s | Stop yanking your bars to jump. | WHY YOU LOOP OUT · J1 takeoff slow-mo |
| 0:02.5 | 4.2 s | Your pop comes from your legs, not your arms. | ✓ LEGS ✗ ARMS card |
| 0:06.9 | 5.0 s | *(your on-camera clip: "Most of them, they move back and yank with their arms. That's not what you're supposed to do.")* | Punch-in on the second sentence |
| 0:12.0 | 0.7 s | *(rewind)* | |
| 0:12.8 | 5.1 s | Yanking the bars pulls your weight back and lifts the front. That's how riders loop out. | YANK → WEIGHT BACK → LOOP OUT |
| 0:18.3 | 6.0 s | Instead, drive through your feet and let your hips rise. Your arms just follow the bike up. | Freeze frame, DRIVE THROUGH YOUR FEET |
| 0:24.8 | 4.5 s | Do it right and both wheels leave together. The bike stays level. | ✓ SAME ARC ✓ BIKE STAYS LEVEL |
| 0:29.8 | 2.0 s | And it all starts with one thing: | POV run-in → loops to the start |

**After recording** (one take, starting at 0:00 of the Short; you can talk over the on-camera part or leave it silent):
```bash
cd projects/mtb-jump-farther/src
python3 align_vo.py my_short_vo.wav --out vo_words.json
# put your on-camera words back in (they're the 'on-camera' entries in short_words.json), then:
python3 short.py ../../../output/short_stop_yanking.mp4 --vo my_short_vo.wav --words vo_words.json
```

## Copy
```
Title: Why you loop out on jumps (stop yanking your bars)

Description:
Your pop comes from your legs, not your arms. Yank the bars and your weight goes back, the front lifts, and you loop out. Drive through your feet instead and let the bike come up with you.
Full "how to jump farther" video on the channel.
#mtb #mountainbike #mtbjumps #pumptrack #shorts

Pinned comment: What jump are you working on right now?

Music: Mixkit (Mixkit Stock Music Free License)
```
