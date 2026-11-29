# Format: illustrated explainer + real b-roll

A voiceover-led ad with no on-camera speaker: flat illustration for the problem and mechanism, real-look phone footage for the product, a customer grid for proof, a product shot for the CTA. First built 2026-11-23 for the babybub test (13 shots, 52 s). Read with `best-practices.md`.

## Recipe

1. **Style frame first.** One illustration in the brand palette, approved on its own. Every illustrated shot references it and reuses the character. It can double as shot 01.
2. **One clean plate per shot** from Nano Banana Pro, 18 cr each, 9:16. No diagrams in the prompt; mirror the problem frame for the solution frame (same angle, fixed posture).
3. **Real-look shots**: candid phone-camera wording, a real room, ordinary light, the product described exactly and a product-only close-up among the refs.
4. **Edit-built shots** cost nothing: a study/press card, a 3×3 customer grid with slow drift, the catalog product photo with a push.
5. **VO once, whole script**, one paragraph per shot so the read pauses between shots. Transcribe it, align words to shots, trim silences ≥0.5 s to 0.3 s. Clip lengths come from the spoken timings (slot to the next shot's first word + 0.5 s, min 3–4 s).
6. **Animatic** from the stills before any clip spend.
7. **Clips** with simple motion prompts ("breathes slowly, hand presses gently, camera static"). Omni for illustration; Seedance only where someone acts.
8. **Assemble** in Remotion: clips muted, VO on top, caption pills from word timings, overlays drawn as SVG, CTA pill. Render 9:16.

## Cost of the babybub run

Frames 252 cr (14 incl. 3 redos) · VO 12 cr · Omni clips 540 cr → **≈ 800 cr (~$4) for a finished 52 s ad**. Seedance clips would have been 3,402 cr instead of 540.

## Watch for

- Diagram words anywhere in a prompt (lines, arrows, "dotted", "overlay").
- Prompts that say "lying on her side" without "facing the viewer, knees bent"; the model will put her on her back.
- Split-panel frames: the model may let an object cross the divider during the clip.
- Spoken VO running longer than the swipe; trimming dead air recovers 3–4 s on a 55 s read.
