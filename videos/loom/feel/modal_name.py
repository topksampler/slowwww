"""The naming model: Qwen2.5-VL-7B-Instruct on Modal (transformers from pip, weights from Hugging Face), one container, cheap GPU.
  modal run feel/modal_name.py --jobs JOBS.json --out ANSWERS.json
JOBS.json: [{"id": str, "images": [jpg paths], "prompt": str, "max_new_tokens": int}]; ANSWERS.json: {id: text, "_meta": {...}}"""
import modal
app = modal.App("feel-namer")
hf = modal.Volume.from_name("studio-hf-cache", create_if_missing=True)
img = (modal.Image.debian_slim(python_version="3.11")
    .pip_install("torch==2.6.0", "torchvision==0.21.0", index_url="https://download.pytorch.org/whl/cu124")
    .pip_install("transformers==4.49.0", "accelerate", "pillow", "numpy<2.3", "huggingface_hub", "protobuf>=5.29,<7"))
@app.function(image=img, gpu=["A10G", "L4", "L40S"], volumes={"/root/.cache/huggingface": hf}, timeout=2400, retries=0, max_containers=1)
def name(jobs):
    import torch, io, time, os
    from PIL import Image
    from transformers import Qwen2_5_VLForConditionalGeneration, AutoProcessor
    t0 = time.time(); gpu = torch.cuda.get_device_name(0)
    mname = "Qwen/Qwen2.5-VL-7B-Instruct"
    model = Qwen2_5_VLForConditionalGeneration.from_pretrained(mname, torch_dtype=torch.float16, device_map="cuda").eval()
    proc = AutoProcessor.from_pretrained(mname, min_pixels=128 * 28 * 28, max_pixels=320 * 28 * 28); out = {}; t1 = time.time()
    for j in jobs:
        ims = [Image.open(io.BytesIO(b)).convert("RGB") for b in j['images']]
        msg = [{"role": "user", "content": [{"type": "image"} for _ in ims] + [{"type": "text", "text": j['prompt']}]}]
        text = proc.apply_chat_template(msg, tokenize=False, add_generation_prompt=True)
        x = proc(text=[text], images=ims, return_tensors="pt").to("cuda")
        with torch.no_grad(): g = model.generate(**x, max_new_tokens=j.get('max_new_tokens', 80), do_sample=False)
        out[j['id']] = proc.batch_decode(g[:, x.input_ids.shape[1]:], skip_special_tokens=True)[0].strip()
    out['_meta'] = {'gpu': gpu, 'load_s': round(t1 - t0, 1), 'infer_s': round(time.time() - t1, 1), 'n': len(jobs)}
    return out
@app.local_entrypoint()
def main(jobs: str, out: str):
    import json, time
    J = json.load(open(jobs)); t = time.time()
    for j in J: j['images'] = [open(f, 'rb').read() for f in j['images']]
    res = name.remote(J); res['_meta']['wall_s'] = round(time.time() - t, 1)
    json.dump(res, open(out, 'w'), indent=1); print('named', len(J), 'in', res['_meta'])
