import React from "react";
import { AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/google-fonts/Poppins";
import { loadFont as loadCaveat } from "@remotion/google-fonts/Caveat";

const { fontFamily } = loadFont("normal", { weights: ["400", "600", "700", "800"], subsets: ["latin"] });
const { fontFamily: handFamily } = loadCaveat("normal", { weights: ["600", "700"], subsets: ["latin"] });

// A label is an editable on-screen word or phrase, positioned in 1080x1920 space.
// "marker" = handwritten, "pill" = a dark rounded pill (commands, paths, prices).
export type Label = { text: string; x: number; y: number; size?: number; style?: "marker" | "pill"; delay?: number; color?: string; rotate?: number };
export type Shot = {
  id: string; start: number; end: number; kind: "video" | "image" | "card"; src?: string; card?: string;
  purpose: string; vo: string; overlay?: Overlay | null; labels?: Label[]; motion: "push" | "reveal" | "none";
};
export type Timeline = {
  fps: number; width: number; height: number; duration: number;
  vo: { src: string };
  brand: { navy: string; coral: string; cream: string; white: string; font: string; label_font?: string };
  captions: { text: string; start: number; end: number }[];
  cta: { text: string; start: number };
  study_card: { title: string; meta: string; lines: string[] };
  shots: Shot[];
};

const sec = (s: number, fps: number) => Math.round(s * fps);

const Visual: React.FC<{ shot: Shot; tl: Timeline }> = ({ shot, tl }) => {
  const frame = useCurrentFrame(); const { fps } = useVideoConfig();
  const len = Math.max(1, sec(shot.end - shot.start, fps));
  const scale = shot.motion === "push" ? interpolate(frame, [0, len], [1.0, 1.06], { extrapolateRight: "clamp" }) : 1;
  const fade = interpolate(frame, [0, 6], [0, 1], { extrapolateRight: "clamp" });
  // "reveal": a whiteboard-style wipe, left to right over ~0.7 s, then a barely-there drift.
  const wipe = shot.motion === "reveal" ? interpolate(frame, [0, 20], [0, 100], { extrapolateRight: "clamp" }) : 100;
  const drift = shot.motion === "reveal" ? interpolate(frame, [0, len], [1.0, 1.015], { extrapolateRight: "clamp" }) : scale;
  if (shot.kind === "video" && shot.src) {
    return <OffthreadVideo src={staticFile(shot.src)} muted style={{ width: "100%", height: "100%", objectFit: "cover", opacity: fade }} />;
  }
  if (shot.kind === "image" && shot.src) {
    return <Img src={staticFile(shot.src)} style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${drift})`, opacity: shot.motion === "reveal" ? 1 : fade, clipPath: `inset(0 ${100 - wipe}% 0 0)` }} />;
  }
  if (shot.card === "study") return <StudyCard tl={tl} />;
  return <AbsoluteFill style={{ background: tl.brand.cream }} />;
};

const StudyCard: React.FC<{ tl: Timeline }> = ({ tl }) => {
  const frame = useCurrentFrame(); const { fps } = useVideoConfig();
  const push = interpolate(frame, [0, 6 * fps], [1, 1.05], { extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ background: "#F3F4F6", justifyContent: "center", alignItems: "center" }}>
      <div style={{ width: 920, background: "#fff", borderRadius: 18, padding: "56px 60px", boxShadow: "0 30px 80px rgba(0,0,0,0.12)", transform: `scale(${push})`, fontFamily }}>
        <div style={{ fontSize: 38, lineHeight: "48px", fontWeight: 700, color: "#111827", marginTop: 18 }}>{tl.study_card.title}</div>
        <div style={{ fontSize: 24, lineHeight: "34px", color: "#4B5563", marginTop: 16 }}>{tl.study_card.meta}</div>
        <div style={{ height: 2, background: "#E5E7EB", margin: "28px 0" }} />
        {tl.study_card.lines.map((l, i) => {
          const on = interpolate(frame, [i * 0.9 * fps, i * 0.9 * fps + 10], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
          return <div key={i} style={{ fontSize: 30, lineHeight: "42px", color: "#111827", opacity: on, marginTop: 8 }}>• {l}</div>;
        })}
      </div>
    </AbsoluteFill>
  );
};

export type Overlay = { path: string; arrow?: string; delay?: number };

const Spine: React.FC<{ overlay: Overlay; coral: string; navy: string }> = ({ overlay, coral, navy }) => {
  const frame = useCurrentFrame();
  const d0 = overlay.delay ?? 8;
  const draw = interpolate(frame, [d0, d0 + 32], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const arrowOn = interpolate(frame, [d0 + 28, d0 + 40], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  // Paths live in timeline.json (1080x1920 space) so they can be edited per frame without touching code.
  return (
    <svg viewBox="0 0 1080 1920" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
      <path d={overlay.path} fill="none" stroke={navy} strokeWidth={9} strokeLinecap="round" pathLength={1} strokeDasharray={`${draw} 1`} opacity={0.9} />
      {overlay.arrow ? <path d={overlay.arrow} fill="none" stroke={coral} strokeWidth={10} strokeLinecap="round" strokeLinejoin="round" opacity={arrowOn} /> : null}
    </svg>
  );
};

// Labels: each one pops in after its own delay (seconds from the shot start) and stays until the shot ends.
const Labels: React.FC<{ labels: Label[]; tl: Timeline }> = ({ labels, tl }) => {
  const frame = useCurrentFrame(); const { fps } = useVideoConfig();
  return (
    <AbsoluteFill>
      {labels.map((l, i) => {
        const from = sec(l.delay ?? 0.5, fps);
        const on = interpolate(frame - from, [0, 7], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        const pop = interpolate(frame - from, [0, 7], [0.85, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        if (frame < from) return null;
        const size = l.size ?? 64;
        const pill = l.style === "pill";
        return (
          <div key={i} style={{
            position: "absolute", left: l.x, top: l.y, opacity: on,
            transform: `scale(${pop}) rotate(${l.rotate ?? (pill ? 0 : -2)}deg)`, transformOrigin: "left center",
            fontFamily: pill ? "ui-monospace, Menlo, monospace" : handFamily,
            fontWeight: pill ? 600 : 700, fontSize: pill ? size * 0.78 : size, lineHeight: 1.1, whiteSpace: "nowrap",
            color: pill ? tl.brand.white : (l.color ?? tl.brand.navy),
            background: pill ? tl.brand.navy : "transparent",
            padding: pill ? "14px 30px" : 0, borderRadius: pill ? 16 : 0,
          }}>{l.text}</div>
        );
      })}
    </AbsoluteFill>
  );
};

const Captions: React.FC<{ tl: Timeline }> = ({ tl }) => {
  const frame = useCurrentFrame(); const { fps } = useVideoConfig(); const t = frame / fps;
  const cap = tl.captions.find((c) => t >= c.start && t < c.end);
  if (!cap) return null;
  const age = (t - cap.start) * fps;
  const pop = interpolate(age, [0, 4], [0.92, 1], { extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 300 }}>
      <div style={{ background: tl.brand.navy, color: tl.brand.white, fontFamily, fontWeight: 600, fontSize: 52, lineHeight: "64px", padding: "14px 34px", borderRadius: 22, transform: `scale(${pop})`, maxWidth: 900, textAlign: "center" }}>
        {cap.text}
      </div>
    </AbsoluteFill>
  );
};

const Cta: React.FC<{ tl: Timeline }> = ({ tl }) => {
  const frame = useCurrentFrame(); const { fps } = useVideoConfig();
  const from = sec(tl.cta.start, fps);
  if (frame < from) return null;
  const s = interpolate(frame - from, [0, 8], [0.8, 1], { extrapolateRight: "clamp" });
  const long = tl.cta.text.length > 18;          // URLs and long lines shrink to stay inside the safe width
  return (
    <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 170 }}>
      <div style={{ background: tl.brand.coral, color: tl.brand.white, fontFamily, fontWeight: 700, fontSize: long ? 38 : 56, padding: long ? "20px 44px" : "22px 64px", borderRadius: 999, transform: `scale(${s})`, maxWidth: 980, whiteSpace: "nowrap" }}>{tl.cta.text}</div>
    </AbsoluteFill>
  );
};

export const Ad: React.FC<Timeline> = (tl) => {
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ background: tl.brand.cream }}>
      {tl.shots.map((shot) => (
        <Sequence key={shot.id} from={sec(shot.start, fps)} durationInFrames={Math.max(1, sec(shot.end - shot.start, fps))} name={shot.id}>
          <AbsoluteFill><Visual shot={shot} tl={tl} /></AbsoluteFill>
          {shot.overlay ? <Spine overlay={shot.overlay} coral={tl.brand.coral} navy={tl.brand.navy} /> : null}
          {shot.labels && shot.labels.length ? <Labels labels={shot.labels} tl={tl} /> : null}
        </Sequence>
      ))}
      {tl.vo.src ? <Audio src={staticFile(tl.vo.src)} /> : null}
      <Captions tl={tl} />
      <Cta tl={tl} />
    </AbsoluteFill>
  );
};
