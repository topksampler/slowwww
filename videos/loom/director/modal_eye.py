"""The picture department's eye: a vision model looks at two frames of every shot and says what is there. One container, cheap GPU."""
import modal
app = modal.App("studio-eye")
hf = modal.Volume.from_name("studio-hf-cache", create_if_missing=True)
img = (modal.Image.debian_slim(python_version="3.11")
    .pip_install("torch==2.6.0", "torchvision==0.21.0", index_url="https://download.pytorch.org/whl/cu124")
    .pip_install("transformers==4.49.0", "accelerate", "pillow", "numpy<2.3", "huggingface_hub", "protobuf>=5.29,<7"))
ASK = ("These are two frames from one shot of a film: the first early in the shot, the second late. "
       "Answer in exactly three lines.\nSEE: who or what is on screen and what they are doing, in one or two plain sentences. Do not guess names.\n"
       "CHANGE: what is different in the second frame, in one short sentence, or 'nothing'.\nMOOD: the feeling the shot gives from the light, the faces and the movement, in a few words.")
@app.function(image=img, gpu=["A10G", "L4", "L40S"], volumes={"/root/.cache/huggingface": hf}, timeout=1800, retries=0, max_containers=1)
def describe(shots):
    import torch, io
    from PIL import Image
    from transformers import Qwen2_5_VLForConditionalGeneration, AutoProcessor
    name = "Qwen/Qwen2.5-VL-7B-Instruct"
    model = Qwen2_5_VLForConditionalGeneration.from_pretrained(name, torch_dtype=torch.float16, device_map="cuda").eval()
    proc = AutoProcessor.from_pretrained(name, min_pixels=256 * 28 * 28, max_pixels=448 * 28 * 28); out = []
    for imgs in shots:
        ims = [Image.open(io.BytesIO(b)).convert("RGB") for b in imgs]
        msg = [{"role": "user", "content": [{"type": "image"} for _ in ims] + [{"type": "text", "text": ASK}]}]
        text = proc.apply_chat_template(msg, tokenize=False, add_generation_prompt=True)
        x = proc(text=[text], images=ims, return_tensors="pt").to("cuda")
        with torch.no_grad(): g = model.generate(**x, max_new_tokens=140, do_sample=False)
        out.append(proc.batch_decode(g[:, x.input_ids.shape[1]:], skip_special_tokens=True)[0].strip())
    return out
@app.local_entrypoint()
def main(dirs: str):
    import json, os, time
    t = time.time(); jobs = []; keys = []
    for d in dirs.split(','):
        S = json.load(open(os.path.join(d, 'shots.json')))['shots']
        for s in S:
            jobs.append([open(os.path.join(d, 'frames', f"shot-{s['n']:03d}-{k}.jpg"), 'rb').read() for k in 'ab']); keys.append((d, s['n']))
    res = describe.remote(jobs); by = {}
    for (d, n), r in zip(keys, res): by.setdefault(d, {})[n] = r
    for d, v in by.items(): json.dump(v, open(os.path.join(d, 'seen.json'), 'w'), indent=1)
    print('described', len(res), 'shots in', round(time.time() - t), 's')
