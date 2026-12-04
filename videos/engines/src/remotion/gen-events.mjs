import fs from "node:fs";
import { buildFrames, FPS, ANCHORS } from "./src/timing.mjs";
const data = JSON.parse(fs.readFileSync(new URL("./src/words.json", import.meta.url)));
const F = buildFrames(data);
const ids = ANCHORS.map((a) => a[0]).filter((id) => id !== "note24");
const ev = ids.map((id) => ({ id, t: +(F[id] / FPS).toFixed(3) }));
fs.writeFileSync(process.argv[2] || "../events.json", JSON.stringify(ev, null, 2) + "\n");
console.log(ev);
