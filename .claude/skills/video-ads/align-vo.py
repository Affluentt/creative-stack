#!/usr/bin/env python3
"""
align-vo.py — transcribe a generated voiceover and align its words to the storyboard's shots.

Usage (from project root, with the video-ads venv):
  ~/.venvs/video-ads/bin/python .claude/skills/video-ads/align-vo.py brands/<brand>/generation/video-ads/<output-name> audio/vo_sarah_v1 [--model small]

Runs faster-whisper on <stem>.mp3 with word timestamps, then matches the transcript against
each shot's `vo` text in storyboard order (difflib on normalised words, so a misheard word or
a dropped article does not break the mapping). Writes <stem>.align.json:

  { "audio": "...mp3", "words": [{"w","s","e"}, ...],
    "shots": [{"id","start","end","dur","words":[...]}, ...] }

which trim-dead-air.py and build-timeline.py read. Free; local CPU only. The transcript is
also printed shot by shot so a skipped or garbled line is visible before anything is built.
"""
import difflib, json, re, sys
from pathlib import Path


def norm(w: str) -> str:
    return re.sub(r"[^a-z0-9']", "", w.lower())


def arg(flag, default=None):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else default


def main():
    if len(sys.argv) < 3: sys.exit(__doc__)
    out = Path(sys.argv[1]).resolve(); stem = out / sys.argv[2]
    mp3 = stem.with_suffix(".mp3")
    if not mp3.exists(): sys.exit(f"Error: {mp3} not found")
    sb = json.load(open(out / "storyboard.json"))
    shots = [(s["id"], s["vo"].strip()) for s in sb["shots"] if s.get("vo")]

    from faster_whisper import WhisperModel
    model = WhisperModel(arg("--model", "small"), device="cpu", compute_type="int8")
    hint = " ".join(t for _, t in shots)[:800]
    segments, _ = model.transcribe(str(mp3), word_timestamps=True, initial_prompt=hint, vad_filter=False)
    words = []
    for seg in segments:
        for w in seg.words or []:
            words.append({"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)})
    if not words: sys.exit("Error: no words transcribed")

    # Script tokens tagged by shot, ASR tokens; map shot boundaries through the diff opcodes.
    script_tok, owner = [], []
    for sid, text in shots:
        for t in text.split():
            n = norm(t)
            if n: script_tok.append(n); owner.append(sid)
    asr_tok = [norm(w["w"]) for w in words]
    sm = difflib.SequenceMatcher(a=script_tok, b=asr_tok, autojunk=False)
    a2b = {}
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1): a2b[i1 + k] = j1 + k
        elif tag == "replace":
            for k in range(i2 - i1): a2b[i1 + k] = min(j1 + k, j2 - 1)
        elif tag == "delete":
            for k in range(i2 - i1): a2b[i1 + k] = j1          # script word missing from ASR: snap to next ASR word
    # First script token of each shot → ASR index; shots run until the next shot's first index.
    firsts = []
    for i, sid in enumerate(owner):
        if i == 0 or owner[i - 1] != sid: firsts.append((sid, a2b.get(i, 0)))
    firsts = [(sid, max(idx, firsts[k - 1][1] + 1 if k else 0)) for k, (sid, idx) in enumerate(firsts)]
    aligned = []
    for k, (sid, idx) in enumerate(firsts):
        end_idx = firsts[k + 1][1] if k + 1 < len(firsts) else len(words)
        ws = words[idx:end_idx] or words[idx:idx + 1]
        aligned.append({"id": sid, "start": ws[0]["s"], "end": ws[-1]["e"], "dur": round(ws[-1]["e"] - ws[0]["s"], 2), "words": ws})

    dest = Path(f"{stem}.align.json")
    json.dump({"audio": mp3.name, "words": words, "shots": aligned}, open(dest, "w"), indent=1, ensure_ascii=False)
    ratio = sm.ratio()
    for a, (sid, text) in zip(aligned, shots):
        heard = " ".join(w["w"] for w in a["words"])
        flag = "" if difflib.SequenceMatcher(a=norm(text), b=norm(heard)).ratio() > 0.9 else "   <-- check"
        print(f"{sid:8} {a['start']:6.2f}-{a['end']:6.2f} ({a['dur']:4.1f}s)  {heard}{flag}")
    print(f"\n{len(words)} words · {words[-1]['e']:.1f}s · script/transcript match {ratio:.0%} · {dest.relative_to(out)}")


if __name__ == "__main__":
    main()
