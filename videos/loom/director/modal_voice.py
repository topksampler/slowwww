"""Voice performers on Modal. Each call takes a list of jobs and returns wav bytes. Cheap GPUs, one container, no retries.
  job (higgs):   {text, scene, ref: [[text, wav_bytes], ...] or [], chain: bool, seed, temperature}
  job (orpheus): {text, voice, seed, temperature}
In a chain, each job hears the take before it (same list order), so the delivery carries on instead of starting again."""
import modal, io
app = modal.App("studio-voices")
hf = modal.Volume.from_name("studio-hf-cache", create_if_missing=True)
higgs_img = (modal.Image.debian_slim(python_version="3.11").apt_install("git", "ffmpeg")
    .pip_install("torch==2.6.0", "torchvision==0.21.0", "torchaudio==2.6.0", index_url="https://download.pytorch.org/whl/cu124")
    .run_commands("git clone https://github.com/boson-ai/higgs-audio.git /higgs && cd /higgs && grep -v -E '^(torch|torchvision|torchaudio)$' requirements.txt > req.txt && pip install -r req.txt && pip install --no-deps -e .")
    .pip_install("protobuf>=5.29,<7"))
orph_img = (modal.Image.debian_slim(python_version="3.11").apt_install("ffmpeg")
    .pip_install("torch==2.6.0", index_url="https://download.pytorch.org/whl/cu124")
    .pip_install("transformers==4.49.0", "accelerate", "snac", "soundfile", "numpy<2.3", "huggingface_hub", "protobuf>=5.29,<7"))

@app.function(image=higgs_img, gpu="L40S", volumes={"/root/.cache/huggingface": hf}, timeout=2400, retries=0, max_containers=1)
def higgs_chains(chains):
    """chains: list of lists of jobs. Returns the same shape, wav bytes."""
    import torch, soundfile as sf, base64
    from boson_multimodal.serve.serve_engine import HiggsAudioServeEngine
    from boson_multimodal.data_types import ChatMLSample, Message, AudioContent
    from huggingface_hub import snapshot_download
    mp = snapshot_download("bosonai/higgs-audio-v2-generation-3B-base", revision="10840182ca4a")
    tp = snapshot_download("bosonai/higgs-audio-v2-tokenizer", revision="9d4988fbd4ad")
    eng = HiggsAudioServeEngine(mp, tp, device="cuda"); out = []
    aud = lambda w: Message(role="assistant", content=AudioContent(raw_audio=base64.b64encode(w).decode(), audio_url="placeholder"))
    for jobs in chains:
        res = []; prev = None; anchor = None
        for j in jobs:
            msgs = [Message(role="system", content=f"Generate audio following instruction.\n\n<|scene_desc_start|>\n{j['scene']}\n<|scene_desc_end|>")]
            refs = list(j.get('ref') or [])
            if not refs and anchor and j.get('chain'): refs = [anchor]          # a described voice: its first take becomes the voice
            if j.get('chain') and prev and all(prev is not r for r in refs): refs.append(prev)   # hear the line before this one
            for rt, rw in refs: msgs += [Message(role="user", content=rt), aud(rw)]
            msgs.append(Message(role="user", content=j['text']))
            torch.manual_seed(int(j.get('seed', 0)))
            o = eng.generate(chat_ml_sample=ChatMLSample(messages=msgs), max_new_tokens=2048, temperature=float(j.get('temperature', 0.7)), top_p=0.95, top_k=50,
                             stop_strings=["<|end_of_text|>", "<|eot_id|>"])
            b = io.BytesIO(); sf.write(b, o.audio, o.sampling_rate, format="WAV"); w = b.getvalue(); res.append(w)
            prev = (j['text'], w)
            if anchor is None: anchor = prev
        out.append(res)
    return out

@app.function(image=orph_img, gpu=["A10G", "T4", "L4", "L40S"], volumes={"/root/.cache/huggingface": hf}, timeout=2400, retries=0, max_containers=1)
def orpheus(jobs):
    import torch, numpy as np, soundfile as sf
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from snac import SNAC
    name = "unsloth/orpheus-3b-0.1-ft"
    tok = AutoTokenizer.from_pretrained(name); model = AutoModelForCausalLM.from_pretrained(name, torch_dtype=torch.float16).cuda().eval()
    snac = SNAC.from_pretrained("hubertsiuzdak/snac_24khz").cuda().eval(); out = []
    for j in jobs:
        ids = tok(f"{j['voice']}: {j['text']}", return_tensors="pt").input_ids
        ids = torch.cat([torch.tensor([[128259]]), ids, torch.tensor([[128009, 128260]])], dim=1).cuda()
        torch.manual_seed(int(j.get('seed', 0)))
        with torch.no_grad():
            g = model.generate(input_ids=ids, attention_mask=torch.ones_like(ids), max_new_tokens=2600, do_sample=True, temperature=float(j.get('temperature', 0.6)), top_p=0.95, repetition_penalty=1.1, eos_token_id=128258)
        g = g[0]; idx = (g == 128257).nonzero(as_tuple=True)[0]
        if len(idx): g = g[idx[-1] + 1:]
        g = g[g != 128258]; g = g[: (len(g) // 7) * 7] - 128266
        c = g.view(-1, 7)
        l1 = c[:, 0]; l2 = torch.stack([c[:, 1] - 4096, c[:, 4] - 4 * 4096], 1).flatten(); l3 = torch.stack([c[:, 2] - 2 * 4096, c[:, 3] - 3 * 4096, c[:, 5] - 5 * 4096, c[:, 6] - 6 * 4096], 1).flatten()
        ok = all(int(x.min()) >= 0 and int(x.max()) < 4096 for x in (l1, l2, l3)) if len(c) else False
        if not ok: out.append(None); continue
        with torch.no_grad(): a = snac.decode([l1[None], l2[None], l3[None]])[0, 0].float().cpu().numpy()
        b = io.BytesIO(); sf.write(b, a, 24000, format="WAV"); out.append(b.getvalue())
    return out

@app.function(image=orph_img, timeout=300, retries=0, max_containers=1)
def smoke():
    import google.protobuf, torch, transformers, snac
    return f"protobuf {google.protobuf.__version__} torch {torch.__version__} transformers {transformers.__version__} ok"

@app.local_entrypoint()
def main(which: str = "smoke", jobs: str = "", out: str = ""):
    import json, pickle, time
    if which == "smoke": print(smoke.remote()); return
    t = time.time(); cfg = pickle.load(open(jobs, 'rb'))
    res = higgs_chains.remote(cfg) if which == "higgs" else orpheus.remote(cfg)
    pickle.dump(res, open(out, 'wb')); print(which, 'done', round(time.time() - t), 's')
