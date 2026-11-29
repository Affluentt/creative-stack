#!/usr/bin/env python3
"""
clip-sheet.py — contact sheet of a generated clip for review (first, 1/4, 1/2, 3/4, last frame), plus a
one-line probe. Free. Run with the video-ads venv python:

  ~/.venvs/video-ads/bin/python -I .claude/skills/video-ads/clip-sheet.py clips/shot-07_omni_v1.mp4 [more.mp4 ...]

Writes <clip>.sheet.jpg beside each clip and prints duration / size / fps. Read the sheet to check the
clip against its frame: product drift, extra limbs, morphing hands, lighting jumps, unwanted text.
"""
import subprocess, sys
from pathlib import Path
import cv2, numpy as np


def probe(p: Path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate,nb_frames:format=duration",
                        "-of", "default=nw=1:nk=1", str(p)], capture_output=True, text=True).stdout.split()
    return r


def sheet(p: Path):
    cap = cv2.VideoCapture(str(p)); n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
    picks = [0, n // 4, n // 2, (3 * n) // 4, max(0, n - 2)]
    W, H = 300, 533; canvas = np.full((H + 26, W * len(picks), 3), 255, np.uint8)
    for i, f in enumerate(picks):
        cap.set(cv2.CAP_PROP_POS_FRAMES, f); ok, im = cap.read()
        if not ok: continue
        canvas[26:, i * W:(i + 1) * W] = cv2.resize(im, (W, H))
        cv2.putText(canvas, f"f{f}", (i * W + 6, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
    out = p.with_suffix(".sheet.jpg"); cv2.imwrite(str(out), canvas, [cv2.IMWRITE_JPEG_QUALITY, 85])
    print(p.name, probe(p), "->", out.name)


if __name__ == "__main__":
    for a in sys.argv[1:]: sheet(Path(a))
