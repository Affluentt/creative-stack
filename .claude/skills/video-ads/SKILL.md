---
name: video-ads
description: "Recreate any video ad format for a brand: shot-by-shot breakdown of a swipe, brand storyboard and script, per-shot KIE generation, editable Remotion assembly, and timestamped revision that regenerates only the shots that need it."
video_model: Gemini Omni 1.2 Flash (default) · Seedance 2.5 (deliberate human action)
image_model: Nano Banana Pro
group: Ads
summary: Reference-led video ads: breakdown on Paper, brand script, per-shot generation behind cost gates, editable cut, per-moment feedback
version: 0.1.0
outputs: [video-ads]
inboxes:
  video-ads/ad-references: Video ad swipes
requires: [KIE_API_KEY, ffmpeg, node]
optional: [~/.venvs/video-ads (PySceneDetect + faster-whisper; see requirements.txt), Paper MCP (boards for review)]
---

# Video Ads — swipe to editable cut

Take a video ad swipe (UGC, explainer, animation, skit, product, slideshow, any format),
break it into shots, remap it to the brand from `brands/<brand>/intelligence/`, generate
each shot through KIE behind a cost gate, assemble an editable cut, and revise from
feedback keyed to a shot or a moment. The sibling of `/static-ads-paper`; same truth rules.

Read first, every run: `references/best-practices.md`, the matching
`references/formats/<format>.md`, `references/models/kie-catalog.md`, and the brand's
`intelligence/`. The rules in `references/` were learned from runs and approved by the
user; add to them only the same way.

## Non-negotiables

- **The swipe gives structure only.** Pacing, shot types, hook pattern and format come
  from the swipe. Copy, product, people and claims never do. A person in the swipe is
  replaced, not cloned.
- **Truth comes from `intelligence/`.** Offers from `offers.md`, claims only where the
  brand files support them, compliance in `brand-voice.md` as a hard constraint. A
  figure the swipe quotes is not usable until it is verified and saved to the brand's
  `context-uploads/`.
- **No KIE spend without a stated cost and a yes.** Before each paid step, show the
  calls, credits and dollars, plus one retry per shot. Stills, voice and clips are
  separate gates.
- **Generated clips carry no text.** Captions, price, CTA, diagrams and labels are
  editable layers in the edit. Never ask the model to draw them.
- **The shot is the unit.** Everything is keyed by `shot-NN`; feedback, regeneration and
  versions target shots. Reruns increment (`shot-03_v2.png`, `shot-03_omni_v2.mp4`,
  `cut_v3_omni_9x16.mp4`); nothing is overwritten.
- **Work goes onto Paper.** Breakdown, script, frames, animatic, clips and cuts go on a
  Paper page as they exist, so the user reviews there.

## Setup (once per machine)

```bash
brew install ffmpeg
python3 -m venv ~/.venvs/video-ads && ~/.venvs/video-ads/bin/pip install -r .claude/skills/video-ads/requirements.txt
cd .claude/skills/video-ads/assembly && npm install
```

`KIE_API_KEY` in `.env` at the project root. Chat is plain language; every step ends with
a short summary and what the user does next.

## Output folder

```
brands/<brand>/generation/video-ads/
  ad-references/                 inbox: swipe .mp4 files
  <output-name>/
    source/                      swipe.mp4, keyframes/, transcript.json, breakdown.json
    script_v1.json               mirror or written script, per shot, with pace
    storyboard.json              the contract every later step reads (shots, prompts, refs, versions)
    frames/  clips/  audio/      shot-NN_vN.png · shot-NN_<model>_vN.mp4 · vo_<voice>_vN.mp3 (+ .align.json, .trim.*)
    edit/                        timeline_<model>.json + public/ (assets Remotion serves)
    renders/                     animatic_vN_9x16.mp4 · cut_vN_<model>_9x16.mp4 · stills/
    feedback/                    feedback_vN.json from the review app
    cost-ledger.json             credits by shot, model and category
```

## Pipeline

