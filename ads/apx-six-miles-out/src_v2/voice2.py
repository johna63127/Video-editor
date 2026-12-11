"""Natural voiceover: Chatterbox performs each line, cloning a synthetic Kokoro am_fenrir reference.
Several takes per line; keep the take whose transcript matches best (then shortest)."""
import json, re, sys, difflib
import numpy as np, soundfile as sf, torch, torchaudio as ta
import sherpa_onnx
from kokoro_onnx import Kokoro
from chatterbox.tts import ChatterboxTTS

D = "/tmp/claude-0/s/486157436847/scratchpad/"
O = D + "apx2/"
torch.manual_seed(0)

# 1) synthetic reference voice (not a real person): Kokoro am_fenrir at natural speed
k = Kokoro(D + "apx/models/kokoro-v1.0.onnx", D + "apx/models/voices-v1.0.bin")
ref_txt = ("Alright, so here's the thing about riding way out in the backcountry. "
           "The trail is fast, the dirt is perfect, and you're feeling good. "
           "Then something goes wrong, and you realize you're on your own out here.")
a, sr = k.create(ref_txt, voice="am_fenrir", speed=1.0, lang="en-us")
sf.write(O + "ref_fenrir.wav", a, sr)

M = D + "apx/models/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8/"
asr = sherpa_onnx.OfflineRecognizer.from_transducer(encoder=M + "encoder.int8.onnx", decoder=M + "decoder.int8.onnx",
                                                    joiner=M + "joiner.int8.onnx", tokens=M + "tokens.txt", model_type="nemo_transducer")
def transcribe(x, sr):
    x16 = ta.functional.resample(torch.tensor(x).float().unsqueeze(0), sr, 16000).squeeze(0).numpy()
    s = asr.create_stream(); s.accept_waveform(16000, x16); asr.decode_stream(s); return s.result.text
def norm(t): return re.sub(r"[^a-z0-9 ]", "", t.lower().replace("$41.99", "forty one ninety nine").replace("apxbike.com", "a p x bike dot com").replace("-", " "))

model = ChatterboxTTS.from_pretrained(device="cpu")
model.prepare_conditionals(O + "ref_fenrir.wav", exaggeration=0.6)

# (id, text to speak, expected words, exaggeration, cfg)
LINES = [
    ("hook",   "You're six miles out... and your tire just went flat.",   "youre six miles out and your tire just went flat", 0.65, 0.4),
    ("hook2",  "No, seriously. What's the plan?",                         "no seriously whats the plan", 0.8, 0.35),
    ("walk",   "Most riders? They just walk it out.",                      "most riders they just walk it out", 0.6, 0.4),
    ("pump",   "I used to think a pump was enough.",                       "i used to think a pump was enough", 0.5, 0.45),
    ("hole",   "But a pump can't fix a hole.",                             "but a pump cant fix a hole", 0.7, 0.4),
    ("reveal", "So now, I carry this. The Trail Flat Fix Kit.",            "so now i carry this the trail flat fix kit", 0.65, 0.4),
    ("plug",   "A plug tool, for tubeless punctures.",                     "a plug tool for tubeless punctures", 0.55, 0.4),
    ("tube",   "A light T P U spare tube.",                                "a light tpu spare tube", 0.55, 0.4),
    ("levers", "And tire levers, to swap it fast.",                        "and tire levers to swap it fast", 0.55, 0.4),
    ("price",  "All three, forty-one ninety-nine.",                        "all three forty one ninety nine", 0.6, 0.4),
    ("url",    "At A P X bike dot com.",                                   "at a p x bike dot com", 0.55, 0.45),
    ("cta",    "Don't walk it out.",                                        "dont walk it out", 0.75, 0.35),
]
TAKES = int(sys.argv[1]) if len(sys.argv) > 1 else 3
only = set(sys.argv[2:])

def trim(x, sr, thr=0.01):
    idx = np.where(np.abs(x) > thr)[0]
    if len(idx) == 0: return x
    return x[max(0, idx[0] - int(0.02 * sr)): min(len(x), idx[-1] + int(0.06 * sr))]

res = json.load(open(O + "takes.json")) if only else {}
for lid, text, expect, ex, cfg in LINES:
    if only and lid not in only: continue
    best = None
    for tk in range(TAKES):
        torch.manual_seed(100 * tk + 7)
        wav = model.generate(text, exaggeration=ex, cfg_weight=cfg, temperature=0.8)
        x = trim(wav.squeeze(0).numpy(), model.sr)
        hyp = transcribe(x, model.sr)
        hyp_n = norm(hyp).replace("apxbikecom", "a p x bike dot com").replace("4199", "forty one ninety nine")
        score = difflib.SequenceMatcher(None, hyp_n.split(), expect.split()).ratio()
        dur = len(x) / model.sr
        print(f"{lid} take{tk} score={score:.2f} dur={dur:.2f} | {hyp}", flush=True)
        fn = O + f"take_{lid}_{tk}.wav"; sf.write(fn, x, model.sr)
        key = (round(score, 2), -dur)
        if best is None or key > best[0]: best = (key, fn, hyp, dur)
    res[lid] = {"file": best[1], "hyp": best[2], "dur": best[3], "score": best[0][0]}
    print("  -> pick", best[1], flush=True)
json.dump(res, open(O + "takes.json", "w"), indent=1)
