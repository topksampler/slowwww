# Reproduce (from /tmp/w/remotion/src)
npm i                                   # remotion/@remotion/cli/@remotion/paths/@remotion/fonts 4.0.543, react 19
node gen-events.mjs ../events.json      # event times from src/timing.mjs + src/words.json (same code the scene uses)
npx remotion render src/index.ts Cast ../raw.mp4 --browser-executable /opt/pw-browsers/chromium \
  --muted --codec h264 --pixel-format yuv420p --crf 18 --concurrency 4
cd .. && ffmpeg -y -i raw.mp4 -frames:v 999 -an -c:v libx264 -pix_fmt yuv420p -r 30 -crf 18 \
  -movflags +faststart picture.mp4      # 999 frames = 33.300 s (33.312 is not a whole frame at 30 fps)
# one still: npx remotion still src/index.ts Cast out.png --frame=244 --browser-executable /opt/pw-browsers/chromium
