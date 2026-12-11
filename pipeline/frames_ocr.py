# -*- coding: utf-8 -*-
"""1fps 抽帧 → dHash 去重 → 逐帧 OCR。

用法:
    python frames_ocr.py <工作目录>     # 目录内需有 video.mp4

产出:
    frames/f_XXXX.jpg   保留帧，索引 ≈ 该帧对应的秒数
    frames_ocr.json     [{"t":14,"file":"f_0014.jpg","text":"..."}]
    frames_ocr.txt      [00:14] ...
"""
import glob
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

FFMPEG = os.environ.get("FFMPEG", "ffmpeg")
SAME_THRESHOLD = 8  # 汉明距离 <= 8 视为重复画面，丢弃


def dhash(img, size=8):
    g = img.convert("L").resize((size + 1, size), Image.LANCZOS)
    px = np.asarray(g, dtype=np.int16)
    bits = 0
    for b in (px[:, 1:] > px[:, :-1]).flatten():
        bits = (bits << 1) | int(b)
    return bits


def hamming(a, b):
    return bin(a ^ b).count("1")


def main():
    d = os.path.abspath(sys.argv[1])
    raw_dir = os.path.join(d, "_raw")
    keep_dir = os.path.join(d, "frames")
    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(keep_dir, exist_ok=True)

    subprocess.run(
        [FFMPEG, "-y", "-i", os.path.join(d, "video.mp4"),
         "-vf", "fps=1", "-q:v", "3", os.path.join(raw_dir, "r_%04d.jpg")],
        capture_output=True, text=True, check=True,
    )
    raws = sorted(glob.glob(os.path.join(raw_dir, "r_*.jpg")))
    print("raw frames", len(raws))

    kept = []
    last = None
    for i, p in enumerate(raws):
        im = Image.open(p)
        h = dhash(im)
        if last is None or hamming(h, last) > SAME_THRESHOLD:
            im.save(os.path.join(keep_dir, "f_%04d.jpg" % i), quality=88)
            kept.append({"t": i, "file": "f_%04d.jpg" % i, "text": ""})
            last = h
    print("kept after dedupe", len(kept))

    from rapidocr_onnxruntime import RapidOCR

    ocr = RapidOCR()
    for k in kept:
        res, _ = ocr(os.path.join(keep_dir, k["file"]))
        k["text"] = " / ".join(item[1] for item in res) if res else ""

    with open(os.path.join(d, "frames_ocr.json"), "w", encoding="utf-8") as f:
        json.dump(kept, f, ensure_ascii=False, indent=1)

    with open(os.path.join(d, "frames_ocr.txt"), "w", encoding="utf-8") as f:
        for k in kept:
            m, s = divmod(k["t"], 60)
            f.write("[%02d:%02d] %s\n" % (m, s, k["text"]))
    print("ocr done", len(kept))


if __name__ == "__main__":
    main()
