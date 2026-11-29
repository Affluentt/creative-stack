#!/usr/bin/env python3
"""
generate-vo.py — the full voiceover for a storyboard as one continuous read, via KIE ElevenLabs.

Usage (from project root):
  python3 .claude/skills/video-ads/generate-vo.py brands/<brand>/generation/video-ads/<output-name> --voice allison [--speed 0.95] [--model multilingual-v2|turbo-2-5]

Joins every shot's `vo` (in order, one paragraph per shot so the read pauses between shots),
asks for word timestamps, and writes `audio/vo_<voice>_vN.mp3` plus `audio/vo_<voice>_vN.json`
(the request text, per-shot text, and whatever timing data KIE returns). Records the version
in storyboard.json under `vo_versions`.

Price (2026-11-23): multilingual-v2 12 credits per 1,000 characters. State the cost first.
Voices (KIE voice ids): allison 1wGbFxmAM3Fgw63G1zZJ (calm, soothing), sarah EXAVITQu4vr4xnSDxMaL
(mature, reassuring), lily pFZP5JQG7iQjIQuC4Bku (velvety). Pass a raw id to use another.
"""
import importlib.util, json, re, sys, time
from pathlib import Path

_here = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("gba", _here.parent / "static-ads-paper" / "generate-blank-ad.py")
gba = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(gba)
requests = gba.requests

VOICES = {"allison": "1wGbFxmAM3Fgw63G1zZJ", "sarah": "EXAVITQu4vr4xnSDxMaL", "lily": "pFZP5JQG7iQjIQuC4Bku"}
MODELS = {"multilingual-v2": "elevenlabs/text-to-speech-multilingual-v2", "turbo-2-5": "elevenlabs/text-to-speech-turbo-2-5"}


def arg(flag, default=None):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else default


def main():
    gba._load_env()
    if len(sys.argv) < 2: sys.exit(__doc__)
    out = Path(sys.argv[1]).resolve(); sb_path = out / "storyboard.json"; sb = json.load(open(sb_path))
    vname = arg("--voice", "allison"); voice = VOICES.get(vname, vname)
    model = MODELS[arg("--model", "multilingual-v2")]
    speed = float(arg("--speed", "1.0")); stability = float(arg("--stability", "0.6"))
    parts = [(s["id"], s["vo"].strip()) for s in sb["shots"] if s.get("vo")]
    text = "\n\n".join(t for _, t in parts)
    if len(text) > 5000: sys.exit("Error: script is over ElevenLabs' 5,000-character limit; split it.")
    print(f"VO [{vname} · {model.split('/')[-1]} · speed {speed}] {len(text)} chars ≈ {max(1, round(len(text) * 12 / 1000))} credits")

    gba._headers()
    inp = {"text": text, "voice": voice, "stability": stability, "similarity_boost": 0.75, "style": 0.0,
           "speed": speed, "timestamps": True}
    if model.endswith("turbo-2-5"): inp["language_code"] = "en"
    d = gba.run_task(model, inp)
    rj = json.loads(d.get("resultJson") or "{}")
    urls = rj.get("resultUrls") or []
    if not urls: sys.exit("Error: KIE reported success but returned no audio URL.")
    audio = out / "audio"; audio.mkdir(exist_ok=True)
    n = 1
    while (audio / f"vo_{vname}_v{n}.mp3").exists(): n += 1
    dest = audio / f"vo_{vname}_v{n}.mp3"
    dest.write_bytes(requests.get(urls[0], timeout=180).content)
    meta = {"voice": vname, "voice_id": voice, "model": model, "speed": speed, "stability": stability,
            "text": text, "shots": [{"id": i, "text": t} for i, t in parts],
            "result": rj, "credits": d.get("creditsConsumed", "?"), "at": time.strftime("%Y-%m-%dT%H:%M")}
    (audio / f"vo_{vname}_v{n}.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    print(f"  ✓ {dest.relative_to(out)} · {meta['credits']} credits · timing keys: {[k for k in rj.keys() if k != 'resultUrls']}")
    sb = json.load(open(sb_path))
    sb.setdefault("vo_versions", []).append({"file": str(dest.relative_to(out)), "voice": vname, "model": model,
                                             "speed": speed, "credits": meta["credits"], "at": meta["at"]})
    json.dump(sb, open(sb_path, "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    try: main()
    except requests.exceptions.ConnectionError as e:
        sys.exit(f"Error: could not reach KIE ({e}).")
