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