1. **Breakdown (free).** Copy the swipe into `source/`. `scenedetect` splits shots and
   saves three keyframes each; `faster-whisper` transcribes with word timings (pass the
   brand name as the initial prompt). Read the keyframe sheets and write
   `source/breakdown.json`: per shot, purpose, format, camera, action, VO, on-screen
   text, plus a `claims_to_check` list. Put one card per shot on Paper.
2. **Script (free).** Mirror (keep the beats, rewrite every line from the brand files),
   write (no usable VO: write from avatars, offers and voice to the swipe's rhythm), or
   no-swipe (brief only). Count syllables per shot against the swipe's pace. Show swipe
   line vs ours per shot on Paper. **Gate A:** the user approves breakdown and script.
3. **Storyboard.** Write `storyboard.json`: per shot the VO, a frame prompt and refs, a
   clip prompt and seconds, what is edit-built instead, and the models. Talking-head
   formats follow `references/formats/ai-ugc.md` (base image, pace split, per-scene
   variation). Optional edit fields the timeline reads: top-level `brand_colors`
   (navy/coral/cream/white/font/label_font), `cta` (`text`, `start`), `default_motion`
   (`push` | `reveal` | `none`) and `overlays`; per shot `motion` and `labels`
   (`[{text, x, y, size, style: marker|pill, delay, color, rotate}]` in 1080x1920 space).
4. **Frames (paid, cheap).** `generate-frame.py --shot style-01` first for any
   illustrated format; approve it before the rest. Then one frame per generated shot.
   Review each against its prompt; redo with a corrected prompt, never a blind retry.
   Frames go on Paper as they land.
5. **Voice (paid, pennies).** `generate-vo.py --voice sarah` for the whole script, one
   paragraph per shot. Transcribe it, align words to shots, `trim-dead-air.py`. Clip
   lengths come from the spoken timings.
6. **Animatic (free).** `build-timeline.py` with no `--clips`, render with Remotion.
   Check pace, captions, layout. **Gate B:** the user approves frames and the clip cost.
7. **Clips (paid).** `generate-clip.py --shot shot-NN --model <id>` in the background,
   one at a time; `clip-sheet.py` on each; put the row on Paper with a pass/fail note.
   Fail → one retry with a corrected prompt.
8. **Assemble.** `build-timeline.py --clips <tag>` then `npx remotion render` in
   `assembly/` with `--props` and `--public-dir`. Copy the cut to `~/Downloads/<brand>-video-test/`.
   `cost-ledger.py` for the totals.
9. **Review.** `review-app/server.py <output> --port 8765`: both cuts, shot-marked
   timeline, frame stepping, click-to-note with optional box. Notes land in
   `feedback/feedback_vN.json`. Sort each into edit-only (free), VO change (cheap) or
   regenerate shot (gated), apply, render `cut_vN+1`, mark resolved.

## Learning loop

After every round: log each note against its shot and the fix. If a fix would apply to
the next video, propose it as a rule with its reason; the user approves before it is
written to `references/best-practices.md`, a format file, a model file, or the brand's
`visual-guidelines.md`. One-off taste stays out. Approved shots with their exact prompt,
refs and model are the starting point for the same shot type next time.

## Scripts

All run from the project root with the output folder as the first argument.

| Script | Does |
|---|---|
| `generate-frame.py --shot <id>` | one start frame via Nano Banana Pro (18 cr) |
| `generate-vo.py --voice <name>` | whole-script VO via ElevenLabs on KIE (12 cr/1k chars) |
| `align-vo.py <out> audio/<stem>` | transcribe the VO and align words to shots → `<stem>.align.json` (run with the venv python) |
| `trim-dead-air.py audio/<stem>` | shorten silences ≥0.5 s to 0.3 s, shift alignment |
| `build-timeline.py [--clips <tag>]` | storyboard + alignment → `edit/timeline[_tag].json` |
| `generate-clip.py --shot <id> --model <id>` | one clip from the newest frame |
| `clip-sheet.py <mp4>` | five-frame review sheet (run with the venv python) |
| `cost-ledger.py` | credits by shot, model, category |
| `review-app/server.py` | local review page writing `feedback/` |
| `assembly/` | Remotion project: `Ad.tsx` (captions, cards, overlays, CTA) |
