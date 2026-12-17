# B-roll, photos, memes and graphics

Every card is tied to **words**, not timestamps. The pipeline:

| File | What it is |
|---|---|
| `assets/` | Source images (own frames, photos, cut-outs, memes) + `sources.txt` (origin, author, license, skipped files, credits for the description) |
| `make_cards.py` | Styles stills into cards → `cards/<id>.png` (sticker cut-outs, framed photos with a label pill, meme captions) |
| `html_cards.py` | Animated graphics in HTML/CSS/SVG (numbers, comparisons, chapter titles), rendered frame by frame with Playwright |
| `overlays.json` | The card list: `{"card", "kind", "start": {"word"}, "end": {"word"}, "side", "marks"}`. `marks` time a graphic's internal beats to words too |
| `base_overlays.json` | Graphics already in the base edit (location, runs, tags, mistake labels, end card), so cards never overlap them |
| `words.json` | Word timings. **Currently estimated from the script**; replace with your real VO timing (below) |
| `broll.py` | Resolves words → times, checks the rules, animates every card, overlays with `enable='between(t,s,e)'` |
| `align_vo.py` | faster-whisper word timestamps from your voice-over → `words.json` |

## After you record the voice-over

```bash
python3 align_vo.py my_vo.wav --offset 0        # --offset = where the VO starts in the edit
python3 make_cards.py                            # only if cards/ is missing
python3 broll.py ../../../output/jump_farther_base.mp4 ../../../output/jump_farther_broll.mp4
```

`broll.py --check` only prints the resolved windows and validates them. Errors stop the render:
- overlaps with another card or a base graphic (never two at once)
- leaving the safe area x 96–1824, y 72–740 (captions sit below 760; watermark top right)
- memes clamped to 1–2.2 s on screen

If you ad-lib and an anchor word disappears, it names the word: change that entry in `overlays.json`.
To pick the second occurrence of a repeated word, add `"after": "<earlier word>"`.

Animation: 0.15 s pop in (overshoot) and 0.15 s shrink/fade out. Photos drift-zoom ~3.5 %; memes shake on arrival, then punch in 7 %.

## Short (`short.py`)

```bash
pip install onnxruntime
# model: realesr-general-x4v3 ONNX (BSD-3), e.g. huggingface.co/CoderViking/realesr-general-x4v3-onnx
python3 make_stand_sr.py realesr-general-x4v3.onnx   # ~9 min on 4 CPU cores, writes build/stand_sr.mp4
pip install sherpa-onnx soundfile
python3 clean_voice.py dpdfnet2_48khz_hr.onnx         # huggingface.co/Ceva-IP/DPDFNet (Apache-2.0): wind/hiss out of the on-camera voice
python3 short.py ../../../output/short_stop_yanking.mp4 --words short_words.json
```

`make_stand_sr.py` AI-upscales the 720p talking clip so it's sharp cropped to 9:16. `short.py` uses it when
`build/stand_sr.mp4` exists (add `--no-sr` to use the plain clip). See `../SHORT_VO.md` for the voice-over.
