"""Full-band sound source: TangoFlux (pip package, weights from Hugging Face), 44.1 kHz stereo. Several takes per sound, each scored by CLAP against its description
and against "music" and "speech", so the pick is made by a listener model and not by me.
  modal run feel/modal_tango.py --spec SPEC.json --out DIR     SPEC: {"name": {"prompt": str, "clap": str, "dur": s, "n": takes}}"""
import modal, io, json, os
app = modal.App("feel-tango")
hf = modal.Volume.from_name("studio-hf-cache", create_if_missing=True)
img = (modal.Image.debian_slim(python_version="3.11").apt_install("ffmpeg")
       .pip_install("torch==2.6.0", "torchaudio==2.6.0", index_url="https://download.pytorch.org/whl/cu124")
       .pip_install("tangoflux==0.1.0", "soundfile", "librosa")
       .pip_install("protobuf>=5.29,<7"))
@app.function(image=img, gpu=["A10G", "L40S", "L4"], volumes={"/root/.cache/huggingface": hf}, timeout=3000, max_containers=1, retries=0)
def make(spec):
    import torch, soundfile as sf, numpy as np, librosa, time
    from tangoflux import TangoFluxInference
    from transformers import ClapModel, ClapProcessor
    t0 = time.time(); tf = TangoFluxInference(name='declare-lab/TangoFlux', device='cuda')
    clap = ClapModel.from_pretrained("laion/larger_clap_general").cuda().eval(); proc = ClapProcessor.from_pretrained("laion/larger_clap_general"); out = {}
    for name, s in spec.items():
        res = []
        for i in range(s.get('n', 4)):
            torch.manual_seed(2000 + i); gs = [4.5, 3.5, 6.0, 4.5][i % 4]
            a = tf.generate(s['prompt'], steps=50, duration=float(s.get('dur', 4.0)), guidance_scale=gs).float().cpu().numpy()
            a = a if a.ndim == 2 else a[None]; m48 = librosa.resample(a.mean(0), orig_sr=44100, target_sr=48000)
            inp = proc(text=[s['clap'], 'music', 'speech'], audios=[m48], sampling_rate=48000, return_tensors='pt', padding=True)
            with torch.no_grad():
                o = clap(**{k: v.cuda() for k, v in inp.items()}); ae = o.audio_embeds / o.audio_embeds.norm(dim=-1, keepdim=True); te = o.text_embeds / o.text_embeds.norm(dim=-1, keepdim=True); sim = (ae @ te.T)[0].cpu().numpy()
            b = io.BytesIO(); sf.write(b, a.T, 44100, format='FLAC'); res.append({'i': i, 'gs': gs, 'clap': round(float(sim[0]), 4), 'music': round(float(sim[1]), 4), 'speech': round(float(sim[2]), 4), 'audio': b.getvalue()})
        out[name] = res
    return out, round(time.time() - t0, 1), torch.cuda.get_device_name(0)
@app.local_entrypoint()
def main(spec: str, out: str):
    cfg = json.load(open(spec)); os.makedirs(out, exist_ok=True); res, secs, gpu = make.remote(cfg); meta = {}
    for w, rs in res.items():
        for r in rs: open(os.path.join(out, f"{w}-{r['i']}.flac"), 'wb').write(r.pop('audio'))
        meta[w] = rs
    json.dump({'takes': meta, 'gpu_seconds': secs, 'gpu': gpu, 'spec': cfg}, open(os.path.join(out, 'meta.json'), 'w'), indent=1); print('done', secs, 's', gpu)
