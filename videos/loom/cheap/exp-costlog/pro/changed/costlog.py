import fnmatch
import json
import os
import sys
from datetime import date

PRICES = {
    "deepseek-flash": (0.14, 0.28),
    "deepseek-chat": (0.27, 1.10),
}

_PATTERNS = ("costs*.jsonl", "*cost*.jsonl", "sample-*.jsonl")


def _matches(name):
    return any(fnmatch.fnmatch(name, pat) for pat in _PATTERNS)


def _day(obj):
    raw = obj.get("at", obj.get("t"))
    if raw is None:
        return "unknown"
    s = str(raw)
    return s[:10] if s else "unknown"


def _model(obj):
    m = obj.get("model")
    return "unknown" if m is None else str(m)


def _usd(obj, model):
    if "usd" in obj:
        try:
            return float(obj["usd"])
        except (TypeError, ValueError):
            return 0.0
    tokens = obj.get("tokens")
    if (
        isinstance(tokens, (list, tuple))
        and len(tokens) == 2
        and model in PRICES
    ):
        try:
            inp, out = float(tokens[0]), float(tokens[1])
        except (TypeError, ValueError):
            return 0.0
        in_price, out_price = PRICES[model]
        return inp * in_price / 1_000_000 + out * out_price / 1_000_000
    return 0.0


def _what(obj):
    if "what" in obj:
        return str(obj["what"])
    agent = obj.get("agent")
    note = obj.get("note")
    if agent is not None and note is not None:
        return f"{agent}: {note}"
    if agent is not None:
        return str(agent)
    if note is not None:
        return str(note)
    return ""


def normalize(obj, file):
    model = _model(obj)
    return {
        "day": _day(obj),
        "model": model,
        "usd": _usd(obj, model),
        "what": _what(obj),
        "file": file,
    }


def scan(root):
    records = []
    bad = 0
    for dirpath, _dirs, filenames in os.walk(root):
        for name in filenames:
            if not _matches(name):
                continue
            path = os.path.join(dirpath, name)
            with open(path, encoding="utf-8") as fh:
                for lineno, line in enumerate(fh, 1):
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        obj = json.loads(line)
                    except json.JSONDecodeError:
                        bad += 1
                        continue
                    if not isinstance(obj, dict):
                        continue
                    rec = normalize(obj, path)
                    records.append((rec["day"], path, lineno, rec))
    records.sort(key=lambda t: (t[0], t[1], t[2]))
    return [t[3] for t in records], bad


def add(path, model, usd, what, day=None):
    if usd < 0:
        raise ValueError("usd must be non-negative")
    if day is None:
        day = date.today().isoformat()
    line = {"at": day, "model": model, "usd": usd, "what": what}
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(line) + "\n")


def summary(records):
    total = 0.0
    by_model = {}
    by_day = {}
    for rec in records:
        total += rec["usd"]
        by_model[rec["model"]] = by_model.get(rec["model"], 0.0) + rec["usd"]
        by_day[rec["day"]] = by_day.get(rec["day"], 0.0) + rec["usd"]
    return {
        "total": round(total, 4),
        "by_model": {k: round(v, 4) for k, v in by_model.items()},
        "by_day": {k: round(v, 4) for k, v in by_day.items()},
        "count": len(records),
    }


def _print_report(records, bad):
    s = summary(records)
    counts = {}
    for rec in records:
        counts[rec["model"]] = counts.get(rec["model"], 0) + 1
    items = sorted(s["by_model"].items(), key=lambda kv: (-kv[1], kv[0]))
    lines = [
        f"{model}  ${spend:.4f}  {counts[model]}" for model, spend in items
    ]
    lines.append(f"TOTAL  ${s['total']:.4f}  {s['count']}")
    if bad > 0:
        lines.append(f"bad lines: {bad}")
    print("\n".join(lines))


def _run_add(args):
    if not args:
        return 2
    path = args[0]
    opts = {}
    i = 1
    while i < len(args):
        key = args[i]
        if key in ("--model", "--usd", "--what", "--day"):
            if i + 1 >= len(args):
                return 2
            opts[key[2:]] = args[i + 1]
            i += 2
        else:
            return 2
    if "model" not in opts or "usd" not in opts or "what" not in opts:
        return 2
    try:
        usd = float(opts["usd"])
    except ValueError:
        return 2
    try:
        add(path, opts["model"], usd, opts["what"], opts.get("day"))
    except ValueError:
        return 2
    return 0


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        return 2
    cmd = args[0]
    if cmd == "report":
        if len(args) != 2:
            return 2
        records, bad = scan(args[1])
        _print_report(records, bad)
        return 0
    if cmd == "add":
        return _run_add(args[1:])
    return 2


if __name__ == "__main__":
    sys.exit(main())
