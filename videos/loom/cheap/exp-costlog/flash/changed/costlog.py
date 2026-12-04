"""Running cost log for AI and cloud spend."""

import argparse
import fnmatch
import json
import os
import sys
from datetime import date

PRICES = {
    "deepseek-flash": (0.14, 0.28),
    "deepseek-chat": (0.27, 1.10),
}

PATTERNS = ("costs*.jsonl", "*cost*.jsonl", "sample-*.jsonl")


def _day(rec):
    raw = rec.get("at") or rec.get("t")
    return str(raw)[:10] if raw else "unknown"


def _usd(rec, model):
    if rec.get("usd") is not None:
        try:
            return float(rec["usd"])
        except (TypeError, ValueError):
            return 0.0

    tokens = rec.get("tokens")
    if isinstance(tokens, list) and len(tokens) == 2 and model in PRICES:
        try:
            price_in, price_out = PRICES[model]
            cost = float(tokens[0]) * price_in + float(tokens[1]) * price_out
            return cost / 1_000_000
        except (TypeError, ValueError):
            return 0.0
    return 0.0


def _what(rec):
    if rec.get("what") is not None:
        return str(rec["what"])
    agent = rec.get("agent")
    note = rec.get("note")
    if agent is not None and note is not None:
        return f"{agent}: {note}"
    if agent is not None:
        return str(agent)
    if note is not None:
        return str(note)
    return ""


def normalise(rec, file=""):
    model = rec.get("model")
    model = str(model) if model is not None else "unknown"
    return {
        "day": _day(rec),
        "model": model,
        "usd": _usd(rec, model),
        "what": _what(rec),
        "file": file,
    }


def _matches(name):
    return any(fnmatch.fnmatch(name, pattern) for pattern in PATTERNS)


def scan(root):
    rows = []
    bad = 0

    if os.path.isfile(root):
        walks = [(os.path.dirname(root), [], [os.path.basename(root)])]
    else:
        walks = os.walk(root)

    for dirpath, dirnames, filenames in walks:
        dirnames.sort()
        for name in sorted(filenames):
            if not _matches(name):
                continue
            path = os.path.join(dirpath, name)
            try:
                with open(path, encoding="utf-8") as handle:
                    for lineno, line in enumerate(handle, 1):
                        if not line.strip():
                            continue
                        try:
                            data = json.loads(line)
                        except json.JSONDecodeError:
                            bad += 1
                            continue
                        if not isinstance(data, dict):
                            bad += 1
                            continue
                        rec = normalise(data, path)
                        rows.append((rec["day"], path, lineno, rec))
            except OSError:
                continue

    rows.sort(key=lambda row: (row[0], row[1], row[2]))
    return [row[3] for row in rows], bad


def add(path, model, usd, what, day=None):
    usd = float(usd)
    if usd < 0:
        raise ValueError("usd must be >= 0")

    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    record = {
        "at": day or date.today().isoformat(),
        "model": model,
        "usd": usd,
        "what": what,
    }
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")


def summary(records):
    total = 0.0
    by_model = {}
    by_day = {}
    for rec in records:
        usd = rec["usd"]
        total += usd
        by_model[rec["model"]] = by_model.get(rec["model"], 0.0) + usd
        by_day[rec["day"]] = by_day.get(rec["day"], 0.0) + usd

    return {
        "total": round(total, 4),
        "by_model": {key: round(value, 4) for key, value in by_model.items()},
        "by_day": {key: round(value, 4) for key, value in by_day.items()},
        "count": len(records),
    }


def _report(root):
    records, bad = scan(root)
    result = summary(records)

    counts = {}
    for rec in records:
        counts[rec["model"]] = counts.get(rec["model"], 0) + 1

    ranked = sorted(result["by_model"].items(), key=lambda item: item[1], reverse=True)
    for model, spend in ranked:
        print(f"{model}  ${spend:.4f}  {counts[model]}")
    print(f"TOTAL  ${result['total']:.4f}  {result['count']}")
    if bad:
        print(f"bad lines: {bad}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    report = commands.add_parser("report")
    report.add_argument("root")

    add_parser = commands.add_parser("add")
    add_parser.add_argument("path")
    add_parser.add_argument("--model", required=True)
    add_parser.add_argument("--usd", required=True, type=float)
    add_parser.add_argument("--what", required=True)
    add_parser.add_argument("--day")

    args = parser.parse_args(argv)

    if args.command == "report":
        return _report(args.root)

    try:
        add(args.path, args.model, args.usd, args.what, args.day)
    except ValueError as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
