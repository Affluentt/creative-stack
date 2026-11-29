#!/usr/bin/env python3
"""
build-timeline.py — turn storyboard.json + the VO word alignment into edit/timeline.json for Remotion.

Usage (from project root):
  python3 .claude/skills/video-ads/build-timeline.py brands/<brand>/generation/video-ads/<output-name> [--vo audio/vo_sarah_v1] [--gap 0.3]

For each shot: picks the newest clip (clips/<id>_vN.mp4) if one exists, else the newest frame
(frames/<id>_vN.png), else a catalog image or an edit card, per the storyboard. Shot timing comes
from the VO alignment (first word of the shot → first word of the next shot). Captions are the VO
words grouped 2–4 at a time with their real timestamps. Writes edit/timeline.json and a
public/ folder of symlinks so Remotion can serve the files. Free; no network.
"""
import json, os, re, shutil, sys
from pathlib import Path


def latest(folder: Path, sid: str, ext: str):
    vs = sorted(folder.glob(f"{sid}_v*.{ext}"), key=lambda p: int(re.search(r"_v(\d+)", p.stem).group(1)))
    return vs[-1] if vs else None


def arg(flag, default=None):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else default


def group_words(words, min_n=2, max_n=4, max_gap=0.6):
    groups, cur = [], []
    for w in words:
        if cur and (len(cur) >= max_n or w["s"] - cur[-1]["e"] > max_gap or re.search(r"[.?!]$", cur[-1]["w"]) or (len(cur) >= min_n and re.search(r"[,:;]$", cur[-1]["w"]))):
            groups.append(cur); cur = []
        cur.append(w)
    if cur: groups.append(cur)
    out = []
    for g in groups:
        out.append({"text": " ".join(x["w"] for x in g), "start": g[0]["s"], "end": g[-1]["e"] + 0.12})
    for a, b in zip(out, out[1:]):            # no overlaps, no holes longer than 0.35s
        a["end"] = min(a["end"], b["start"] - 0.02) if b["start"] - a["end"] < 0.35 else a["end"]
    return out


def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    out = Path(sys.argv[1]).resolve(); brand_root = out.parents[2]
    sb = json.load(open(out / "storyboard.json"))
    vo_stem = arg("--vo") or Path(sb.get("vo_selected", "audio/vo_v1.mp3")).with_suffix("").as_posix()
    tag = arg("--clips")                      # e.g. "omni" or "seedance": which model's clips to cut with; omit for stills only
    align = json.load(open(out / f"{vo_stem}.align.json"))
    by_id = {a["id"]: a for a in align["shots"]}
    tail = float(arg("--tail", "1.2"))

    public = out / "edit" / "public"; public.mkdir(parents=True, exist_ok=True)
    def serve(p: Path) -> str:                 # real copies: Remotion's static server does not follow symlinks
        p = Path(p).resolve(); dst = public / p.name
        if dst.is_symlink(): dst.unlink()
        if not dst.exists() or dst.stat().st_mtime < p.stat().st_mtime: shutil.copy2(p, dst)
        return p.name

    shots, ids = [], [s["id"] for s in sb["shots"]]
    for i, s in enumerate(sb["shots"]):
        a = by_id.get(s["id"])
        if not a: continue
        start = a["start"] if i else 0.0
        end = by_id[ids[i + 1]]["start"] if i + 1 < len(ids) else a["end"] + tail
        clip = latest(out / "clips", f"{s['id']}_{tag}", "mp4") if tag else None
        frame = latest(out / "frames", s["id"], "png")
        fr = s.get("frame", {})
        if clip:  rec = {"kind": "video", "src": serve(clip)}
        elif frame: rec = {"kind": "image", "src": serve(frame)}
        elif fr.get("source") == "catalog": rec = {"kind": "image", "src": serve(brand_root / fr["path"])}
        elif s["id"] == "shot-04": rec = {"kind": "card", "card": "study"}
        else: rec = {"kind": "card", "card": "blank"}
        rec.update({"id": s["id"], "start": round(start, 3), "end": round(end, 3), "purpose": s["purpose"],
                    "vo": s.get("vo", ""), "overlay": (sb.get("overlays") or {}).get(s["id"]),
                    "motion": "push" if rec["kind"] != "video" else "none"})
        shots.append(rec)

    captions = group_words(align["words"])
    last = shots[-1]
    tl = {"fps": 30, "width": 1080, "height": 1920, "duration": round(last["end"], 3),
          "vo": {"src": serve(out / f"{vo_stem}.mp3")},
          "brand": {"navy": "#1C1C42", "coral": "#EA5F54", "cream": "#FFF5EF", "white": "#FFFFFF", "font": "Poppins"},
          "captions": captions,
          "cta": {"text": "Shop now", "start": round(last["start"] + 0.4, 3)},
          "study_card": {"title": "Evaluation of a maternity cushion (Ozzlo pillow) for backache and insomnia in late pregnancy",
                         "meta": "Thomas IL, Nicklin J, Pollock H, Faulkner K · Aust N Z J Obstet Gynaecol, 1989 · PMID 2529841",
                         "lines": ["92 women at 36 weeks completed the study.", "Lower back-pain scores in the week they used the wedge pillow.", "Significantly more felt the wedge was better for backache and sleep."]},
          "shots": shots}
    name = f"timeline_{tag}.json" if tag else "timeline.json"
    (out / "edit" / name).write_text(json.dumps(tl, indent=1, ensure_ascii=False))
    for s in shots: print(f"{s['id']:8} {s['start']:6.2f}-{s['end']:6.2f}  {s['kind']:5}  {s.get('src', s.get('card'))}")
    print(f"duration {tl['duration']}s · {len(captions)} caption groups · edit/{name} written")


if __name__ == "__main__":
    main()
