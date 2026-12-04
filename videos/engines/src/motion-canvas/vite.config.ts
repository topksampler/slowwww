import {defineConfig} from 'vite';
import motionCanvasModule from '@motion-canvas/vite-plugin';
import ffmpegModule from '@motion-canvas/ffmpeg';
// both packages are CJS; vite's ESM interop wraps them in {default}
const motionCanvas = (motionCanvasModule as any).default ?? motionCanvasModule;
const ffmpeg = (ffmpegModule as any).default ?? ffmpegModule;

export default defineConfig({
  plugins: [
    motionCanvas({project: './project.ts', output: '../frames'}),
    ffmpeg(),
  ],
  server: {port: 9000, strictPort: true},
});
