#!/usr/bin/env python3
"""
trim-dead-air.py — shorten long silences in the voiceover and shift the word alignment to match.

Usage (from the output folder or with paths):
  python3 .claude/skills/video-ads/trim-dead-air.py audio/vo_sarah_v1 [--min 0.5] [--keep 0.3]

Reads <stem>.mp3 and <stem>.align.json (from the Whisper pass). Every gap between consecutive
words that is >= --min seconds is cut down to --keep seconds; the lead-in before the first word
is capped at --keep too and the tail after the last word at 0.6 s. Writes <stem>.trim.mp3 and
<stem>.trim.align.json (same shape, timestamps shifted) so build-timeline.py can use
`--vo <stem>.trim`. Free, local ffmpeg only.
"""
import json, subprocess, sys
from pathlib import Path


def arg(flag, default):
    return float(sys.argv[sys.argv.index(flag) + 1]) if flag in sys.argv else default


def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    stem = Path(sys.argv[1]); min_gap, keep = arg("--min", 0.5), arg("--keep", 0.3)
    mp3, alignp = stem.with_suffix(".mp3"), Path(f"{stem}.align.json")
    al = json.load(open(alignp)); words = al["words"]
    total = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp3)],
                                 capture_output=True, text=True).stdout.strip())
    # Build keep-segments on the original timeline.
    segs, cursor = [], 0.0
    lead = words[0]["s"]
    if lead > keep: cursor = lead - keep
    for a, b in zip(words, words[1:]):
        gap = b["s"] - a["e"]
        if gap >= min_gap:
            segs.append((cursor, a["e"] + keep / 2)); cursor = b["s"] - keep / 2
    tail_end = min(total, words[-1]["e"] + 0.6)
    segs.append((cursor, tail_end))
    # Map original time -> new time.
    offsets, new_t = [], 0.0
    for s, e in segs:
        offsets.append((s, e, new_t)); new_t += e - s
    def remap(t):
        for s, e, nt in offsets:
            if s <= t <= e: return round(nt + (t - s), 3)
        for s, e, nt in offsets:                       # inside a removed gap: snap to the next kept segment start
            if t < s: return round(nt, 3)
        return round(new_t, 3)
    # Cut the audio with ffmpeg.
    parts = "".join(f"[0:a]atrim=start={s:.3f}:end={e:.3f},asetpts=PTS-STARTPTS[a{i}];" for i, (s, e) in enumerate(segs))
    concat = "".join(f"[a{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=0:a=1[out]"
    out_mp3 = Path(f"{stem}.trim.mp3")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-filter_complex", parts + concat, "-map", "[out]", str(out_mp3)], check=True)
    new_words = [{"w": w["w"], "s": remap(w["s"]), "e": remap(w["e"])} for w in words]
    new_shots = []
    for sh in al["shots"]:
        ws = [{"w": w["w"], "s": remap(w["s"]), "e": remap(w["e"])} for w in sh["words"]]
        new_shots.append({**sh, "start": ws[0]["s"], "end": ws[-1]["e"], "dur": round(ws[-1]["e"] - ws[0]["s"], 2), "words": ws})
    json.dump({"audio": out_mp3.name, "source": mp3.name, "removed_s": round(total - new_t, 2), "words": new_words, "shots": new_shots},
              open(f"{stem}.trim.align.json", "w"), indent=1)
    print(f"{len(segs) - 1} gaps shortened · {total:.2f}s → {new_t:.2f}s (−{total - new_t:.2f}s) · {out_mp3.name}")


if __name__ == "__main__":
    main()
