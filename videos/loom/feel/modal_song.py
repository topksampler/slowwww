"""Composer on Modal: MusicGen-melody arranges our own synth sketch window by window.
The synth (music.py, the episode genome) fixes key, harmony and tempo; MusicGen gives it real instruments and feel from a text prompt.
  modal run modal_music.py --jobs jobs.json --out DIR    jobs: [{"id", "prompt", "melody": path to 32 kHz mono wav, "dur": s}]
Writes DIR/<id>.wav (32 kHz) and DIR/music_gpu.json."""
import modal, io, json, os
app = modal.App("feel-song")
hf = modal.Volume.from_name("studio-hf-cache", create_if_missing=True)
img = (modal.Image.debian_slim(python_version="3.11").apt_install("ffmpeg")
       .pip_install("torch==2.6.0", "torchaudio==2.6.0", index_url="https://download.pytorch.org/whl/cu124")
       .pip_install("transformers==4.46.3", "accelerate", "soundfile", "numpy<2.3", "librosa")
       .pip_install("protobuf>=5.29,<7"))

@app.function(image=img, gpu=["A10G","L40S","L4"], volumes={"/root/.cache/huggingface": hf}, timeout=3600, max_containers=1)
def compose(jobs, batch=4):
    import torch, soundfile as sf, numpy as np, time
    from transformers import AutoProcessor, MusicgenMelodyForConditionalGeneration
    t0 = time.time()
    proc = AutoProcessor.from_pretrained("facebook/musicgen-melody")
    model = MusicgenMelodyForConditionalGeneration.from_pretrained("facebook/musicgen-melody", torch_dtype=torch.float16).cuda().eval()
    out = {}
    for k in range(0, len(jobs), batch):
        js = jobs[k:k + batch]
        mels = [sf.read(io.BytesIO(j['melody']))[0].astype(np.float32) for j in js]
        inp = proc(audio=mels, sampling_rate=32000, text=[j['prompt'] for j in js], padding=True, return_tensors="pt")
        inp = {a: (b.cuda().half() if b.dtype.is_floating_point else b.cuda()) for a, b in inp.items()}
        n = int(max(j['dur'] for j in js) * 50) + 4
        torch.manual_seed(7 + k)
        with torch.no_grad():
            a = model.generate(**inp, do_sample=True, guidance_scale=3.0, max_new_tokens=n)
        for j, x in zip(js, a):
            b = io.BytesIO(); sf.write(b, x[0].float().cpu().numpy()[:int(j['dur'] * 32000)], 32000, format='WAV'); out[j['id']] = b.getvalue()
    return out, round(time.time() - t0, 1)

@app.local_entrypoint()
def main(jobs: str, out: str):
    js = json.load(open(jobs)); os.makedirs(out, exist_ok=True)
    for j in js: j['melody'] = open(j['melody'], 'rb').read()
    res, secs = compose.remote(js)
    for k, w in res.items(): open(os.path.join(out, k + '.wav'), 'wb').write(w)
    json.dump({'gpu_seconds': secs, 'n': len(res)}, open(os.path.join(out, 'music_gpu.json'), 'w'))
    print('music done', secs, 's')
