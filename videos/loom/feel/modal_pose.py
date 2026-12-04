"""The eye, precise, part two: where each foot is. A detector finds the animal from words, an animal pose model (ViTPose++, AP-10K head) names 17 body points
including the four feet, each with its own confidence. Feet come out with identity (left front, right hind...), which outlines alone cannot give.
  modal run feel/modal_pose.py --frames DIR --what "llama." --out pose.json [--start 0 --end N]"""
import modal
app = modal.App("studio-pose")
hf = modal.Volume.from_name("studio-hf-cache", create_if_missing=True)
img = (modal.Image.debian_slim(python_version="3.11")
    .pip_install("torch==2.6.0", "torchvision==0.21.0", index_url="https://download.pytorch.org/whl/cu124")
    .pip_install("transformers==4.49.0", "accelerate", "scipy", "pillow", "numpy<2.3", "huggingface_hub", "protobuf>=5.29,<7"))
NAMES = ["eye_l", "eye_r", "nose", "neck", "tail", "shoulder_l", "elbow_l", "front_l", "shoulder_r", "elbow_r", "front_r", "hip_l", "knee_l", "hind_l", "hip_r", "knee_r", "hind_r"]
@app.function(image=img, gpu=["A10G", "L4", "L40S"], volumes={"/root/.cache/huggingface": hf}, timeout=3000, retries=0, max_containers=4, memory=16384)
def pose(jpgs, what, box_thr=0.3):
    import torch, io, time
    from PIL import Image
    from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection, VitPoseForPoseEstimation
    t0 = time.time(); dev = "cuda"
    gp = AutoProcessor.from_pretrained("IDEA-Research/grounding-dino-base"); gm = AutoModelForZeroShotObjectDetection.from_pretrained("IDEA-Research/grounding-dino-base").to(dev).eval()
    pp = AutoProcessor.from_pretrained("usyd-community/vitpose-plus-large"); pm = VitPoseForPoseEstimation.from_pretrained("usyd-community/vitpose-plus-large").to(dev).eval()
    out = []
    for b in jpgs:
        im = Image.open(io.BytesIO(b)).convert("RGB"); W, H = im.size
        with torch.no_grad():
            x = gp(images=im, text=what, return_tensors="pt").to(dev); y = gm(**x)
            r = gp.post_process_grounded_object_detection(y, x.input_ids, box_threshold=box_thr, text_threshold=0.25, target_sizes=[(H, W)])[0]
        if len(r["boxes"]) == 0: out.append(None); continue
        k = int(torch.argmax(r["scores"])); x0, y0, x1, y1 = [float(v) for v in r["boxes"][k]]; boxes = [[[x0, y0, x1 - x0, y1 - y0]]]
        with torch.no_grad():
            s = pp(im, boxes=boxes, return_tensors="pt").to(dev); o = pm(**s, dataset_index=torch.tensor([3], device=dev))      # 3 = AP-10K, four-legged animals
            res = pp.post_process_pose_estimation(o, boxes=boxes, threshold=0.0)[0][0]
        out.append({"box": [x0, y0, x1, y1], "score": float(r["scores"][k]), "pts": [[round(float(a), 1), round(float(b), 1), round(float(c), 3)] for (a, b), c in zip(res["keypoints"].cpu().tolist(), res["scores"].cpu().tolist())]})
    return out, round(time.time() - t0, 1), torch.cuda.get_device_name(0)
@app.local_entrypoint()
def main(frames: str, what: str, out: str, start: int = 0, end: int = 0, chunk: int = 400):
    import os, json, time
    fs = sorted(f for f in os.listdir(frames) if f.endswith(".jpg")); fs = fs[start:(end or len(fs))]; t = time.time()
    parts = [fs[i:i + chunk] for i in range(0, len(fs), chunk)]; res = {}; secs = 0; gpus = set()
    for p, (items, s, g) in zip(parts, pose.map([[open(os.path.join(frames, f), "rb").read() for f in p] for p in parts], kwargs={"what": what})):
        secs += s; gpus.add(g)
        for f, it in zip(p, items): res[f] = it
    json.dump({"names": NAMES, "frames": res, "gpu_seconds": secs, "gpus": sorted(gpus), "wall_s": round(time.time() - t)}, open(out, "w"))
    print("frames", len(fs), "found", sum(v is not None for v in res.values()), "gpu seconds", secs, sorted(gpus))
