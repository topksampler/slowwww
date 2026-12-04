# Reproduce (Manim Community 0.22.1, no LaTeX needed)

```bash
uv pip install --python /tmp/w/mvenv/bin/python fonttools brotli
/tmp/w/mvenv/bin/python /tmp/w/manim/src/make_fonts.py && fc-cache -f
cd /tmp/w/manim/src
/tmp/w/mvenv/bin/manim -qh -r 1920,1080 --fps 30 --media_dir /tmp/w/manim/media cast_scene.py CastScene
# writes /tmp/w/manim/events.json from the scene clock; then re-encode to the contract:
ffmpeg -y -i /tmp/w/manim/media/videos/cast_scene/1080p30/CastScene.mp4 \
  -vf "tpad=stop_mode=clone:stop_duration=1" -t 33.312 \
  -c:v libx264 -pix_fmt yuv420p -r 30 -crf 18 -an /tmp/w/manim/picture.mp4
```
