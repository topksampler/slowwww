"""Picture build: session -> frames (in parallel shards, only changed frames drawn) -> video with the session's master.

  python3 build.py STUDIO_DIR SESSION_DIR OUT.mp4 [--shards 4] [--picture-only] [--from-video SESSION_DIR/picture.mp4]
--from-video reuses an existing picture (stream copy) and only replaces the sound.
"""
import sys, os, subprocess, json, shutil, time
def main():
    a = sys.argv; studio, ses, out = a[1], os.path.abspath(a[2]), a[3]; here = os.path.dirname(os.path.abspath(__file__)); master = os.path.join(ses, 'out', 'master.wav')
    aud = ['-c:a', 'aac', '-b:a', '256k', '-ar', '48000']
    if '--from-video' in a:
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', a[a.index('--from-video') + 1], '-i', master, '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', *aud, '-shortest', '-movflags', '+faststart', out], check=True); return
    n = int(a[a.index('--shards') + 1]) if '--shards' in a else 4; fd = os.path.join(ses, 'frames'); shutil.rmtree(fd, ignore_errors=True); t = time.time()
    ps = [subprocess.Popen(['node', os.path.join(here, 'render.js'), studio, ses, fd, str(i), str(n)], stdout=subprocess.PIPE, text=True) for i in range(n)]
    info = [json.loads(p.communicate()[0].strip().splitlines()[-1]) for p in ps]
    if any(p.returncode for p in ps): raise SystemExit('a render shard failed')
    print(json.dumps({'frames': sum(i['frames'] for i in info), 'drawn': sum(i['drawn'] for i in info), 'render_s': round(time.time() - t)}))
    pic = os.path.join(ses, 'picture.mp4')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', '30', '-i', os.path.join(fd, 'f%06d.jpg'), '-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-crf', '19', '-movflags', '+faststart', pic], check=True)
    shutil.rmtree(fd, ignore_errors=True)
    if '--picture-only' not in a:
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', pic, '-i', master, '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', *aud, '-shortest', '-movflags', '+faststart', out], check=True)
if __name__ == '__main__': main()
