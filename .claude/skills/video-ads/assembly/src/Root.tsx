import React from "react";
import { Composition, getInputProps } from "remotion";
import { Ad, Timeline } from "./Ad";

const fallback: Timeline = {
  fps: 30, width: 1080, height: 1920, duration: 5,
  vo: { src: "" }, brand: { navy: "#1C1C42", coral: "#EA5F54", cream: "#FFF5EF", white: "#FFFFFF", font: "Poppins" },
  captions: [], cta: { text: "Shop now", start: 0 }, shots: [],
  study_card: { title: "", meta: "", lines: [] },
};

export const Root: React.FC = () => {
  const props = getInputProps() as Partial<Timeline>;
  const tl: Timeline = { ...fallback, ...props };
  return (
    <Composition
      id="Ad"
      component={Ad}
      durationInFrames={Math.max(1, Math.round(tl.duration * tl.fps))}
      fps={tl.fps}
      width={tl.width}
      height={tl.height}
      defaultProps={tl}
    />
  );
};
