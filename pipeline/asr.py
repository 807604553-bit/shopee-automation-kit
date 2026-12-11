# -*- coding: utf-8 -*-
"""视频 → 音频 → 逐句转写。

用法:
    python asr.py <工作目录>            # 目录内需有 video.mp4
    FFMPEG=/opt/ffmpeg/bin/ffmpeg python asr.py <工作目录>

产出:
    audio.wav        16kHz 单声道
    transcript.json  [{"start":0.0,"end":3.2,"text":"..."}]
    transcript.txt   [00:00-00:03] ...
"""
import json
import os
import subprocess
import sys
import time
import wave

import numpy as np

FFMPEG = os.environ.get("FFMPEG", "ffmpeg")
MODEL = os.environ.get("ASR_MODEL", "large-v3")


def probe(video):
    """没有 ffprobe 也能读时长：解析 ffmpeg -i 的 stderr。"""
    out = subprocess.run([FFMPEG, "-i", video], capture_output=True, text=True, errors="ignore")
    for line in out.stderr.splitlines():
        if "Duration" in line or "Video:" in line:
            print("PROBE", line.strip())


def extract_wav(video, wav):
    subprocess.run(
        [FFMPEG, "-y", "-i", video, "-vn", "-ac", "1", "-ar", "16000", wav],
        capture_output=True, text=True, check=True,
    )
    print("WAV", os.path.getsize(wav))


def load_pcm(wav):
    """关键：不要把路径直接交给 faster-whisper，用 wave 读成 numpy 数组。"""
    with wave.open(wav, "rb") as w:
        nch, sw, fr = w.getnchannels(), w.getsampwidth(), w.getframerate()
        raw = w.readframes(w.getnframes())
    print("wav", nch, sw, fr, len(raw))
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if nch == 2:
        audio = audio.reshape(-1, 2).mean(axis=1)
    return audio, fr


def pick_model():
    from faster_whisper import WhisperModel

    try:
        m = WhisperModel(MODEL, device="cuda", compute_type="float16")
        m.transcribe(np.zeros(16000, dtype=np.float32), language="zh")[0].__iter__()
        print("device=cuda")
        return m
    except Exception as e:  # 常见：cublas64_12.dll not found
        print("cuda failed ->", type(e).__name__, str(e)[:120])
        print("device=cpu")
        return WhisperModel(MODEL, device="cpu", compute_type="int8")


def main():
    d = os.path.abspath(sys.argv[1])
    video = os.path.join(d, "video.mp4")
    wav = os.path.join(d, "audio.wav")

    probe(video)
    extract_wav(video, wav)
    audio, _ = load_pcm(wav)

    t0 = time.time()
    model = pick_model()
    segments, _info = model.transcribe(
        audio, language="zh", vad_filter=True, beam_size=5,
        initial_prompt="以下是中文普通话讲解，涉及电商、运营、自动化、AI。",
    )

    rows = [
        {"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()}
        for s in segments
    ]
    print("segments", len(rows), "cost", round(time.time() - t0, 1))

    with open(os.path.join(d, "transcript.json"), "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)

    with open(os.path.join(d, "transcript.txt"), "w", encoding="utf-8") as f:
        for r in rows:
            m1, s1 = divmod(int(r["start"]), 60)
            m2, s2 = divmod(int(r["end"]), 60)
            f.write("[%02d:%02d-%02d:%02d] %s\n" % (m1, s1, m2, s2, r["text"]))
    print("done")


if __name__ == "__main__":
    main()
