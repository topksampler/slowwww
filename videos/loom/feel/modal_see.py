"""The eye, precise: find a named thing in every frame and cut it out exactly.
Two models side by side: an open-vocabulary detector (Grounding DINO) finds the thing from words, a segmenter (SAM) draws its outline from that box.
  modal run feel/modal_see.py --frames DIR --what "llama. alpaca. animal." --out masks.npz [--start 0 --end N --step 1]"""
import modal
app = modal.App("studio-see")
hf = modal.Volume.from_name("studio-hf-cache", create_if_missing=True)
img = (modal.Image.debian_slim(python_version="3.11")
    .pip_install("torch==2.6.0", "torchvision==0.21.0", index_url="https://download.pytorch.org/whl/cu124")
    .pip_install("transformers==4.49.0", "accelerate", "pillow", "numpy<2.3", "huggingface_hub", "protobuf>=5.29,<7"))
@app.function(image=img, gpu=["A10G", "L4", "L40S"], volumes={"/root/.cache/huggingface": hf}, timeout=3000, retries=0, max_containers=1, memory=16384)
def see(jpgs, what, box_thr=0.3):
    import torch, io, numpy as np, time
    from PIL import Image
    from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection, SamModel, SamProcessor
    t0 = time.time(); dev = "cuda"
    gp = AutoProcessor.from_pretrained("IDEA-Research/grounding-dino-base"); gm = AutoModelForZeroShotObjectDetection.from_pretrained("IDEA-Research/grounding-dino-base").to(dev).eval()
    sp = SamProcessor.from_pretrained("facebook/sam-vit-large"); sm = SamModel.from_pretrained("facebook/sam-vit-large").to(dev).eval()
    load = time.time() - t0; out = []
    for b in jpgs:
        im = Image.open(io.BytesIO(b)).convert("RGB"); W, H = im.size
        with torch.no_grad():
            x = gp(images=im, text=what, return_tensors="pt").to(dev); y = gm(**x)
            r = gp.post_process_grounded_object_detection(y, x.input_ids, box_threshold=box_thr, text_threshold=0.25, target_sizes=[(H, W)])[0]
        if len(r["boxes"]) == 0: out.append(None); continue
        k = int(torch.argmax(r["scores"])); box = [float(v) for v in r["boxes"][k]]; score = float(r["scores"][k]); label = r["labels"][k] if "labels" in r else ""
        with torch.no_grad():
            s = sp(im, input_boxes=[[box]], return_tensors="pt").to(dev); o = sm(**s)
            masks = sp.image_processor.post_process_masks(o.pred_masks.cpu(), s["original_sizes"].cpu(), s["reshaped_input_sizes"].cpu())[0][0]; best = int(torch.argmax(o.iou_scores[0, 0]))
        m = masks[best].numpy().astype(np.uint8)
        out.append({"box": box, "score": score, "label": str(label), "mask": np.packbits(m).tobytes(), "shape": m.shape})
    return {"items": out, "load_s": round(load, 1), "infer_s": round(time.time() - t0 - load, 1), "gpu": torch.cuda.get_device_name(0)}
@app.local_entrypoint()
def main(frames: str, what: str, out: str, start: int = 0, end: int = 0, step: int = 1):
    import os, json, numpy as np, time
    fs = sorted(f for f in os.listdir(frames) if f.endswith(".jpg")); fs = fs[start:(end or len(fs)):step]; t = time.time()
    r = see.remote([open(os.path.join(frames, f), "rb").read() for f in fs], what)
    masks = {}; meta = []
    for f, it in zip(fs, r["items"]):
        if it is None: meta.append({"f": f, "found": False}); continue
        h, w = it["shape"]; masks[f] = np.unpackbits(np.frombuffer(it["mask"], np.uint8))[:h * w].reshape(h, w).astype(bool); meta.append({"f": f, "found": True, "box": it["box"], "score": it["score"], "label": it["label"]})
    np.savez_compressed(out, **masks); json.dump({"meta": meta, "gpu": r["gpu"], "load_s": r["load_s"], "infer_s": r["infer_s"], "wall_s": round(time.time() - t)}, open(out.replace(".npz", ".json"), "w"))
    print("frames", len(fs), "found", len(masks), r["gpu"], "load", r["load_s"], "infer", r["infer_s"])
