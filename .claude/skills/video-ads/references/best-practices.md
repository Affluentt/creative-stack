# Video ads: craft rules for every run

Read before writing a storyboard or any prompt. Rules get here only after the user approves them. Each one says why, so it can be dropped when the reason stops holding. Format-specific rules live in `formats/`, model quirks in `models/`.

## Before generating

- **Check the base image before anything else.** A person who looks fake in the still looks fake in every clip made from them. One image is cheap to redo; a batch of clips is not. (Approved 2026-11-23.)
- **Make it look recorded, not produced.** Ordinary light, a real room, a phone-on-a-tripod framing, visible skin texture. Studio polish is the loudest AI tell. (Approved 2026-11-23.)
- **Reuse the nearest golden example.** New shots of a type that already has an approved shot in `examples/` start from that prompt, refs and settings.

- **Render a stills-only animatic before buying any clip.** Start frames with a slow push, the real VO, captions and CTA. It costs nothing and shows script, pacing and layout problems while they are free to fix. (Approved 2026-11-24, from the babybub test.)

## Prompting

- **Never ask the image or video model to draw lines, arrows, labels or diagrams.** Generate the clean scene and add those marks in the edit as a separate, editable layer. Baked-in overlays land in the wrong place in stills and flicker in clips; drawn ones can be moved later. (Approved 2026-11-24: shots 02 and 05 of the babybub test failed three times this way and passed once the prompts had no diagram wording.)
- **Product shots open with the product.** The first sentence of the prompt describes the exact product (shape, material, texture, colour, any straps or hardware) and the references include a product-only close-up, not just lifestyle shots. Otherwise the model invents a plausible near-miss. (Approved 2026-11-24: shot 08 came back with a different pillow and strap until this was done.)
- **Less direction, more natural motion.** For talking shots the prompt is "Say this: [lines]. Speak with natural movements." Specifying blinks, gestures and beats overfits the motion and reads as puppetry. (Approved 2026-11-23.)
- **Tiny variation prompts.** When deriving a scene image from the base, say only what changes ("keep everything, hands open"). Anything more drifts the character. (Approved 2026-11-23.)

## Checking

- **Transcribe every talking clip and compare it with its lines.** Fail on a skipped line, a wrong or garbled word, or an unfinished sentence. One retry unchanged, then change the prompt for that scene and log why. Judging whether the delivery feels natural is a human call. (Approved 2026-11-23.)
- **Read keyframes of every clip** for extra fingers, product warping, text artefacts and lighting jumps before it goes on Paper.

## Voice and captions

- **Transcribe the generated VO for caption timings.** Don't rely on the TTS provider's timestamps; KIE's ElevenLabs route returns none. `faster-whisper` on the finished track gives word timings for captions, shot alignment and dead-air trimming. (Approved 2026-11-24.)
- **Generated images never spell.** Any product print, label or screen text in a generated frame will be garbled; keep it small enough to read as texture or cover it with a real asset in the edit.

## Choosing the video model

- **Default to the cheap model for animation and low-motion shots; reserve the expensive one for deliberate human action.** In the babybub test Gemini Omni 1.2 Flash (9 cr/s) and Seedance 2.5 (63 cr/s) were indistinguishable on 7 of 10 near-still shots. Seedance was clearer only where a person had to do something specific (reach back and tuck a wedge; a partner sliding out of frame). (The user's rule, 2026-11-24.)

## Editing

- **Trim dead air.** Shorten silences of 0.5s or more to about 0.3s using word timestamps. Silent pauses between stitched clips are what makes an AI ad feel assembled. The threshold is a setting. (Approved 2026-11-23.)
- **Cut flagged filler.** Filler sentences added to balance pacing are marked in the storyboard and removed in the edit, never left in.
- **Text lives in the edit.** Captions, price, CTA and any on-screen words are editable layers, never baked into generated clips.

## Feedback

- **Feedback is filed by shot and moment.** Every note names a shot or timestamp, what is wrong, and what was wanted. It is sorted into edit-only, VO change or regenerate-shot, and only the affected shot is touched.
- **Promote patterns, not taste.** A fix that would apply to the next video becomes a proposed rule here or in a format or model file, written up with its reason, and added only when the user agrees.
