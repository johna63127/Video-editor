"""Cut the 8 segments of the 'LAP 2/1' Short: trim, (slow-mo), fill 1080x1920, 30 fps, light grade."""
import subprocess, json
U = "/root/.claude/uploads/c8cda458-d4d6-5b6c-8297-4d0bbd5cdfa5/"
O = "/tmp/claude-0/s/486157436847/scratchpad/ride/seg/"
C = {"02": "3d147abe-PXL_20261210_223920471.mov", "04": "4a378dc8-PXL_20261210_224144616.mov",
     "07": "75d23564-PXL_20261210_223645223.mov", "08": "76dfe54d-PXL_20261210_223119312.mov",
     "09": "e71e9627-PXL_20261210_223156980.mov", "10": "efb523ec-PXL_20261210_223824030.mov",
     "11": "f32e8e60-PXL_20261210_223257412.mov"}
# (clip, src_in, out_dur, speed, caption)   speed 0.5 = half-speed slow-mo
SEG = [("02", 0.40, 3.0, 1.0, "ok last lap"),
       ("04", 0.90, 2.0, 1.0, "ok ACTUAL|last lap"),
       ("10", 0.60, 3.0, 0.5, "last lap. no more."),
       ("08", 2.55, 2.0, 1.0, "this one|doesn't count"),
       ("07", 2.20, 2.0, 1.0, "my legs have|left the chat"),
       ("11", 4.20, 2.0, 1.0, "LAST lap (fr fr)"),
       ("09", 7.00, 2.5, 1.0, "ok THAT was|the last lap"),
       ("07", 0.00, 1.5, 1.0, "…one more")]
GRADE = "eq=saturation=1.2:contrast=1.08:gamma=0.97,unsharp=5:5:0.7"
for i, (c, a, d, sp, _) in enumerate(SEG):
    src_d = d * sp
    vf = (f"setpts=(PTS-STARTPTS)/{sp},fps=30,scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,"
          f"crop=1080:1920,setsar=1,{GRADE},trim=duration={d}")
    if sp == 1.0:
        af = f"atrim=duration={d},asetpts=PTS-STARTPTS"
    else:  # slow-mo: silent (the beat carries it)
        af = f"volume=0,atrim=duration={src_d},asetpts=PTS-STARTPTS,apad=whole_dur={d}"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(a), "-t", str(src_d + 0.2), "-i", U + C[c],
                    "-vf", vf, "-af", af + ",aresample=48000", "-ac", "2", "-t", str(d),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
                    "-c:a", "pcm_s16le", O + f"s{i}.mkv"], check=True)
json.dump([{"clip": c, "in": a, "dur": d, "speed": sp, "cap": cap} for c, a, d, sp, cap in SEG],
          open(O + "plan.json", "w"), indent=1)
with open(O + "list.txt", "w") as f:
    for i in range(len(SEG)): f.write(f"file 's{i}.mkv'\n")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", O + "list.txt", "-c", "copy", O + "base.mkv"], check=True)
print("ok")
