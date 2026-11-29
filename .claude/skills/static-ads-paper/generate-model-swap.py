#!/usr/bin/env python3
"""
generate-model-swap.py — put a product onto the brand's locked model via KIE (default: Nano Banana Pro; "model" in the spec may name any KIE jobs model, e.g. gpt-image-2-5-sunburst-image-to-image).

Usage (from project root):
  python3 .claude/skills/static-ads-paper/generate-model-swap.py brands/[brand]/generation/static-ads-paper/[output-name] --pose front

Reads model-swap.json from the output folder:
  {
    "output_name": "knit-sweater-on-model",
    "model_images":   ["…/jersey-03.jpg"],                       # the locked model, same pose family
    "product_images": ["…/knit-sweater-01.png", "…"],            # exact garment, front/back/detail
    "poses": {
      "front": { "model_image": "…-03.jpg", "prompt": "…", "aspect_ratio": "1:1" },
      …
    },
    "resolution": "2K"
  }

Unlike generate-blank-ad.py this does NOT append the no-text rule (garment graphics and
numbers must survive) and does NOT desaturate the result. Every run is a paid call:
state the cost and get approval before running it.
"""
import importlib.util, json, sys
from pathlib import Path

_here = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("gba", _here / "generate-blank-ad.py")
gba = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(gba)
requests = gba.requests


def main():
    gba._load_env()
    if len(sys.argv) < 2: sys.exit(__doc__)
    out = Path(sys.argv[1]); spec = json.load(open(out / "model-swap.json"))
    gba._headers()
    pose = sys.argv[sys.argv.index("--pose") + 1] if "--pose" in sys.argv else None
    poses = spec.get("poses", {})
    if not pose or pose not in poses: sys.exit(f"Error: pass --pose one of {sorted(poses)}")
    ps = poses[pose]
    name = spec.get("output_name", out.name)
    folder = f"creative-stack/{name}"

    files = [(Path(ps["model_image"]), "model (pose + look)")]
    for p in ps.get("product_images", spec.get("product_images", [])):   # a pose may override the product set
        files.append((Path(p), "product"))
    for p in ps.get("extra_images", []):
        files.append((Path(p), "extra"))
    for path, _ in files:
        if not path.exists(): sys.exit(f"Error: input not found: {path}")
    if len(files) > 16: sys.exit("Error: KIE accepts at most 16 input images.")

    urls = []
    for path, role in files:
        urls.append(gba.upload(path, folder)); print(f"  Image {len(urls)}: {role} ({path.name})")

    ratio = ps.get("aspect_ratio", spec.get("aspect_ratio", "1:1"))
    resolution = ps.get("resolution", spec.get("resolution", "2K"))
    model = ps.get("model", spec.get("model", "nano-banana-pro"))
    label = f"{name}-{pose}"
    print(f"\n{label} — model swap [{ratio} · {resolution}] {model}")
    if model == "nano-banana-pro":
        # KIE Nano Banana Pro (Gemini 3 Pro Image): up to 8 reference images, 18 credits at 1K/2K, 24 at 4K.
        if len(urls) > 8: sys.exit("Error: nano-banana-pro accepts at most 8 input images.")
        inp = {"prompt": ps["prompt"].strip(), "image_input": urls, "aspect_ratio": ratio,
               "resolution": resolution, "output_format": "png"}
    else:
        if ratio not in gba.EDIT_RATIOS: sys.exit(f"Error: aspect ratio {ratio} not supported.")
        inp = {"prompt": ps["prompt"].strip(), "aspect_ratio": ratio, "resolution": resolution,
               "background": "opaque", "input_urls": urls}
    d = gba.run_task(model, inp)
    result = json.loads(d.get("resultJson") or "{}").get("resultUrls") or []
    if not result: sys.exit("Error: KIE reported success but returned no image URL.")
    dest = gba._next(out, label)
    try:
        dest.write_bytes(requests.get(result[0], timeout=180).content)
    except BaseException:
        dest.unlink(missing_ok=True); raise
    print(f"  ✓ {dest.name} · {d.get('creditsConsumed', '?')} credits used")


if __name__ == "__main__":
    try: main()
    except requests.exceptions.ConnectionError as e:
        sys.exit(f"Error: could not reach KIE ({e}).")
