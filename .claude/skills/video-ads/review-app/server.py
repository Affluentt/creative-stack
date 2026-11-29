#!/usr/bin/env python3
"""
review-app/server.py — local frame.io-style review page for a video-ads output folder.

Usage (from project root):
  python3 .claude/skills/video-ads/review-app/server.py brands/<brand>/generation/video-ads/<output-name> [--port 8765]

Serves index.html, the output folder's renders/ and edit/ (read-only), and accepts
POST /api/feedback to append notes to feedback/feedback_v<N>.json (N = current round, see
feedback/round.txt). GET /api/state lists the cuts (renders/cut_*.mp4) and their timelines.
Uses $CONDUCTOR_PORT when set. No dependencies beyond the standard library.
"""
import json, os, sys, time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else None
if not OUT or not OUT.exists(): sys.exit(__doc__)
PORT = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else int(os.environ.get("CONDUCTOR_PORT", "8765"))
FB = OUT / "feedback"; FB.mkdir(exist_ok=True)


def round_no():
    f = FB / "round.txt"
    return int(f.read_text().strip()) if f.exists() else 1


def state():
    cuts = []
    for mp4 in sorted((OUT / "renders").glob("cut_*.mp4")):
        tag = mp4.stem.split("_")[2] if mp4.stem.count("_") >= 2 else ""
        tl = OUT / "edit" / (f"timeline_{tag}.json" if tag else "timeline.json")
        cuts.append({"name": mp4.stem, "video": f"/renders/{mp4.name}", "timeline": f"/edit/{tl.name}" if tl.exists() else None})
    fbf = FB / f"feedback_v{round_no()}.json"
    notes = json.load(open(fbf)) if fbf.exists() else []
    return {"output": OUT.name, "round": round_no(), "cuts": cuts, "notes": notes}


class H(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def _json(self, obj, code=200):
        b = json.dumps(obj).encode(); self.send_response(code)
        self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        p = urlparse(self.path).path
        if p in ("/", "/index.html"): self.path = "/index.html"; return SimpleHTTPRequestHandler.do_GET(self)
        if p == "/api/state": return self._json(state())
        if p.startswith("/renders/") or p.startswith("/edit/"):
            f = (OUT / p.lstrip("/")).resolve()
            if not str(f).startswith(str(OUT)) or not f.is_file(): return self._json({"error": "not found"}, 404)
            self.directory = str(OUT); return SimpleHTTPRequestHandler.do_GET(self)
        return self._json({"error": "not found"}, 404)

    def do_POST(self):
        p = urlparse(self.path).path
        n = int(self.headers.get("Content-Length", "0")); body = json.loads(self.rfile.read(n) or b"{}")
        fbf = FB / f"feedback_v{round_no()}.json"
        notes = json.load(open(fbf)) if fbf.exists() else []
        if p == "/api/feedback":
            body.setdefault("id", f"n{int(time.time() * 1000)}"); body.setdefault("status", "open"); body["at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
            notes.append(body)
        elif p == "/api/feedback/update":
            for x in notes:
                if x.get("id") == body.get("id"): x.update({k: v for k, v in body.items() if k != "id"})
        elif p == "/api/feedback/delete":
            notes = [x for x in notes if x.get("id") != body.get("id")]
        else: return self._json({"error": "not found"}, 404)
        json.dump(notes, open(fbf, "w"), indent=1, ensure_ascii=False)
        return self._json({"ok": True, "count": len(notes)})

    def translate_path(self, path):
        base = getattr(self, "directory", None) or str(HERE)
        return str(Path(base) / path.lstrip("/"))


if __name__ == "__main__":
    os.chdir(HERE)
    print(f"review app for {OUT.name} → http://localhost:{PORT}  (feedback → {FB}/feedback_v{round_no()}.json)")
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
