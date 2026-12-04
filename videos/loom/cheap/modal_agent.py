"""A cheap worker: the OpenCode agent on a Modal CPU container, driven by DeepSeek. The planner writes a brief, this runs it in a workspace
kept on a Modal volume, and returns the transcript, the changed files and the token cost.
  modal run cheap/modal_agent.py --task TASK.txt --push DIR(optional, uploaded to /ws/NAME) --out OUT_DIR --model deepseek/deepseek-flash"""
import modal, os
app = modal.App("studio-cheap-agent")
ws = modal.Volume.from_name("studio-agent-ws", create_if_missing=True)
img = (modal.Image.debian_slim(python_version="3.11").apt_install("curl", "git", "ffmpeg", "ripgrep", "ca-certificates")
    .run_commands("curl -fsSL https://deb.nodesource.com/setup_20.x | bash - && apt-get install -y nodejs", "npm install -g opencode-ai@latest", "opencode --version")
    .pip_install("numpy", "scipy", "soundfile", "pyloudnorm", "pillow", "pytest"))
CFG = '{"$schema":"https://opencode.ai/config.json","permission":{"edit":"allow","bash":"allow","webfetch":"deny"},"autoupdate":false,"share":"disabled"}'
@app.function(image=img, cpu=2, memory=4096, volumes={"/ws": ws}, timeout=3600, secrets=[modal.Secret.from_dict({"DEEPSEEK_API_KEY": os.environ.get("DEEPSEEK_API_KEY", "")})], max_containers=1)
def work(task: str, model: str, files: dict, sub: str, minutes: int = 30):
    import subprocess, time, json, hashlib
    d = os.path.join("/ws", sub); os.makedirs(d, exist_ok=True)
    for rel, b in files.items():
        p = os.path.join(d, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(b)
    open(os.path.join(d, "opencode.json"), "w").write(CFG)
    def snap():
        o = {}
        for r, ds, fs in os.walk(d):
            ds[:] = [x for x in ds if x not in (".git", "__pycache__", "node_modules", ".opencode")]
            for f in fs:
                p = os.path.join(r, f)
                if os.path.getsize(p) < 3_000_000: o[os.path.relpath(p, d)] = hashlib.md5(open(p, "rb").read()).hexdigest()
        return o
    before = snap(); t = time.time()
    try:
        r = subprocess.run(["opencode", "run", "--print-logs", "--model", model, task], cwd=d, capture_output=True, text=True, timeout=minutes * 60, env=dict(os.environ, HOME="/root", CI="1"))
        out, err, rc = r.stdout, r.stderr, r.returncode
    except subprocess.TimeoutExpired as e:
        out, err, rc = (e.stdout or b"").decode(errors="ignore") if isinstance(e.stdout, bytes) else (e.stdout or ""), "TIMEOUT", -9
    after = snap(); changed = {k: open(os.path.join(d, k), "rb").read() for k, v in after.items() if before.get(k) != v and k != "opencode.json"}
    mods = subprocess.run(["opencode", "models"], cwd=d, capture_output=True, text=True, env=dict(os.environ, HOME="/root")).stdout; err = "MODELS: " + " ".join(x for x in mods.split() if "deepseek" in x) + " KEYLEN %d\n" % len(os.environ.get("DEEPSEEK_API_KEY", "")) + err
    stats = subprocess.run(["opencode", "stats"], cwd=d, capture_output=True, text=True, env=dict(os.environ, HOME="/root")).stdout
    ws.commit()
    return {"rc": rc, "stdout": out[-60000:], "stderr": err[-20000:], "seconds": round(time.time() - t), "changed": changed, "stats": stats[-4000:]}
@app.local_entrypoint()
def main(task: str, out: str, push: str = "", sub: str = "job", model: str = "deepseek/deepseek-flash", minutes: int = 30):
    import json
    files = {}
    if push:
        for r, ds, fs in os.walk(push):
            ds[:] = [x for x in ds if x != "__pycache__"]
            for f in fs:
                p = os.path.join(r, f)
                if os.path.getsize(p) < 3_000_000: files[os.path.relpath(p, push)] = open(p, "rb").read()
    res = work.remote(open(task).read(), model, files, sub, minutes); os.makedirs(out, exist_ok=True)
    for k, b in res.pop("changed").items():
        p = os.path.join(out, "changed", k); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(b)
    open(os.path.join(out, "transcript.txt"), "w").write(res["stdout"] + "\n--- stderr ---\n" + res["stderr"] + "\n--- stats ---\n" + res["stats"])
    print(json.dumps({k: res[k] for k in ("rc", "seconds")})); print(res["stdout"][-3000:]); print("STDERR", res["stderr"][-1500:]); print("STATS", res["stats"][-1500:])
