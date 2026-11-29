#!/usr/bin/env python3
"""
generate-blank-ad.py — text-free ad plate via the KIE API (GPT Image 2.5 Sunburst).

Usage (from project root):
  python3 .claude/skills/static-ads-paper/generate-blank-ad.py brands/[brand]/generation/static-ads-paper/[output-name] --variant feed_4x5
  python3 .claude/skills/static-ads-paper/generate-blank-ad.py --credits    # free: show KIE credit balance

Reads spec.json from the output folder; uploads the reference (Image 1, optional),
product images and the product scale reference to KIE temporary storage (auto-deleted
after 3 days); creates a gpt-image-2-5-sunburst task; polls until it finishes; saves
[output-name]-[variant]-plate_vN.png desaturated to 90%. Without --variant it supports
legacy single-ratio specs and names output as before.

Needs KIE_API_KEY in .env at the project root. Optional spec keys: "resolution"
("1K" | "2K" | "4K", default "2K"), top-level or per variant. Every run is a paid call:
state the cost and get approval before running it.
"""
import json, os, sys, time
from pathlib import Path
try:
    import requests
    from PIL import Image, ImageEnhance
except ImportError as exc:
    sys.exit(f"Error: missing dependency '{exc.name}'. pip install -r requirements.txt")

API = "https://api.kie.ai/api/v1"
UPLOAD_HOSTS = [h for h in [os.environ.get("KIE_UPLOAD_BASE"), "https://api.kie.ai", "https://kieai.redpandaai.co"] if h]
EDIT_MODEL, TXT2IMG_MODEL = "gpt-image-2-5-sunburst-image-to-image", "gpt-image-2-5-sunburst-text-to-image"
EDIT_RATIOS = {"auto", "1:1", "3:2", "2:3", "4:3", "3:4", "5:4", "4:5", "16:9", "9:16", "2:1", "1:2", "3:1", "1:3", "21:9", "9:21"}
TXT_RATIOS = {"auto", "1:1", "3:2", "2:3", "4:3", "3:4", "16:9", "9:16", "21:9"}
POLL_SECONDS, TIMEOUT_SECONDS = 5, 900
NO_TEXT = (" Absolutely no typography anywhere in the image except the printed product packaging: "
           "no words, no letters, no numbers, no placeholder text, no lorem ipsum, no lines or "
           "bars that stand in for text. Reserved zones stay clean empty background.")

def _load_env():
    if os.environ.get("KIE_API_KEY"): return
    p = Path.cwd()
    for _ in range(5):
        f = p / ".env"
        if f.exists():
            for line in f.read_text().splitlines():
                if "=" in line and not line.strip().startswith("#"):
                    k, _, v = line.partition("="); os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
            return
        p = p.parent

def _headers():
    key = os.environ.get("KIE_API_KEY") or os.environ.get("KIE_KEY")
    if not key: sys.exit("Error: KIE_API_KEY not found. Add it to .env at the project root.")
    return {"Authorization": f"Bearer {key}"}

def _check(resp, what):
    try: body = resp.json()
    except ValueError: sys.exit(f"Error: {what} returned HTTP {resp.status_code}: {resp.text[:300]}")
    if resp.status_code != 200 or body.get("code") not in (200, None) or body.get("success") is False:
        sys.exit(f"Error: {what} failed (HTTP {resp.status_code}, code {body.get('code')}): {body.get('msg')}")
    return body

def credits():
    body = _check(requests.get(f"{API}/chat/credit", headers=_headers(), timeout=30), "credit check")
    return body.get("data")

def upload(path: Path, folder: str) -> str:
    last = None
    for host in UPLOAD_HOSTS:
        try:
            with open(path, "rb") as fh:
                r = requests.post(f"{host}/api/file-stream-upload", headers=_headers(), timeout=120,
                                  files={"file": (path.name, fh)}, data={"uploadPath": folder, "fileName": path.name})
            if r.status_code == 404: last = f"{host}: 404"; continue
            url = (_check(r, f"upload of {path.name}").get("data") or {}).get("downloadUrl")
            if url: return url
            last = f"{host}: no downloadUrl in response"
        except requests.RequestException as e:
            last = f"{host}: {e}"
    sys.exit(f"Error: could not upload {path.name} to KIE ({last}).")

