# 404.CARVON — Short 01 "DECK DROP ×3" — CapCut blueprint

**Length:** 7.6 s, built as a seamless loop.
**Project:** 1080×1920, edit at **30 fps**, export at **60 fps**.
**Timecodes:** `ss:ff` at 30 fps. `01:06` = 1 s + 6 frames = frame 36 = 1.200 s.
**Music grid:** 150 BPM, so one beat = **12 frames**, exactly. All four touchdowns land on beats.
**Timing reference:** `out/short_01_blueprint_preview.mp4` is rendered from the same numbers. Scrub it next to your CapCut timeline.

## What the footage supports (read first)

These clips hold **one feature: the deck drop**, filmed from three angles. One of the angles is native 120 fps.

There are no tbogs, whips, barspins, manuals or gaps in this footage, so none are in the edit. Nothing is faked. The two cased jumps are left out.

The phone mics barely picked up the bike:

| Clip | Average level |
|---|---|
| d1 | −39 dB |
| d2 | −42 dB |
| d3 | −53 dB, effectively silent |

That means the "bike as percussion" layer is mostly SFX. The only usable raw impact is d2's landing rattle.

| ID | File | Key frames (source time, 30 fps) |
|---|---|---|
| d1 | `5897c2e5-PXL_20261210_223824030.mov` (close side, **120 fps**) | Front wheel on lip `01:29`, rear touchdown `02:12` |
| d2 | `5424dafa-PXL_20261210_223920471.mov` | Front wheel off `03:10`, touchdown/impact `03:22` (loudest raw hit, +23 dB) |
| d3 | `543802b6-PXL_20261210_223645223.mov` (rear) | Front wheel off ≈`03:28`, rear touchdown `04:09` |

## Master timeline

"Source in → out" is the position inside the clip. Drop the full clip at timeline `00:00` on a scratch track, park the playhead on the source time, and **Split**. The *touchdown* frames are the ones that must be exact:

| Touchdown | Timeline frame | Beat |
|---|---|---|
| 1 | `01:06` (36) | 3 |
| 2 | `02:12` (72) | 6 |
| 3 | `04:00` (120) | 10 |
| 4 | `06:00` (180) | 15 |

| # | Timeline in → out | Frames | Clip | Source in → out | Speed | What happens |
|---|---|---|---|---|---|---|
| 1a | 00:00 → 00:04 | 4 | d1 | 01:25 → 01:29 | 1x | **HOOK.** Rider already at the deck lip, no run-up shown |
| 1b | 00:04 → 00:10 | 6 | d1 | 01:29 (freeze) | freeze | **FREEZE** with the front wheel on the lip + zoom punch 100→118% |
| 1c | 00:10 → 01:06 | 26 | d1 | 01:29 → 02:12 | 0.5x | Air in slow-mo (120 fps source, already smooth) |
| 1d | 01:06 → 01:12 | 6 | d1 | 02:12 → 02:18 | 1x | **Touchdown on its first frame (01:06).** Exit |
| 2a | 01:12 → 02:00 | 18 | d2 | 02:13 → 03:10 | 1.5x | Approach ramp. Match cut: the rider travels right in both shots |
| 2b | 02:00 → 02:12 | 12 | d2 | 03:10 → 03:22 | 1x | Real-time air |
| 2c | 02:12 → 02:21 | 9 | d2 | 03:22 → 04:01 | 1x | **Touchdown on its first frame (02:12).** Exit |
| 3a | 02:21 → 03:12 | 21 | d3 | 02:18 → 04:00 | 2x | Rear-angle approach ramp |
| 3b | 03:12 → 04:00 | 18 | d3 | 04:00 → 04:09 | 0.5x | Air + **Smooth slow-mo**. **Text-behind-rider "404" starts** |
| 3c | 04:00 → 04:10 | 10 | d3 | 04:09 → 04:19 | 1x | **Touchdown on its first frame (04:00).** "404" stays behind the rider |
| 4a | 04:10 → 06:00 | 50 | d1 | 01:22 → 02:12 | 0.4x | **HERO replay** + zoom 100→135%. **404 glitch stinger** on its first 6 frames |
| 4b | 06:00 → 06:12 | 12 | d1 | 02:12 → 02:24 | 1x | **Touchdown on its first frame (06:00).** Exit |
| 5 | 06:12 → 07:06 | 24 | d1 | 02:24 → 04:12 | 2x | Ride-out over the next roller |
| 6 | 07:06 → 07:18 | 12 | d1 | 01:01 → 01:25 | 2x | **LOOP.** Run-up that ends one frame before 1a's first frame, so the replay is seamless |

The edit ends at `07:18` (7.600 s).

## Build steps (CapCut desktop; mobile notes in *italics*)

1. **New project.**
   - Set the ratio to 9:16.
   - Set the project frame rate to 30 fps (Settings → Frame rate). *On mobile, 30 fps is the default timeline rate.*
2. **Cut the shots.** Work down the table one row at a time:
   1. Drop the source clip at `00:00`.
   2. Split at the source in and source out, and delete the rest.
   3. Drag the piece onto the main track in order.
   4. Turn **Magnetic/Main track** on so there are no gaps.
3. **Set the speeds.**
   - Select the clip → **Speed → Normal** and type the value.
   - On **3b**, turn on **Smooth slow-mo** (optical flow). d3 is 30 fps, so 0.5x needs interpolation. This may be a Pro feature in some regions; without it, 3b plays stepped.
   - **1c and 4a** are from the 120 fps clip, so they're already smooth. Leave Smooth slow-mo off there to avoid warping.
   - After setting speeds, each clip's length must equal the **Frames** column. If CapCut rounds a clip by one frame, trim the *exit* clip (1d, 2c, 3c, 4b), never the touchdown frame.
