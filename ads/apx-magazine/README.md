# APX BIKE — "Trail Journal" (v3, magazine style)

19-second vertical ad (1080×1920, 60 fps) for the **Trail Flat Fix Kit — $41.99** (apxbike.com).
It's laid out like an editorial magazine spread: paper stock, serif headlines, hairline rules,
numbered sections (01 The Problem → 02 The Kit → 03 The Price → 04 Where), masked line
reveals, and products that glide between layouts.

## Files
- `APX_TrailJournal_Liam.mp4` — final ad: voice, score and UI sounds. -14.6 LUFS. (MP4s are gitignored; they're delivered separately.)
- `APX_TrailJournal_Liam_no-music.mp4` — voice and UI sounds only, so you can lay a platform-licensed track under it.
- `src/` — `pace.py` (adds sentence gaps to the voice), `render3.py` (renders the frames), `audio3.py` (synthesizes the score and SFX), `mix3.sh`, plus word timings.

## Voiceover (ElevenLabs "Liam", eleven_v4)
> Six miles out. One flat. / Most riders walk it out. / You don't have to. / The Trail Flat Fix Kit. /
> Plug. Tube. Levers. / Tubeless or tubes, you're covered. / Forty-one ninety-nine. / A-P-X Bike dot com.

**License note:** this was generated on the ElevenLabs **free** plan. Free-plan audio is
non-commercial and needs attribution. Before you run it as a **paid ad**, upgrade to a paid plan
(Starter or above), then regenerate the line, or keep the file if ElevenLabs confirms the upgrade covers it.

## Footage
Mixkit free-license stock: clips 40886 (riding), 40887 (rear tire, frozen and desaturated on "flat"),
44337 (walking the bike). Product cutouts come from the apxbike.com Shopify product images.

## Claims checked
- Price $41.99 and "Save $4.98 vs. buying separately" match the Shopify listing.
- Kit contents match the listing: plug tool, TPU spare tube, 3 tire levers. Works tubeless or with tubes.
- No competitor comparisons, no "half price" style claims.

## Suggested Meta copy
**Primary text:** Six miles out with a flat? The Trail Flat Fix Kit packs a tubeless plug tool, a light TPU spare tube and 3 tire levers into one $41.99 kit. Fix the flat. Finish the ride.
**Headline:** Trail Flat Fix Kit — $41.99
**CTA:** Shop Now → apxbike.com

## Story loop version (`APX_TrailJournal_StoryLoop.mp4`, 18.95 s)
This version is built to replay seamlessly in Stories and Reels. The script ends mid-sentence, and the
opening line finishes it on replay:

> …Forty-one ninety-nine. Grab yours at A-P-X Bike dot com, before you're — *(loops)* — **six miles out.** One flat…

- The new closing line was a second Liam take (85 credits). It's cut right before "six", so the take's own delivery leads into the opening.
- The end card clears on "before you're". The last frame is pixel-identical to the first frame (blank page, masthead, "01 / 04").
- The score and UI sounds are circular: anything still ringing at the loop point is wrapped onto the start. There's no fade-out, and no click at the seam.
- Build: `SUF=_loop python3 render3.py && SUF=_loop python3 audio3.py && python3 pace_loop.py && ./mix_loop.sh` (run `pace_loop.py` first).
- There's also a `_no-music` version.
