"""The eye, everywhere: where each named thing is in every frame of the film. An open-vocabulary detector (Grounding DINO) finds each thing from a word.
Output per frame and per thing: box and score. From this the system knows where a sound comes from (left to right), how far (size in frame), and how it moves.
  modal run feel/modal_where.py --frames DIR --what "llama. fence post." --out where.json"""
import modal
app = modal.App("studio-where")
hf = modal.Volume.from_name("studio-hf-cache", create_if_missing=True)
img = (modal.Image.debian_slim(python_version="3.11")
    .pip_install("torch==2.6.0", "torchvision==0.21.0", index_url="https://download.pytorch.org/whl/cu124")
    .pip_install("transformers==4.49.0", "accelerate", "scipy", "pillow", "numpy<2.3", "huggingface_hub", "protobuf>=5.29,<7"))
@app.function(image=img, gpu=["A10G", "L4", "L40S"], volumes={"/root/.cache/huggingface": hf}, timeout=3000, retries=0, max_containers=4, memory=16384)
def where(jpgs, what, box_thr=0.3):
    import torch, io, time
    from PIL import Image
    from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection
    t0 = time.time(); gp = AutoProcessor.from_pretrained("IDEA-Research/grounding-dino-base"); gm = AutoModelForZeroShotObjectDetection.from_pretrained("IDEA-Research/grounding-dino-base").to("cuda").eval(); out = []
    for b in jpgs:
        im = Image.open(io.BytesIO(b)).convert("RGB"); W, H = im.size
        with torch.no_grad():
            x = gp(images=im, text=what, return_tensors="pt").to("cuda"); y = gm(**x)
            r = gp.post_process_grounded_object_detection(y, x.input_ids, box_threshold=box_thr, text_threshold=0.25, target_sizes=[(H, W)])[0]
        best = {}
        for box, s, lab in zip(r["boxes"].tolist(), r["scores"].tolist(), r["labels"]):
            lab = str(lab).strip()
            if lab and (lab not in best or s > best[lab][1]): best[lab] = ([round(v / (W if i % 2 == 0 else H), 4) for i, v in enumerate(box)], round(float(s), 3))
        out.append(best)
    return out, round(time.time() - t0, 1), torch.cuda.get_device_name(0)
@app.local_entrypoint()
def main(frames: str, what: str, out: str, chunk: int = 480):
    import os, json
    fs = sorted(f for f in os.listdir(frames) if f.endswith(".jpg")); parts = [fs[i:i + chunk] for i in range(0, len(fs), chunk)]; res = {}; secs = 0; gpus = set()
    for p, (items, s, g) in zip(parts, where.map([[open(os.path.join(frames, f), "rb").read() for f in p] for p in parts], kwargs={"what": what})):
        secs += s; gpus.add(g)
        for f, it in zip(p, items): res[f] = it
    json.dump({"what": what, "frames": res, "gpu_seconds": secs, "gpus": sorted(gpus)}, open(out, "w")); print("frames", len(fs), "gpu seconds", secs, sorted(gpus))
