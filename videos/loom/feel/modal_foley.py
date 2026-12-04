"""Video-to-audio foley with MMAudio (large_44k_v2) on Modal. NOT RUN YET: waiting on the user's approval to run external GitHub code.
  python3 -m feel.modal_foley segments     -> segments.json + seg/NN.mp4 (640x360, no audio)   [local, safe]
  modal run feel/modal_foley.py --work DIR  -> foley/NN-sK.flac                                  [only after approval]"""
import json, os, subprocess, sys
try:
    import modal
except ImportError:
    modal = None
NEG = "music, melody, singing, speech, talking"
if modal is not None:
    app = modal.App("studio-foley")
    hf = modal.Volume.from_name("studio-hf-cache", create_if_missing=True)
    img = (modal.Image.debian_slim(python_version="3.11").apt_install("git", "ffmpeg")
        .pip_install("torch==2.5.1", "torchaudio==2.5.1", "torchvision==0.20.1", index_url="https://download.pytorch.org/whl/cu121")
        .run_commands("git clone https://github.com/hkunlp/MMAudio /mm", "cd /mm && pip install -e .")
        .pip_install("soundfile"))
    @app.function(image=img, gpu=["A10G", "L4", "L40S", "T4"], volumes={"/root/.cache/huggingface": hf}, timeout=3600, retries=0, max_containers=1)
    def foley(jobs):
        """jobs: [{id, video: bytes, prompt, dur, seeds: [int]}] -> [{id, seed, flac: bytes}]. Follows the repo's demo.py flow."""
        import io, tempfile, torch, torchaudio
        from pathlib import Path
        sys.path.insert(0, '/mm'); os.chdir('/mm')
        from mmaudio.eval_utils import ModelConfig, all_model_cfg, generate, load_video
        from mmaudio.model.flow_matching import FlowMatching
        from mmaudio.model.networks import get_my_mmaudio
        from mmaudio.model.utils.features_utils import FeaturesUtils
        dev = 'cuda'; dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
        cfg: ModelConfig = all_model_cfg['large_44k_v2']; cfg.download_if_needed(); seq = cfg.seq_cfg
        net = get_my_mmaudio(cfg.model_name).to(dev, dtype).eval(); net.load_weights(torch.load(cfg.model_path, map_location=dev, weights_only=True))
        fm = FlowMatching(min_sigma=0, inference_mode='euler', num_steps=25)
        fu = FeaturesUtils(tod_vae_ckpt=cfg.vae_path, synchformer_ckpt=cfg.synchformer_ckpt, enable_conditions=True, mode=cfg.mode,
                           bigvgan_vocoder_ckpt=cfg.bigvgan_16k_path, need_vae_encoder=False).to(dev, dtype).eval()
        out = []
        for j in jobs:
            with tempfile.NamedTemporaryFile(suffix='.mp4') as f:
                f.write(j['video']); f.flush(); vi = load_video(Path(f.name), j['dur'])
            clip = vi.clip_frames.unsqueeze(0); sync = vi.sync_frames.unsqueeze(0); dur = vi.duration_sec
            seq.duration = dur; net.update_seq_lengths(seq.latent_seq_len, seq.clip_seq_len, seq.sync_seq_len)
            for s in j['seeds']:
                rng = torch.Generator(device=dev); rng.manual_seed(int(s))
                with torch.inference_mode():
                    a = generate(clip, sync, [j['prompt']], negative_text=[NEG], feature_utils=fu, net=net, fm=fm, rng=rng, cfg_strength=4.5)
                b = io.BytesIO(); torchaudio.save(b, a.float().cpu()[0], seq.sampling_rate, format='flac'); out.append({'id': j['id'], 'seed': int(s), 'flac': b.getvalue()})
        return out
    @app.local_entrypoint()
    def main(work: str, seeds: str = "1,2"):
        segs = json.load(open(os.path.join(work, 'segments.json'))); os.makedirs(os.path.join(work, 'foley'), exist_ok=True)
        jobs = [{'id': s['id'], 'video': open(os.path.join(work, s['mp4']), 'rb').read(), 'prompt': s['prompt'], 'dur': s['t1'] - s['t0'], 'seeds': [int(x) for x in seeds.split(',')]} for s in segs]
        for r in foley.remote(jobs): open(os.path.join(work, 'foley', f"{r['id']}-s{r['seed']}.flac"), 'wb').write(r['flac'])
        print('foley written for', len(jobs), 'segments')
def segments():
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from feel.paths import FILM, DUR, CLIP, p
    shots = json.load(open(os.path.join(FILM, 'shots.json')))['shots']; ev = json.load(open(p('events.json')))
    cuts = sorted({0.0, DUR} | {round(s['start'], 3) for s in shots if 0 < s['start'] < DUR})
    pieces = []
    for a, b in zip(cuts, cuts[1:]):   # split any shot longer than 9 s evenly
        k = int(-(-(b - a) // 9.0)); pieces += [(a + (b - a) * i / k, a + (b - a) * (i + 1) / k) for i in range(k)]
    segs = []; cur = None
    for a, b in pieces:                # join short neighbours while they fit in 9 s
        if cur and b - cur[0] <= 9.0: cur = (cur[0], b)
        else:
            if cur: segs.append(cur)
            cur = (a, b)
    segs.append(cur); os.makedirs(p('seg'), exist_ok=True); out = []
    for i, (a, b) in enumerate(segs):
        here = [e for e in ev if e['t0'] < b and e['t1'] >= a]
        acts = [e['sound'].lower() for e in sorted(here, key=lambda e: (e['kind'] == 'air', -e['weight']))]
        prompt = ', '.join(dict.fromkeys(acts)) or 'silence'
        f = f'seg/{i:02d}.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{a:.3f}', '-i', CLIP, '-t', f'{b - a:.3f}', '-an', '-vf', 'scale=640:360', '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', p(f)], check=True)
        out.append({'id': f'{i:02d}', 't0': round(a, 3), 't1': round(b, 3), 'mp4': f, 'prompt': prompt})
        print(f'{i:02d} {a:7.2f} {b:7.2f} {b - a:5.2f}  {prompt[:90]}')
    json.dump(out, open(p('segments.json'), 'w'), indent=1)
if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'segments': segments()
