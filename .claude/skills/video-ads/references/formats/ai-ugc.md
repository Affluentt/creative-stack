# Format: AI UGC / talking head

A creator speaking to camera about the product, as if they filmed it themselves on a phone. Read with `best-practices.md`. First approved 2026-11-23, informed by a public write-up of a script-to-video pipeline; written in our own words and adapted to swipe-led work.

## The base image

One still that every talking scene derives from. It sets the creator, the setting and the product in a single frame.

- Chest-up, vertical, the creator looking into the lens, product in hand or on the body where the camera can read it.
- A real place someone would record in: a bedroom, bathroom mirror, car seat, kitchen. Not a backdrop.
- Phone-camera look: ordinary room light, slight lens softness, honest skin (pores, oils, fine lines, uneven tone). Nothing retouched.
- Clothes, hair and jewellery exactly as they must stay for the whole ad. Fix the outfit here, it cannot change later.
- Generated with `nano-banana-pro` using the brand's locked model refs and the product refs. Goes on Paper and is approved on its own before any scene images.

## Scene images

One per talking scene, derived from the base image.

- Same person, clothes, light, camera angle and crop. Only hands, head angle or posture shift slightly.
- Prompt names the one change and nothing else.
- Purpose: cuts between scenes don't all return to the identical pose.
- Skip clip-extension features for continuity; colour and quality drift from the original. Derive from the base instead.

## Script splitting

- About 6 syllables per second of clip. Target 55–60 syllables for a 10s scene, scale down for shorter ones. Scenes can be different lengths.
- Split on complete sentences. A thought never crosses a cut.
- Short scene, next sentence too long? Add a one-line filler flagged for removal, rather than stretching or rushing a line.
- The split goes in `storyboard.json` as one scene per record, with `syllables`, `target_seconds` and `cut` on filler.

## Generating

- Prompt: "Say this: [scene lines]. Speak with natural movements."
- Voice route is decided per project after the M3 test: model speaks (Kling 4 / Gemini Omni / Seedance) or TTS + lip-sync (ElevenLabs + Kling Avatar). Record the choice and why in the project's storyboard.
- B-roll (product close-ups, wearing shots) are separate shots on image-to-video models, not talking scenes.

## Checking

- Transcript vs lines for every scene: complete, correct, finished. One retry, then a prompt change.
- Watch for: voice changing between scenes, hands morphing around the product, the product's logo or pendant shape drifting, lighting jumping between scenes.

## Editing

- Remove filler scenes' flagged sentences, trim silences ≥0.5s to ~0.3s, then assemble.
- Captions on by default for UGC (most viewers watch muted). Editable layers only.

## Brand-specific notes

- If the brand has a locked model for on-body shots, studio-lit source shots need re-staging into a real room with phone light while keeping the model's face and build.
- Small product details (pendants, chains, labels, textures) need a dedicated close-up shot; don't rely on the talking scene to show them.
