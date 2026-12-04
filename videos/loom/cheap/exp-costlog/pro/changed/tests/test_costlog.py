import json
import os

import pytest

import costlog

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def write(path, *lines):
    os.makedirs(os.path.dirname(str(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + ("\n" if lines else ""))


def test_prices():
    assert costlog.PRICES["deepseek-flash"] == (0.14, 0.28)
    assert costlog.PRICES["deepseek-chat"] == (0.27, 1.10)


def test_normalize_at_and_t():
    rec = costlog.normalize({"at": "2026-11-11 07:17", "model": "m"}, "f")
    assert rec["day"] == "2026-11-11"
    rec = costlog.normalize({"t": "2026-11-05", "model": "m"}, "f")
    assert rec["day"] == "2026-11-05"


def test_normalize_defaults():
    rec = costlog.normalize({}, "f")
    assert rec["day"] == "unknown"
    assert rec["model"] == "unknown"
    assert rec["usd"] == 0.0
    assert rec["what"] == ""
    assert rec["file"] == "f"


def test_usd_from_tokens():
    rec = costlog.normalize(
        {"model": "deepseek-flash", "tokens": [1000000, 1000000]}, "f"
    )
    assert rec["usd"] == pytest.approx(0.42)
    rec = costlog.normalize(
        {"model": "unknown-model", "tokens": [1000000, 1000000]}, "f"
    )
    assert rec["usd"] == 0.0
    rec = costlog.normalize(
        {"model": "deepseek-flash", "tokens": [1000000, 1000000], "usd": 1.5}, "f"
    )
    assert rec["usd"] == 1.5


def test_what_rules():
    rec = costlog.normalize({"what": "w", "agent": "a", "note": "n"}, "f")
    assert rec["what"] == "w"
    rec = costlog.normalize({"agent": "a", "note": "n"}, "f")
    assert rec["what"] == "a: n"
    rec = costlog.normalize({"agent": "a"}, "f")
    assert rec["what"] == "a"
    rec = costlog.normalize({"note": "n"}, "f")
    assert rec["what"] == "n"


def test_scan_seed_files():
    records, bad = costlog.scan(ROOT)
    assert bad == 0
    assert len(records) == 18
    first, last = records[0], records[-1]
    assert first["day"] == "2026-11-05"
    assert first["what"] == "voice-higgs: diction A/B, 20 takes"
    assert os.path.basename(first["file"]) == "sample-b.jsonl"
    assert last["day"] == "2026-11-11"
    assert os.path.basename(last["file"]) == "sample-a.jsonl"
    arc = next(r for r in records if r["what"] == "director arc")
    assert arc["model"] == "deepseek-chat"
    assert arc["usd"] == pytest.approx(0.00188)
    assert os.path.basename(arc["file"]) == "sample-a.jsonl"
    days = [r["day"] for r in records]
    assert days == sorted(days)


def test_scan_matches_only_expected(tmp_path):
    write(tmp_path / "costs-a.jsonl", '{"at": "2026-11-01", "model": "m", "usd": 1}')
    write(tmp_path / "my-cost.jsonl", '{"at": "2026-11-02", "model": "m", "usd": 2}')
    write(tmp_path / "sample-x.jsonl", '{"at": "2026-11-03", "model": "m", "usd": 3}')
    write(tmp_path / "notes.jsonl", '{"at": "2026-11-04", "model": "m", "usd": 4}')
    write(tmp_path / "costs.txt", '{"at": "2026-11-05", "model": "m", "usd": 5}')
    os.makedirs(tmp_path / "sub", exist_ok=True)
    write(tmp_path / "sub" / "sample-y.jsonl", '{"at": "2026-11-06", "model": "m", "usd": 6}')
    records, bad = costlog.scan(str(tmp_path))
    assert bad == 0
    assert [r["usd"] for r in records] == [1, 2, 3, 6]


def test_scan_bad_and_blank_lines(tmp_path):
    write(
        tmp_path / "sample-bad.jsonl",
        "not json",
        "",
        "   ",
        '{"at": "2026-11-01", "model": "m", "usd": 1}',
        "{broken",
    )
    records, bad = costlog.scan(str(tmp_path))
    assert bad == 2
    assert len(records) == 1
    assert records[0]["usd"] == 1


def test_scan_empty_folder(tmp_path):
    records, bad = costlog.scan(str(tmp_path))
    assert records == []
    assert bad == 0


def test_add_appends_and_creates_parents(tmp_path):
    path = tmp_path / "nested" / "costs-2026.jsonl"
    costlog.add(str(path), "deepseek-chat", 0.1234, "hello", day="2026-11-10")
    with open(path, encoding="utf-8") as fh:
        line = json.loads(fh.readline())
    assert line == {"at": "2026-11-10", "model": "deepseek-chat", "usd": 0.1234, "what": "hello"}
    records, _ = costlog.scan(str(tmp_path))
    assert records[0]["usd"] == pytest.approx(0.1234)


def test_add_negative_usd_raises(tmp_path):
    with pytest.raises(ValueError):
        costlog.add(str(tmp_path / "x.jsonl"), "m", -1, "w")


def test_summary(tmp_path):
    write(
        tmp_path / "sample-s.jsonl",
        '{"at": "2026-11-01", "model": "a", "usd": 1.11111}',
        '{"at": "2026-11-01", "model": "a", "usd": 2.22222}',
        '{"at": "2026-11-02", "model": "b", "usd": 3.33333}',
    )
    records, _ = costlog.scan(str(tmp_path))
    s = costlog.summary(records)
    assert s["count"] == 3
    assert s["total"] == 6.6667
    assert s["by_model"] == {"a": 3.3333, "b": 3.3333}
    assert s["by_day"] == {"2026-11-01": 3.3333, "2026-11-02": 3.3333}


def test_cli_report(capsys, tmp_path):
    write(
        tmp_path / "sample-r.jsonl",
        '{"at": "2026-11-01", "model": "cheap", "usd": 0.1}',
        '{"at": "2026-11-01", "model": "pricey", "usd": 0.2}',
        '{"at": "2026-11-02", "model": "pricey", "usd": 0.3}',
        "garbage line",
    )
    assert costlog.main(["report", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    lines = out.splitlines()
    assert lines[0] == "pricey  $0.5000  2"
    assert lines[1] == "cheap  $0.1000  1"
    assert lines[2] == "TOTAL  $0.6000  3"
    assert lines[3] == "bad lines: 1"


def test_cli_add_and_bad_args(capsys, tmp_path):
    path = tmp_path / "costs-new.jsonl"
    assert costlog.main(["add", str(path), "--model", "m", "--usd", "1.5", "--what", "w"]) == 0
    assert costlog.main(["report", str(tmp_path)]) == 0
    assert "m  $1.5000  1" in capsys.readouterr().out
    assert costlog.main([]) == 2
    assert costlog.main(["report"]) == 2
    assert costlog.main(["add", str(path), "--usd", "1"]) == 2
    assert costlog.main(["add", str(path), "--model", "m", "--usd", "-1", "--what", "w"]) == 2
