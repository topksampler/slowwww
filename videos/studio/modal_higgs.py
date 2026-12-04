import modal, io
app = modal.App("studio-voices")
hf = modal.Volume.from_name("studio-hf-cache", create_if_missing=True)
higgs_img = (modal.Image.debian_slim(python_version="3.11").apt_install("git", "ffmpeg")
    .pip_install("torch==2.6.0", "torchvision==0.21.0", "torchaudio==2.6.0", index_url="https://download.pytorch.org/whl/cu124")
    .run_commands("git clone https://github.com/boson-ai/higgs-audio.git /higgs && cd /higgs && grep -v -E '^(torch|torchvision|torchaudio)$' requirements.txt > req.txt && pip install -r req.txt && pip install --no-deps -e .")
    .pip_install("protobuf>=5.29,<7"))  # higgs requirements downgrade protobuf, which crashes Modal startup
@app.function(image=higgs_img, gpu="L40S", volumes={"/root/.cache/huggingface": hf}, timeout=3000, retries=0, max_containers=1)  # one call voices a whole part (up to ~100 beats)
def higgs(texts, scene, ref_wav=None, ref_text=None):
    import torch, soundfile as sf, numpy as np
    from boson_multimodal.serve.serve_engine import HiggsAudioServeEngine
    from boson_multimodal.data_types import ChatMLSample, Message
    from huggingface_hub import snapshot_download  # pin the pre-"transformers native" revisions that the repo code reads
    mp = snapshot_download("bosonai/higgs-audio-v2-generation-3B-base", revision="10840182ca4a")
    tp = snapshot_download("bosonai/higgs-audio-v2-tokenizer", revision="9d4988fbd4ad")
    eng = HiggsAudioServeEngine(mp, tp, device="cuda")
    sys = f"Generate audio following instruction.\n\n<|scene_desc_start|>\n{scene}\n<|scene_desc_end|>"
    outs = []
    for t in texts:
        msgs = [Message(role="system", content=sys)]
        if ref_wav:
            import base64
            from boson_multimodal.data_types import AudioContent
            msgs += [Message(role="user", content=ref_text), Message(role="assistant", content=AudioContent(raw_audio=base64.b64encode(ref_wav).decode(), audio_url="placeholder"))]
        msgs.append(Message(role="user", content=t))
        o = eng.generate(chat_ml_sample=ChatMLSample(messages=msgs),
                         max_new_tokens=2048, temperature=0.7, top_p=0.95, top_k=50, stop_strings=["<|end_of_text|>", "<|eot_id|>"])
        b = io.BytesIO(); sf.write(b, o.audio, o.sampling_rate, format="WAV"); outs.append(b.getvalue())
    return outs

@app.function(image=higgs_img, timeout=300, retries=0, max_containers=1)
def smoke():
    import google.protobuf, torch, boson_multimodal
    return f"protobuf {google.protobuf.__version__} torch {torch.__version__} ok"

@app.local_entrypoint()
def main(which: str = "both", jobs: str = ""):
    import time, os
    text = open('/tmp/claude-0/tts/sample.txt').read().strip() if os.path.exists('/tmp/claude-0/tts/sample.txt') else ''
    out = '/tmp/claude-0/tts/samples/'
    if which == "smoke": print(smoke.remote()); return
    if which == "batch":  # studio build: {"scene":..., "ref_audio":..., "ref_text":..., "jobs":[{"text","out"}]}
        import json
        cfg = json.load(open(jobs)); ref = open(cfg["ref_audio"], "rb").read() if cfg.get("ref_audio") else None
        wavs = higgs.remote([j["text"] for j in cfg["jobs"]], cfg.get("scene") or "A deep-voiced, commanding but warm teacher, excited about the idea, speaking to one student in a quiet room. Expressive, with natural pauses.", ref, cfg.get("ref_text"))
        for j, w in zip(cfg["jobs"], wavs): open(j["out"] + ".wav", "wb").write(w)
        print("higgs batch", len(wavs)); return
    if which == "refs":
        t = time.time(); scene = "A deep-voiced, commanding but warm teacher, excited about the idea, speaking to one student in a quiet room. Expressive, with natural pauses."
        for n in ["broom_salesman", "en_man"]:
            d = '/tmp/claude-0/tts/hrefs/' + n
            open(out + f'higgs-ref-{n}.wav', 'wb').write(higgs.remote([text], scene, open(d + '.wav', 'rb').read(), open(d + '.txt').read().strip())[0])
        print('higgs refs', round(time.time() - t), 's'); return
    if which == "deeper":
        t = time.time()
        deep = "A man with a very deep, low, resonant bass voice, commanding and warm, excited to teach one student in a quiet room. Slow enough to land each idea, with natural pauses."
        open(out + 'higgs-deeper-prompt.wav', 'wb').write(higgs.remote([text], deep)[0])
        ref = open('/tmp/claude-0/tts/refs/bm_george.wav', 'rb').read()
        rt = "I've always loved how a simple idea can explain so much. Let me show you something that changed the way I think about memory, step by step."
        open(out + 'higgs-deeper-george.wav', 'wb').write(higgs.remote([text], deep, ref, rt)[0])
        print('higgs deeper', round(time.time() - t), 's'); return
    if which in ("both", "higgs"):
        t = time.time()
        for i, scene in enumerate(["A deep-voiced, commanding but warm teacher, excited about the idea, speaking to one student in a quiet room. Expressive, with natural pauses.",
                                   "A very excited science YouTuber talking to camera in a quiet studio, animated and expressive."]):
            open(out + f'higgs-{i}.wav', 'wb').write(higgs.remote([text], scene)[0])
        print('higgs', round(time.time() - t), 's')
