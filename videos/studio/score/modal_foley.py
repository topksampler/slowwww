"""Foley one-shots on Modal: TangoFlux makes N candidates per sound word, CLAP scores each against its description.
  modal run modal_foley.py --spec foley_spec.json --out DIR      (spec: {"word": {"prompt": ..., "clap": ..., "dur": s, "n": k}})
Writes DIR/<word>-<i>.wav and DIR/foley_scores.json. A10G, about a minute of GPU per word."""
import modal, io, json, os
app = modal.App("studio-foley")
hf = modal.Volume.from_name("studio-hf-cache", create_if_missing=True)
img = (modal.Image.debian_slim(python_version="3.11").apt_install("git", "ffmpeg")
       .pip_install("torch==2.6.0", "torchaudio==2.6.0", index_url="https://download.pytorch.org/whl/cu124")
       .pip_install("git+https://github.com/declare-lab/TangoFlux", "soundfile", "librosa")
       .pip_install("protobuf>=5.29,<7"))

@app.function(image=img, gpu="A10G", volumes={"/root/.cache/huggingface": hf}, timeout=1800, max_containers=1)
def foley(spec):
    import torch, soundfile as sf, numpy as np, librosa, time
    from tangoflux import TangoFluxInference
    from transformers import ClapModel, ClapProcessor
    t0 = time.time()
    tf = TangoFluxInference(name='declare-lab/TangoFlux', device='cuda')
    clap = ClapModel.from_pretrained("laion/larger_clap_general").cuda().eval(); proc = ClapProcessor.from_pretrained("laion/larger_clap_general")
    out = {}
    for word, s in spec.items():
        res = []
        for i in range(s.get('n', 6)):
            torch.manual_seed(1000 + i); prompts = s.get('prompts') or [s['prompt']]; pr = prompts[i % len(prompts)]; gs = [3.5, 4.5, 6.0][(i // len(prompts)) % 3]
            try: a = tf.generate(pr, steps=s.get('steps', 50), duration=s.get('dur', 2.0), guidance_scale=gs)
            except TypeError: a = tf.generate(pr, steps=s.get('steps', 50) + i, duration=s.get('dur', 2.0))
            a = a.float().cpu().numpy()
            a = a.mean(0) if a.ndim == 2 else a
            a48 = librosa.resample(a, orig_sr=44100, target_sr=48000)
            inp = proc(text=[s['clap']], audios=[a48], sampling_rate=48000, return_tensors='pt', padding=True)
            with torch.no_grad():
                o = clap(**{k: v.cuda() for k, v in inp.items()})
                sim = torch.nn.functional.cosine_similarity(o.audio_embeds, o.text_embeds).item()
            b = io.BytesIO(); sf.write(b, a, 44100, format='WAV'); res.append({'i': i, 'clap': round(sim, 4), 'prompt': pr, 'gs': gs, 'wav': b.getvalue()})
        out[word] = res
    return out, round(time.time() - t0, 1)

@app.local_entrypoint()
def main(spec: str, out: str):
    cfg = json.load(open(spec)); os.makedirs(out, exist_ok=True)
    res, secs = foley.remote(cfg); scores = {}
    for w, rs in res.items():
        for r in rs:
            open(os.path.join(out, f"{w}-{r['i']}.wav"), 'wb').write(r['wav'])
        scores[w] = [{'i': r['i'], 'clap': r['clap'], 'prompt': r['prompt'], 'gs': r['gs']} for r in rs]
    json.dump({'scores': scores, 'gpu_seconds': secs}, open(os.path.join(out, 'foley_scores.json'), 'w'), indent=1)
    print('foley done', secs, 's')