def run_task(model: str, inp: dict) -> dict:
    body = _check(requests.post(f"{API}/jobs/createTask", headers=_headers(), timeout=60,
                                json={"model": model, "input": inp}), "createTask")
    task = body["data"]["taskId"]; print(f"  task {task} queued")
    start, state = time.time(), None
    while time.time() - start < TIMEOUT_SECONDS:
        time.sleep(POLL_SECONDS)
        d = _check(requests.get(f"{API}/jobs/recordInfo", headers=_headers(), params={"taskId": task}, timeout=30),
                   "recordInfo")["data"]
        if d.get("state") != state:
            state = d.get("state"); print(f"  … {state}")
        if state == "success": return d
        if state == "fail": sys.exit(f"Error: KIE task failed ({d.get('failCode')}): {d.get('failMsg')}")
    sys.exit(f"Error: KIE task {task} still '{state}' after {TIMEOUT_SECONDS}s. Check it later with recordInfo; do not re-run without approval.")

def _next(out: Path, stem: str) -> Path:
    n = 1
    while True:
        c = out / f"{stem}_v{n}.png"
        try:
            os.close(os.open(c, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)); return c
        except FileExistsError: n += 1

def main():
    _load_env()
    if "--credits" in sys.argv:
        print(f"KIE credits remaining: {credits()}"); return
    if len(sys.argv) < 2: sys.exit(__doc__)
    out = Path(sys.argv[1]); spec = json.load(open(out / "spec.json"))
    _headers()
    name = spec.get("output_name", out.name)
    variant = sys.argv[sys.argv.index("--variant") + 1] if "--variant" in sys.argv else None
    variants = spec.get("variants", {})
    if variant and variant not in variants:
        sys.exit(f"Error: variant '{variant}' is not declared in spec.json variants.")
    vs = variants.get(variant, {})
    ratio = vs.get("aspect_ratio", {"feed_4x5": "4:5", "fullscreen_9x16": "9:16"}.get(variant, spec.get("aspect_ratio", "3:4")))
    resolution = vs.get("resolution", spec.get("resolution", "2K"))
    prompt = vs.get("plate_prompt", spec["plate_prompt"]).strip() + NO_TEXT
    folder = f"creative-stack/{name}"

    files = []
    ref = spec.get("reference_image")
    if ref and spec.get("reference_image_for_generation", True):
        files.append((Path(ref), "reference"))
    elif ref:
        print(f"  Reference retained for review, omitted from generation ({Path(ref).name})")
    for p in spec.get("product_images", []):
        if not Path(p).exists(): sys.exit(f"Error: product image not found: {p}")
        files.append((Path(p), "product"))
    scale_ref = spec.get("product_scale_reference")
    if not scale_ref:
        sys.exit("Error: spec.json requires product_scale_reference: an approved image of the exact product in hand or on/against a body.")
    if not Path(scale_ref).exists(): sys.exit(f"Error: product scale reference not found: {scale_ref}")
    if ref and Path(scale_ref).resolve() == Path(ref).resolve() and spec.get("reference_image_for_generation", True):
        print(f"  Product scale reference: covered by reference ({Path(scale_ref).name})")
    else:
        files.append((Path(scale_ref), "product scale reference"))
    if len(files) > 16: sys.exit("Error: KIE accepts at most 16 input images.")

    urls = []
    for path, role in files:
        urls.append(upload(path, folder)); print(f"  Image {len(urls)}: {role} ({path.name})")

    model = EDIT_MODEL if urls else TXT2IMG_MODEL
    allowed = EDIT_RATIOS if urls else TXT_RATIOS
    if ratio not in allowed: sys.exit(f"Error: aspect ratio {ratio} is not supported by {model}.")
    label = f"{name}-{variant}" if variant else name
    print(f"\n{label} — plate [{ratio} · {resolution}] {model}")
    inp = {"prompt": prompt, "aspect_ratio": ratio, "resolution": resolution, "background": "opaque"}
    if urls: inp["input_urls"] = urls
    d = run_task(model, inp)
    result = json.loads(d.get("resultJson") or "{}").get("resultUrls") or []
    if not result: sys.exit("Error: KIE reported success but returned no image URL.")
    dest = _next(out, f"{label}-plate")
    try:
        dest.write_bytes(requests.get(result[0], timeout=180).content)
        # Static-ad imagery is consistently desaturated by 10% as a full-plate treatment.
        with Image.open(dest) as plate:
            ImageEnhance.Color(plate.convert("RGB")).enhance(0.9).save(dest)
    except BaseException: dest.unlink(missing_ok=True); raise
    print(f"  ✓ {dest.name} (90% saturation) · {d.get('creditsConsumed', '?')} credits used")

if __name__ == "__main__":
    try: main()
    except requests.exceptions.ProxyError as e:
        sys.exit(f"Error: network blocked by proxy ({e.request.url.split('/')[2] if e.request else 'KIE'}). Allow api.kie.ai and KIE's file hosts in your network settings, or run this from your own Terminal.")
    except requests.exceptions.ConnectionError as e:
        sys.exit(f"Error: could not reach KIE ({e}).")
