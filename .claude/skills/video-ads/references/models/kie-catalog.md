# KIE model catalogue for video ads

Checked 2026-11-21 from KIE's public pages (kie.ai/pricing and each model page). **Prices move. Re-check before quoting a cost gate if this is more than a few weeks old.** 1 credit ≈ $0.005. Failed tasks cost 0.

## API shape (all models below unless noted)

- `POST https://api.kie.ai/api/v1/jobs/createTask` with `{"model": "<id>", "input": {...}, "callBackUrl": "..."}` and `Authorization: Bearer $KIE_API_KEY`. Returns `taskId`.
- Poll `GET /api/v1/jobs/recordInfo?taskId=…`: `waiting → queuing → generating → success | fail`. Results are in `resultJson.resultUrls`, and the record carries `creditsConsumed`.
- Errors come back as HTTP 200 with an error `code` in the body, so always check `code`. Result files expire after 14 days, so download them immediately. Rate limit: 20 new jobs per 10s.
- Balance (free): `GET /api/v1/chat/credit`.
- Veo 3.1 uses the same endpoint: `model: "veo-3-1"`, with the tier in `input.model` (`veo3_lite` / `veo3_fast` / `veo3`).

## Talking head / lip-sync (still image + audio → video)

Output follows the input image's aspect ratio, so feed a 9:16 portrait. The product must already be in the creator's hands or on their body in the still.

| Model id | Res | Max length | Credits/s | $/s |
|---|---|---|---|---|
| `kling/ai-avatar-standard` | 720p | 300s | 10.1 | 0.0505 |
| `kling/ai-avatar-pro` | 1080p, 48fps | 300s | 20.2 | 0.101 |
| `infinitalk/from-audio` | 480p / 720p | 15s | 3 / 12 | 0.015 / 0.06 |
| `omnihuman-2-0` | 720p | 300s | 14 | 0.07 (set `enable_watermark:false`) |
| `omnihuman-1-5` | 720/1080 | <60s | 27 | 0.135 (unverified) |
| `wan/2-2-a14b-speech-to-video-turbo` | ≤720p | ~7.5s | 12 | 0.06 |
| `ltx/2-5-fast-audio-to-video` | 720/1080/1440 | 20s | 10.8 / 15.6 / 22.8 | |

## Image-to-video (b-roll, product, motion)

| Model id | Inputs | Length / 9:16 | Price |
|---|---|---|---|
| `veo-3-1` (`veo3_lite` / `veo3_fast` / `veo3`) | first frame, first+last frame, 1–3 reference images (Lite and Fast); background audio always on | 4/6/8s, 720p–4K, 9:16 yes | per clip at 720p: 30 / 60 / 250 cr ($0.15 / $0.30 / $1.25); 1080p +5 cr |
| `kling-3.0/video` | first/last frame, multi-shot up to 5, elements, `sound` toggle | 3–15s, 9:16 yes | cr/s: std 15.1, std+sound 22.7, pro 20.2, pro+sound 30.2, 4K 75.5 |
| `kling-4.0/keyframe-to-video` (+ reference and flash versions) | first + up to 8 middle + last frame | 3–30s, 9:16 yes | cr/s at 720p: 28.5; Flash 17 |
| `bytedance/seedance-2` (+ `-fast`, `-mini`) | first/last frame or up to 9 reference images; native audio | 4–15s, 9:16 yes | cr/s: 480p 19, 720p 41, 1080p 102; Fast 720p 24.8 (beta) |
| `google/gemini-omni-flash-1-2` | references, first/last frame; native speech and SFX | 3–15s, 9:16 yes | cr/s: 720p 9, 1080p 10 |
| Hailuo 2.3 / 02 | image-to-video | 6/10s | 2.3: 30 cr per 6s at 768p; 02 Pro 1080p: 9.5 cr/s |

Also listed, prices not checked in detail: Wan 2.6–3.0, LTX 2.5, PixVerse V6, Vidu Q4, Grok Imagine, Runway, Kling 2.x. **Not on KIE:** Sora 2, Hedra, sync.so.

## Voice / audio

| Model id | Price | Notes |
|---|---|---|
| `elevenlabs/text-to-speech-turbo-2-5` | ~6 cr per 1k characters (the pricing page's "from" figure) | up to 5k characters, 100+ voices, speed 0.7–1.2 |
| `elevenlabs/text-to-speech-multilingual-v2` | 12 cr per 1k characters | |
| `elevenlabs/text-to-dialogue-v3` | 14 cr per 1k characters | most expressive; multiple speakers |
| `elevenlabs/audio-isolation` | not checked | cleans a recorded VO |
| Suno V5.5 (`/suno-api/*`) | from 0.4 cr per request | music beds |

## Tested head to head (babybub, 2026-11-23, 10 image-to-video shots each)

| | Gemini Omni 1.2 Flash | Seedance 2.5 |
|---|---|---|
| 720p price | 9 cr/s | 63 cr/s |
| 10 shots, 53–54 s | 477 cr (+63 one redo) | 3,402 cr |
| Turnaround per clip | ~1 min | ~10 min |
| Output | 720×1280, 24 fps | 716×1284, 24 fps (adaptive) |
| Result | all 10 passed; 1 redo for a prompt fault | all 10 passed |
| Where it differed | softer, calmer motion | clearer deliberate action (shot 08 wedge tuck, shot 06 partner leaving frame); more facial movement than asked on shot 03 |

Verdict: Omni for illustration, animation and near-still plates. Seedance when a person must perform a specific action. Everything else about the two was indistinguishable at this shot type.

## Default picks for AI UGC, 9:16

- Talking shot: `kling/ai-avatar-standard` for drafts and `-pro` for the final. One take covers the whole VO, so there's no stitching.
- B-roll: `veo-3-1` / `veo3_fast` (60 cr per 8s). Use `kling-3.0/video` pro where the product must stay accurate (chain pendants, embroidery).
- VO: ElevenLabs v3 dialogue for a natural creator read. Turbo 2.5 for cheap drafts.
- Rough cost of a 30s UGC ad: Avatar Pro ~606 cr, plus 3 Veo Fast b-roll ~180 cr, plus VO ~10 cr, plus Nano Banana Pro start frames at 18 cr each. That's about 850 cr (~$4.25) before retries.

## Checked in use (2026-11-23)

- `google/gemini-omni-flash-1-2`: first-frame i2v via `first_frame_url`, `duration` 3–15, `aspect_ratio` 9:16, `resolution` 720p = 9 cr/s. Always generates its own audio (no off switch); mute in the edit.
- `bytedance/seedance-2-5`: first-frame i2v via `first_frame_url`, `duration` 4–30 (or -1 auto), `aspect_ratio` 9:16, `generate_audio` false available, `output_format` mp4. **First-frame tasks reject an explicit `aspect_ratio` (422): send `adaptive`; the clip follows the frame's ratio.** 480p 28 / 720p 63 / 1080p 158 / 4k 251 cr/s (beta pricing). Reference images and the first frame can't be combined.
- `elevenlabs/text-to-speech-multilingual-v2`: 12 cr per 1k chars confirmed (853 chars → 12 cr). Voice id `1wGbFxmAM3Fgw63G1zZJ` (listed as Allison) is rejected with "Invalid voice_id"; `EXAVITQu4vr4xnSDxMaL` (Sarah) works. `timestamps: true` returned no timing data in resultJson; transcribe the VO with Whisper for captions.
- `nano-banana-pro`: 18 cr at 2K 9:16 with up to 3 refs, ~60–90 s per image.
