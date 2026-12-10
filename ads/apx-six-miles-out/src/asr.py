import sys, json, numpy as np, soundfile as sf, sherpa_onnx, subprocess
M="/tmp/claude-0/s/486157436847/scratchpad/apx/models/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8/"
rec=sherpa_onnx.OfflineRecognizer.from_transducer(encoder=M+"encoder.int8.onnx",decoder=M+"decoder.int8.onnx",joiner=M+"joiner.int8.onnx",tokens=M+"tokens.txt",model_type="nemo_transducer")
src=sys.argv[1]; ss=float(sys.argv[2]) if len(sys.argv)>2 else 0
raw=subprocess.run(["ffmpeg","-v","quiet","-ss",str(ss),"-i",src,"-ac","1","-ar","16000","-f","f32le","-"],capture_output=True).stdout
x=np.frombuffer(raw,np.float32)
s=rec.create_stream(); s.accept_waveform(16000,x); rec.decode_stream(s)
r=s.result
print("TEXT:",r.text)
# merge tokens into words
words=[];cur=None
for tok,ts in zip(r.tokens,r.timestamps):
    if tok.startswith(" ") or tok.startswith("▁") or cur is None:
        if cur: words.append(cur)
        cur={"w":tok.strip().lstrip("▁"),"t":round(ts+ss,2)}
    else: cur["w"]+=tok
if cur: words.append(cur)
if len(sys.argv)>3: json.dump(words,open(sys.argv[3],"w"))
print(" ".join(f"{w['w']}@{w['t']}" for w in words))
