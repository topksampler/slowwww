import React from "react";
import { Composition } from "remotion";
import { Scene } from "./Scene";
import { FPS } from "./timing.mjs";

export const RemotionRoot: React.FC = () => (
  <Composition
    id="Cast"
    component={Scene}
    durationInFrames={1000}
    fps={FPS}
    width={1920}
    height={1080}
  />
);
