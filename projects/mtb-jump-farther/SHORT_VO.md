# Short: "Stop yanking your bars" (0:27, 9:16)

`output/short_stop_yanking.mp4`, built by `src/short.py`, taken from the takeoff section of the long form (2:27–2:58).

**Look (v11: less template, still classic Shorts):** no emoji anywhere, markers are plain hand-drawn circles/arrows (green = do this, red = not this) with no labels, only 7 yellow caption words, the talking clip is the real footage (no AI upscale) with the voice cleaned. Earlier: hook in the white in-app text box, bold 2–3 word captions
that pop on, marker circles and arrows drawn on freeze frames (legs ✅ / not arms ❌, the front wheel coming up,
push and hips up, a dashed level line), a 💀 pop on "loop out". The color is the footage as shot (the old warm grade
made your skin red). Everything plays at real speed: all the clips are 30 fps, so half-speed slow-mo only had 15 real frames a second and looked choppy. The hook is a jump (`HIP`) that isn't reused later, so the opening never seems to rewind. The dark checklist cards are gone.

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

**On-screen text, first 2.4 s** (white box, different words from the spoken line): *why you keep looping out*

**Loop:** the last line, "And it all starts with one thing:", runs straight back into "Stop yanking your bars to jump." The end is a POV run-in, so the loop lands on the takeoff.

**Vertical framing:** the 4K side cams are cropped to 9:16 and follow you (same tracks as the long form), so nothing important is lost. The on-camera clip is 720p, so the vertical crop is already upscaled ~2.7x. It's denoised and sharpened, the exposure is lifted a touch for the overcast light, and the punch-in on "That's not what you're supposed to do." is only 8% so your face stays sharp (the old 25% punch-in turned it to mush). The rest are your vertical phone clips at full frame.

**On-camera audio and skin:** the phone mic caught mostly wind rumble and hiss. EQ alone made the wind louder along with you, so the voice now goes through DPDFNet, a speech-cleanup model (`src/clean_voice.py`). It removes the wind and hiss and keeps the consonants, with a light EQ after. The music drops almost out while you talk. Cold cheeks read pink-red on camera (hue ~10°), so the red tones on that clip only are shifted to a natural peach (~21°). The picture is AI-upscaled (`src/make_stand_sr.py`), mixed with a plain upscale so skin doesn't look waxy. Re-filming this line closer to the phone and out of the wind would still beat any cleanup.

## Voice-over: read each line so it starts at its time
Say it like you'd say it to a friend at the park; change words if they sound wrong in your mouth (if a marker's
word changes, edit that word in `short.py`). Your on-camera line plays as is, so don't read over it.

| Starts | Window | Line | On screen |
|---|---|---|---|
| 0:00.1 | 2.2 s | Stop yanking your bars to jump. Seriously. | white box hook · jump at real speed |
| 0:02.5 | 2.8 s | Your pop comes from your legs, not your arms. | freeze: green circle on *legs*, red circle on *arms* |
| 0:05.4 | 5.0 s | *(your on-camera clip: "Most of them, they move back and yank with their arms. That's not what you're supposed to do.")* | gentle punch-in on the second sentence, then straight into the next line (no rewind) |
| 0:10.6 | 4.6 s | Yank the bars and your weight goes back, the front comes up, and you loop out. | freeze: red circle + arrow on the front wheel on *goes back* |
| 0:15.6 | 5.0 s | Push through your feet instead and let your hips come up. Your arms just follow. | freeze: green arrow down at the pedals on *feet*, green arrow up on *hips* |
| 0:21.0 | 3.0 s | Do that and the whole bike leaves the lip level. | freeze: dashed line through both axles on *bike* |
| 0:24.9 | 2.0 s | And it all starts with one thing: | POV run-in → loops to the start |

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
