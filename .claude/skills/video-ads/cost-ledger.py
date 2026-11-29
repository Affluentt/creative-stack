#!/usr/bin/env python3
"""
cost-ledger.py — credits spent on an output, from storyboard.json's version records.

Usage (from project root):
  python3 .claude/skills/video-ads/cost-ledger.py brands/<brand>/generation/video-ads/<output-name> [--usd 0.005]

Prints a per-shot table (frames, clips per model) and totals by category and model, and writes
cost-ledger.json beside the storyboard. Free; reads only local files.
"""
import json, sys
from collections import defaultdict
from pathlib import Path


def num(x):
    try: return float(x)
    except (TypeError, ValueError): return 0.0


def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    out = Path(sys.argv[1]).resolve(); usd = float(sys.argv[sys.argv.index("--usd") + 1]) if "--usd" in sys.argv else 0.005
    sb = json.load(open(out / "storyboard.json"))
    rows, by_model, by_cat = [], defaultdict(float), defaultdict(float)
    sf = sb.get("style_frame", {})
    for v in sf.get("versions", []):
        c = num(v.get("credits")); rows.append(("style-frame", "frame", v["model"], v["file"], c)); by_model[v["model"]] += c; by_cat["frames"] += c
    for s in sb["shots"]:
        for v in s.get("versions", []):
            c = num(v.get("credits")); kind = v.get("kind", "frame"); rows.append((s["id"], kind, v["model"], v["file"], c))
            by_model[v["model"]] += c; by_cat["frames" if kind == "frame" else "clips"] += c
    for v in sb.get("vo_versions", []):
        c = num(v.get("credits")); rows.append(("vo", "voice", v["model"], v["file"], c)); by_model[v["model"]] += c; by_cat["voice"] += c
    total = sum(r[4] for r in rows)
    print(f"{'shot':12}{'kind':7}{'model':34}{'file':34}{'credits':>8}")
    for r in rows: print(f"{r[0]:12}{r[1]:7}{r[2][:33]:34}{Path(r[3]).name[:33]:34}{r[4]:8.0f}")
    print("\nby category:", {k: round(v) for k, v in by_cat.items()})
    print("by model:   ", {k: round(v) for k, v in by_model.items()})
    print(f"TOTAL {total:.0f} credits ≈ ${total * usd:.2f}")
    # per-shot clip cost per model (the comparison table)
    comp = defaultdict(dict)
    for sid, kind, model, f, c in rows:
        if kind == "clip": comp[sid][model] = comp[sid].get(model, 0) + c
    json.dump({"rows": [dict(zip(("shot", "kind", "model", "file", "credits"), r)) for r in rows], "by_category": by_cat, "by_model": by_model,
               "clip_compare": comp, "total_credits": total, "total_usd": round(total * usd, 2)}, open(out / "cost-ledger.json", "w"), indent=1)


if __name__ == "__main__":
    main()
