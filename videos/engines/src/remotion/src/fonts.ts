import { loadFont } from "@remotion/fonts";
import { staticFile } from "remotion";
// loadFont() wraps delayRender/continueRender, so no frame is captured before
// every face is ready (no fallback-font frames).
const faces = [
  { family: "Kalam", url: "Kalam-400.woff2", weight: "400" },
  { family: "Kalam", url: "Kalam-700.woff2", weight: "700" },
  { family: "Newsreader", url: "Newsreader-Italic.woff2", style: "italic" },
  { family: "Caveat Brush", url: "CaveatBrush.woff2" },
  { family: "JB Mono", url: "JetBrainsMono-Regular.ttf", weight: "400", format: "truetype" },
  { family: "JB Mono", url: "JetBrainsMono-Bold.ttf", weight: "700", format: "truetype" },
] as const;
for (const f of faces) {
  loadFont({
    family: f.family,
    url: staticFile(f.url),
    weight: "weight" in f ? f.weight : "400",
    style: "style" in f ? f.style : "normal",
  });
}
