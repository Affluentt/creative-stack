#!/usr/bin/env python3
"""
generate-frame.py — one start frame for one shot, from storyboard.json, via KIE Nano Banana Pro.

Usage (from project root):
  python3 .claude/skills/video-ads/generate-frame.py brands/<brand>/generation/video-ads/<output-name> --shot shot-07
  python3 .claude/skills/video-ads/generate-frame.py brands/<brand>/generation/video-ads/<output-name> --shot style-01

Reads `storyboard.json` in the output folder. For the shot (or `style_frame`), uses
`frame.prompt` and `frame.refs`. A ref is either a path relative to the brand folder
(e.g. "intelligence/product-images/x.jpg") or the id of an earlier frame ("style-01",
"shot-03"), which resolves to that frame's newest version in `frames/`.

Writes `frames/<id>_vN.png` (never overwrites) and appends the version to the shot's
`versions` list in storyboard.json. Every run is a paid call (18 credits at 1K/2K, 24 at 4K):
state the cost and get approval before running it.
"""
import importlib.util, json, re, sys, time
from pathlib import Path

_here = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("gba", _here.parent / "static-ads-paper" / "generate-blank-ad.py")
gba = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(gba)
requests = gba.requests


def latest(frames: Path, fid: str):
    vs = sorted(frames.glob(f"{fid}_v*.png"), key=lambda p: int(re.search(r"_v(\d+)", p.stem).group(1)))
    return vs[-1] if vs else None


def main():
    gba._load_env()
    if len(sys.argv) < 2 or "--shot" not in sys.argv: sys.exit(__doc__)
    out = Path(sys.argv[1]).resolve(); sid = sys.argv[sys.argv.index("--shot") + 1]
    brand_root = out.parents[2]                       # brands/<brand>/generation/video-ads/<out> → brands/<brand>
    sb_path = out / "storyboard.json"; sb = json.load(open(sb_path))
    rec = sb.get("style_frame") if sid == sb.get("style_frame", {}).get("id") else next((s for s in sb["shots"] if s["id"] == sid), None)
    if not rec: sys.exit(f"Error: no shot '{sid}' in storyboard.json")
    fr = rec if sid == sb.get("style_frame", {}).get("id") else rec.get("frame", {})
    if fr.get("source") in ("edit", "catalog"): sys.exit(f"{sid} is '{fr['source']}' in the storyboard: nothing to generate.")
    prompt = fr["prompt"].strip()
    frames = out / "frames"; frames.mkdir(exist_ok=True)

    gba._headers()
    files = []
    for ref in fr.get("refs", []):
        p = latest(frames, ref) if re.fullmatch(r"(style|shot)-\d+", ref) else brand_root / ref
        if not p or not Path(p).exists(): sys.exit(f"Error: ref not found: {ref}")
        files.append(Path(p))
    if len(files) > 8: sys.exit("Error: nano-banana-pro accepts at most 8 reference images.")
    urls = []
    for p in files:
        urls.append(gba.upload(p, f"creative-stack/video-ads/{out.name}")); print(f"  ref {len(urls)}: {p.name}")

    ratio = fr.get("aspect_ratio", sb.get("aspect_ratio", "9:16")); res = fr.get("resolution", "2K")
    print(f"\n{sid} — frame [{ratio} · {res}] nano-banana-pro")
    inp = {"prompt": prompt, "aspect_ratio": ratio, "resolution": res, "output_format": "png"}
    if urls: inp["image_input"] = urls
    d = gba.run_task("nano-banana-pro", inp)
    result = json.loads(d.get("resultJson") or "{}").get("resultUrls") or []
    if not result: sys.exit("Error: KIE reported success but returned no image URL.")
    dest = gba._next(frames, sid)
    try: dest.write_bytes(requests.get(result[0], timeout=180).content)
    except BaseException: dest.unlink(missing_ok=True); raise
    credits = d.get("creditsConsumed", "?")
    print(f"  ✓ {dest.relative_to(out)} · {credits} credits used")

    sb = json.load(open(sb_path))                      # re-read: never clobber concurrent edits
    rec = sb["style_frame"] if sid == sb.get("style_frame", {}).get("id") else next(s for s in sb["shots"] if s["id"] == sid)
    rec.setdefault("versions", []).append({"kind": "frame", "file": str(dest.relative_to(out)), "model": "nano-banana-pro",
                                           "credits": credits, "refs": fr.get("refs", []), "at": time.strftime("%Y-%m-%dT%H:%M")})
    json.dump(sb, open(sb_path, "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    try: main()
    except requests.exceptions.ConnectionError as e:
        sys.exit(f"Error: could not reach KIE ({e}).")
