"""The sound model: a text-to-audio model on Modal through diffusers (pip), weights from Hugging Face; first choice cvssp/audioldm2-large.
The same container scores each clip with CLAP (laion/clap-htsat-unfused, transformers) against its class text, "music" and "speech",
and transcribes it with Whisper (openai/whisper-small, transformers) as a speech proxy.
  modal run feel/modal_sound.py --jobs JOBS.json --out DIR
JOBS.json: [{"id": str, "cls": str, "prompt": str, "negative": str, "seconds": float, "seeds": [int], "clap_text": str}]
DIR/<id>_s<seed>.flac (model rate), DIR/meta.json {clip: {id, cls, seed, sr, clap_cls, clap_music, clap_speech, whisper}, "_meta": {...}}
Jobs are sent one class at a time to one warm container; each class's results are written as they come back (a restart loses at most one class)."""
import modal
app = modal.App("feel-sound")
hf = modal.Volume.from_name("studio-hf-cache", create_if_missing=True)
img = (modal.Image.debian_slim(python_version="3.11")
    .pip_install("torch==2.4.1", index_url="https://download.pytorch.org/whl/cu124")
    .pip_install("diffusers==0.30.3", "transformers==4.44.2", "accelerate==0.34.2", "numpy<2", "scipy", "soundfile", "huggingface_hub<0.26", "librosa==0.10.2.post1"))
MODEL = "cvssp/audioldm2-large"
@app.cls(image=img, gpu=["A10G", "L4", "T4", "L40S"], volumes={"/root/.cache/huggingface": hf}, timeout=3600, retries=0, max_containers=1, scaledown_window=120)
class Sound:
    @modal.enter()
    def load(self):
        import torch, time
        from diffusers import AudioLDM2Pipeline
        from transformers import ClapModel, ClapProcessor, pipeline
        self.t0 = time.time(); self.gpu = torch.cuda.get_device_name(0)
        self.pipe = AudioLDM2Pipeline.from_pretrained(MODEL, torch_dtype=torch.float16).to("cuda")
        self.clap = ClapModel.from_pretrained("laion/clap-htsat-unfused").to("cuda").eval(); self.cproc = ClapProcessor.from_pretrained("laion/clap-htsat-unfused")
        self.asr = pipeline("automatic-speech-recognition", model="openai/whisper-small", device=0, torch_dtype=torch.float16)
        self.load_s = time.time() - self.t0
    @modal.method()
    def run(self, jobs, steps=100):
        import torch, io, time, numpy as np, soundfile as sf, librosa
        t1 = time.time(); out = {}
        for j in jobs:
            for s in j['seeds']:
                g = torch.Generator("cuda").manual_seed(int(s))
                a = self.pipe(j['prompt'], negative_prompt=j['negative'], num_inference_steps=steps, audio_length_in_s=float(j['seconds']),
                              num_waveforms_per_prompt=1, generator=g).audios[0].astype(np.float32)
                y48 = librosa.resample(a, orig_sr=16000, target_sr=48000)
                with torch.no_grad():
                    x = self.cproc(text=[j['clap_text'], 'music', 'speech'], audios=[y48], sampling_rate=48000, return_tensors="pt", padding=True).to("cuda")
                    o = self.clap(**x); ae = o.audio_embeds / o.audio_embeds.norm(dim=-1, keepdim=True); te = o.text_embeds / o.text_embeds.norm(dim=-1, keepdim=True)
                    sim = (ae @ te.T)[0].float().cpu().numpy()
                w = self.asr({"raw": a, "sampling_rate": 16000}, generate_kwargs={"language": "en", "task": "transcribe"})["text"].strip()
                b = io.BytesIO(); sf.write(b, a, 16000, format='FLAC'); key = f"{j['id']}_s{s}"
                out[key] = {'id': j['id'], 'cls': j['cls'], 'seed': int(s), 'sr': 16000, 'flac': b.getvalue(), 'clap_cls': float(sim[0]), 'clap_music': float(sim[1]),
                            'clap_speech': float(sim[2]), 'whisper': w}
        return {'clips': out, 'gpu': self.gpu, 'load_s': round(self.load_s, 1), 'run_s': round(time.time() - t1, 1), 'model': MODEL, 'steps': steps}
@app.local_entrypoint()
def main(jobs: str, out: str, steps: int = 100):
    import json, os, time
    J = json.load(open(jobs)); os.makedirs(out, exist_ok=True); mf = os.path.join(out, 'meta.json')
    meta = json.load(open(mf)) if os.path.exists(mf) else {}; runs = meta.setdefault('_meta', {}).setdefault('runs', [])
    done = {v['id'] for k, v in meta.items() if k != '_meta'}; todo = [j for j in J if j['id'] not in done]
    by = {}
    for j in todo: by.setdefault(j['cls'], []).append(j)
    S = Sound(); t = time.time(); first = True
    for c, js in by.items():
        tc = time.time(); r = S.run.remote(js, steps)
        for k, v in r['clips'].items():
            open(os.path.join(out, k + '.flac'), 'wb').write(v.pop('flac')); meta[k] = v
        runs.append({'cls': c, 'n': len(r['clips']), 'gpu': r['gpu'], 'load_s': r['load_s'] if first else 0, 'run_s': r['run_s'], 'wall_s': round(time.time() - tc, 1), 'model': r['model'], 'steps': r['steps']})
        first = False; json.dump(meta, open(mf, 'w'), indent=1); print(c, len(r['clips']), 'clips', r['gpu'], 'run', r['run_s'], 's', flush=True)
    print('total wall', round(time.time() - t, 1), 's')