4. **Freeze (1b).**
   1. Park the playhead on 1a's last frame + 1 (source `01:29`) and press **Freeze**.
   2. Trim the freeze to **6 frames**.
   3. Add two Scale keyframes: 100% at `00:04` and 118% at `00:10`, both centred on the rider.
5. **Hero zoom (4a).** Add two Scale keyframes: 100% at `04:10` and 135% at `06:00`, with the anchor on the rider (about 45% down the frame).
6. **Grade** (Adjust → apply to all clips, or use one adjustment layer across the whole edit):
   - Contrast +15
   - Saturation −12
   - Sharpen +15
   - Highlights −10
   - Shadows −5
   - Temperature −5
   - A subtle film-grain effect at about 10%

   The aim is gritty, not "cinematic".

## Text (two hero moments only)

- **Hook text, `00:00 → 01:06`:** `WATCH THE LANDING.` (3 words)
  - Heavy condensed sans: Anton or Bebas Neue if your CapCut has them, otherwise the heaviest sans available.
  - White, about 11% of frame width per letter height (≈120 px at 1080 wide), centred about 300 px from the top. That keeps it clear of the Shorts UI.
  - Animation in: none, a hard cut-on. Out: none.
- **Text-behind-rider, `03:12 → 04:10`:** `404`
  - Orange `#FF7A1A`, roughly 520 px tall, set in the sky/track area behind the rider.
  - To mask it:
    1. Put the text track **above** the main track.
    2. Duplicate clips 3b + 3c onto an overlay track **above the text**, at exactly the same position.
    3. On the overlay copy: **Remove BG → Auto removal**. The cut-out rider now sits in front of "404".
    - *Mobile: if the text still covers the rider, select the overlay → Layer → bring it to the front.*
  - The preview shows text placement only; the rider cut-out has to be done in CapCut.
- **404 glitch stinger, `04:10 → 04:16`** (6 frames):
  - `404` in purple `#B046FF`, centred.
  - Effects → search "glitch" (RGB split/digital), applied to the same 6 frames.
  - Add a short "glitch"/"digital error" SFX.

## Sound design

**Music**
- Use a dark phonk / distorted-bass track at **150 BPM**. A 75 BPM half-time track also works.
- Slide it so a **bar downbeat (bass hit) lands on `01:06`**. On the 150 BPM grid, the hero touchdown `06:00` is then also a downbeat.
- Run CapCut **Beats → Auto** on the track to confirm the beat markers sit on `01:06`, `02:12`, `04:00` and `06:00`. All four are 12-frame multiples.

**Ducks.** Use Volume keyframes on the music: −100% (silence) for 0.5 s before each touchdown, then slam straight back to 100% on the touchdown frame.

| Silence from | Back to 100% on |
|---|---|
| `00:21` | `01:06` |
| `01:27` | `02:12` |
| `03:15` | `04:00` |
| `05:15` | `06:00` |

**Raw bike audio.** Detach audio on d2 and d1, then gain +12 to +15 dB with Noise reduction on.
- **J-cut at `01:12`:** pull d2's audio in 9 frames early (it starts at `01:03`), so the deck chatter hits before the picture cuts.
- **L-cut at `02:21`:** let d2's landing rattle (source `03:22 → 04:10`) run 9 frames into shot 3, to `03:00`.
- **J-cut at `04:10`:** d1's audio leads by 9 frames (`04:01`).

**SFX** (Audio → Sound effects; search terms in quotes):

| Timeline | SFX | Why |
|---|---|---|
| `00:04` | "camera shutter" / "freeze hit" | Sells the freeze |
| `00:10 → 01:06` | "riser" / "whoosh build", cut dead at `00:21` with the music | Tension into touchdown 1 |
| `00:10`, `02:00`, `03:11` | "wood thump" / "tire skid" (short) | Tire bite on the deck lip |
| `01:06`, `02:12`, `04:00`, `06:00` | "bass boom" / "impact" + d2's raw landing rattle layered | The touchdown slam. These carry the edit |
| `04:10` | "glitch" | 404 stinger |
| `06:12 → 07:06` | "bike freewheel" / "ratchet" (freehub buzz) | Ride-out; the raw mic is too weak |
| `07:06 → 07:18` | Short reverse "whoosh" ending exactly at `07:18` | Pulls the loop into the hook |

## Loop architecture (rule 5)

Your brief cut off at "End on a hard impact or…", so I finished it as: end on a seamless loop back into the hook.
- The last shot (6) is the run-up, ending on source `01:25`.
- The first shot (1a) starts on source `01:25`.
- On replay, the rider rolls straight into the lip freeze, and the reverse whoosh carries the audio across the seam.
- This is checked in the preview: the last frame runs straight into frame 0.

## Export

1080p, **60 fps**, H.264, bitrate Recommended or Higher, MP4.

## QA checklist (scrub these exact frames)

| Frame | Should show |
|---|---|
| `00:00` | Rider at the lip, hook text on |
| `00:04`–`00:10` | Frozen with the zoom pushing in |
| `01:06` | Rear wheel touches + bass slam; music back |
| `02:12` | d2 touchdown + slam |
| `03:12` | "404" appears, rider in front of it |
| `04:00` | d3 touchdown + slam |
| `04:10` | Glitch stinger (6 frames), hero replay begins |
| `06:00` | Hero touchdown on a bar downbeat + slam |
| `07:18` | Loops into `00:00` with no jump |
