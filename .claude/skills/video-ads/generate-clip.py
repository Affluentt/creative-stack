#!/usr/bin/env python3
"""
generate-clip.py — one video clip for one shot, from its approved start frame, via KIE.

Usage (from project root):
  python3 .claude/skills/video-ads/generate-clip.py brands/<brand>/generation/video-ads/<output-name> --shot shot-07 [--frame frames/shot-07_v2.png]

Reads `storyboard.json`: `models.video` (default google/gemini-omni-flash-1-2), the shot's
`clip.prompt` and `clip.seconds`, and uses the newest `frames/<shot>_vN.png` as the first
frame unless --frame is given. Writes `clips/<shot>_vN.mp4` (never overwrites), records the
version in storyboard.json, and prints credits used.

Gemini Omni 1.2 Flash on KIE: first_frame_url mode, duration 3–15 s, aspect 9:16 / 16:9 / auto,
resolution 360p / 720p / 1080p / 4k. It always generates audio; the edit mutes it.
Price (2026-11-23): 720p 9 credits/s. Every run is a paid call: state the cost and get approval first.
"""
import importlib.util, json, re, sys, time
from pathlib import Path

_here = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("gba", _here.parent / "static-ads-paper" / "generate-blank-ad.py")
gba = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(gba)
requests = gba.requests
gba.TIMEOUT_SECONDS = max(getattr(gba, "TIMEOUT_SECONDS", 600), 1500)   # video tasks can take >10 min


def latest(folder: Path, sid: str, ext: str):
    vs = sorted(folder.glob(f"{sid}_v*.{ext}"), key=lambda p: int(re.search(r"_v(\d+)", p.stem).group(1)))
    return vs[-1] if vs else None


TAGS = {"google/gemini-omni-flash-1-2": "omni", "bytedance/seedance-2-5": "seedance", "bytedance/seedance-2": "seedance2"}


def next_mp4(folder: Path, sid: str, tag: str) -> Path:
    n = 1
    while (folder / f"{sid}_{tag}_v{n}.mp4").exists(): n += 1
    return folder / f"{sid}_{tag}_v{n}.mp4"


def main():
    gba._load_env()
    if len(sys.argv) < 2 or "--shot" not in sys.argv: sys.exit(__doc__)
    out = Path(sys.argv[1]).resolve(); sid = sys.argv[sys.argv.index("--shot") + 1]
    sb_path = out / "storyboard.json"; sb = json.load(open(sb_path))
    shot = next((s for s in sb["shots"] if s["id"] == sid), None)
    if not shot: sys.exit(f"Error: no shot '{sid}' in storyboard.json")
    clip = shot.get("clip", {})
    if clip.get("source") == "edit": sys.exit(f"{sid} moves in the edit: nothing to generate.")
    frame = Path(sys.argv[sys.argv.index("--frame") + 1]) if "--frame" in sys.argv else latest(out / "frames", sid, "png")
    if not frame or not frame.exists(): sys.exit(f"Error: no start frame for {sid}; generate one first.")
    model = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else sb.get("models", {}).get("video", "google/gemini-omni-flash-1-2")
    tag = TAGS.get(model, re.sub(r"[^a-z0-9]+", "-", model.split("/")[-1]))
    seconds = int(clip.get("seconds") or max(3, round(shot["duration"] + 0.5)))
    lo = 4 if "seedance" in model else 3        # Seedance 2.5: 4–30 s; Gemini Omni: 3–15 s
    seconds = min(max(seconds, lo), 15)
    res = clip.get("resolution", sb.get("clip_resolution", "720p")); ratio = clip.get("aspect_ratio", "9:16")
    clips = out / "clips"; clips.mkdir(exist_ok=True)

    gba._headers()
    url = gba.upload(frame, f"creative-stack/video-ads/{out.name}")
    print(f"{sid} — clip [{seconds}s · {ratio} · {res}] {model} from {frame.name}")
    if model.startswith("google/gemini-omni"):
        inp = {"prompt": clip["prompt"].strip(), "first_frame_url": url, "duration": seconds,
               "aspect_ratio": ratio, "resolution": res}
    elif model.startswith("bytedance/seedance"):
        # Seedance 2.x on KIE: first-frame image-to-video. Field names per the KIE market doc (checked 2026-11-23).
        extra = sb.get("model_inputs", {}).get(model, {})
        # First-frame tasks only accept aspect_ratio "adaptive" (the clip follows the frame's ratio); 9:16 is rejected with 422.
        inp = {"prompt": clip["prompt"].strip(), "duration": seconds, "aspect_ratio": "adaptive", "resolution": res, **extra}
        inp[extra.pop("_first_frame_field", "first_frame_url") if isinstance(extra, dict) else "first_frame_url"] = url
    else:
        sys.exit(f"Error: no input mapping for {model} yet; add one here before spending credits.")
    d = gba.run_task(model, inp)
    result = json.loads(d.get("resultJson") or "{}").get("resultUrls") or []
    if not result: sys.exit("Error: KIE reported success but returned no video URL.")
    dest = next_mp4(clips, sid, tag)
    try: dest.write_bytes(requests.get(result[0], timeout=600).content)
    except BaseException: dest.unlink(missing_ok=True); raise
    credits = d.get("creditsConsumed", "?")
    print(f"  ✓ {dest.relative_to(out)} · {credits} credits used")

    sb = json.load(open(sb_path))
    shot = next(s for s in sb["shots"] if s["id"] == sid)
    shot.setdefault("versions", []).append({"kind": "clip", "file": str(dest.relative_to(out)), "model": model, "seconds": seconds,
                                            "resolution": res, "from_frame": str(frame.name), "credits": credits,
                                            "at": time.strftime("%Y-%m-%dT%H:%M")})
    json.dump(sb, open(sb_path, "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    try: main()
    except requests.exceptions.ConnectionError as e:
        sys.exit(f"Error: could not reach KIE ({e}).")
