"""Clean the on-camera voice with DPDFNet (Ceva, Apache-2.0) and put it on build/stand_sr.mp4.

The phone mic caught mostly wind rumble and hiss. Plain EQ/compression made the voice louder but the wind
too; DPDFNet removes the noise between and under the words and keeps the consonants. The attenuation is
capped at 18 dB so the gaps keep a little room tone instead of sounding underwater.

    pip install sherpa-onnx soundfile
    # model: huggingface.co/Ceva-IP/DPDFNet  onnx/dpdfnet2_48khz_hr.onnx
    python3 clean_voice.py dpdfnet2_48khz_hr.onnx        # after make_stand_sr.py
"""
import os, subprocess, sys
import numpy as np, soundfile as sf, sherpa_onnx as so

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = '/root/.claude/uploads/a58a7ea5-0052-5e32-a878-1b54e8932e91/7cd739d0-IMG_8925.mp4'
T0, DUR, LIMIT_DB = 5.6, 5.3, 18.0           # same span as make_stand_sr.py
SR_VID = os.path.join(HERE, 'build', 'stand_sr.mp4')


def main():
    model = sys.argv[1]
    raw, clean = os.path.join(HERE, 'build', 'stand_raw.wav'), os.path.join(HERE, 'build', 'stand_clean.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(T0), '-t', str(DUR), '-i', SRC,
                    '-ac', '1', '-ar', '48000', raw], check=True)
    d = so.OfflineSpeechDenoiser(so.OfflineSpeechDenoiserConfig(model=so.OfflineSpeechDenoiserModelConfig(
        dpdfnet=so.OfflineSpeechDenoiserDpdfNetModelConfig(model=model, attenuation_limit_db=LIMIT_DB),
        num_threads=os.cpu_count())))
    x, sr = sf.read(raw, dtype='float32')
    r = d(x, sr)
    sf.write(clean, np.asarray(r.samples, np.float32), r.sample_rate)
    tmp = SR_VID + '.tmp.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', SR_VID, '-i', clean, '-map', '0:v', '-map', '1:a',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-ac', '2', '-shortest', tmp], check=True)
    os.replace(tmp, SR_VID)
    print('cleaned voice ->', SR_VID)


if __name__ == '__main__':
    main()
