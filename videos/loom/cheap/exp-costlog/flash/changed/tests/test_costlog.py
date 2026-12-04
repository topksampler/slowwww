import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import costlog

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "seed"
if not SEED.is_dir():
    SEED = ROOT


def write(root, name, *lines):
    path = Path(root) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def run_cli(*args):
    return subprocess.run(
        [sys.executable, str(Path(costlog.__file__)), *args],
        capture_output=True,
        text=True,
    )


@pytest.mark.parametrize(
    "data, day",
    [
        ({"at": "2026-11-11 07:17"}, "2026-11-11"),
        ({"t": "2026-11-05"}, "2026-11-05"),
        ({}, "unknown"),
    ],
)
def test_day(data, day):
    assert costlog.normalise(data)["day"] == day


def test_defaults_and_file():
    rec = costlog.normalise({}, "some/file.jsonl")
    assert rec == {
        "day": "unknown",
        "model": "unknown",
        "usd": 0.0,
        "what": "",
        "file": "some/file.jsonl",
    }


@pytest.mark.parametrize(
    "data, what",
    [
        ({"what": "w", "agent": "a", "note": "n"}, "w"),
        ({"agent": "a", "note": "n"}, "a: n"),
        ({"agent": "a"}, "a"),
        ({"note": "n"}, "n"),
        ({}, ""),
    ],
)
def test_what(data, what):
    assert costlog.normalise(data)["what"] == what


def test_usd_explicit_and_token_pricing():
    assert costlog.normalise({"usd": "1.25"})["usd"] == 1.25

    rec = costlog.normalise(
        {
            "t": "2026-01-02",
            "model": "deepseek-flash",
            "tokens": [1_000_000, 1_000_000],
        }
    )
    assert rec["usd"] == pytest.approx(0.42)

    unknown = costlog.normalise({"model": "other", "tokens": [1_000_000, 0]})
    assert unknown["usd"] == 0.0


def test_scan_matches_only_cost_files(tmp_path):
    for name in ["costs.jsonl", "x-cost.jsonl", "sample-1.jsonl", "plain.jsonl", "costs.txt"]:
        write(tmp_path, name, '{"usd": 1}')
    records, bad = costlog.scan(tmp_path)
    assert bad == 0
    assert sorted(Path(rec["file"]).name for rec in records) == [
        "costs.jsonl",
        "sample-1.jsonl",
        "x-cost.jsonl",
    ]


def test_scan_sorts_and_counts_bad_lines(tmp_path):
    write(
        tmp_path,
        "sub/sample-a.jsonl",
        '{"t": "2026-01-02", "model": "m", "usd": 1}',
        "",
        "not json",
        '{"t": "2026-01-01", "model": "m", "usd": 2}',
    )
    write(
        tmp_path,
        "costs-x.jsonl",
        '{"t": "2026-01-01", "model": "m", "usd": 3}',
        '{"t": "2026-01-01", "model": "m", "usd": 4}',
    )
    write(tmp_path, "plain.jsonl", '{"t": "2026-01-01", "model": "m", "usd": 9}')

    records, bad = costlog.scan(tmp_path)
    assert bad == 1
    assert [(rec["day"], rec["usd"]) for rec in records] == [
        ("2026-01-01", 3.0),
        ("2026-01-01", 4.0),
        ("2026-01-01", 2.0),
        ("2026-01-02", 1.0),
    ]


def test_scan_empty_folder(tmp_path):
    assert costlog.scan(tmp_path) == ([], 0)


def test_seed_files(tmp_path):
    for name in ("sample-a.jsonl", "sample-b.jsonl"):
        source = SEED / name
        assert source.is_file(), f"missing seed file {source}"
        shutil.copy(source, tmp_path / name)

    records, bad = costlog.scan(tmp_path)
    assert bad == 0
    assert len(records) == 18

    sample_a = [r for r in records if Path(r["file"]).name == "sample-a.jsonl"]
    sample_b = [r for r in records if Path(r["file"]).name == "sample-b.jsonl"]
    assert len(sample_a) == 11
    assert len(sample_b) == 7
    assert sample_a[0]["day"] == "2026-11-11"
    assert sample_a[0]["model"] == "deepseek-chat"
    assert sample_b[0]["day"] == "2026-11-05"
    assert sample_b[0]["model"] == "modal-L40S"
    assert sample_b[0]["what"] == "voice-higgs: diction A/B, 20 takes"


def test_summary_rounds_money():
    records = [
        {"day": "2026-01-01", "model": "a", "usd": 0.12345, "what": "", "file": "f"},
        {"day": "2026-01-01", "model": "a", "usd": 0.00005, "what": "", "file": "f"},
        {"day": "2026-01-02", "model": "b", "usd": 0.5, "what": "", "file": "f"},
    ]
    result = costlog.summary(records)
    assert result["total"] == 0.6235
    assert result["by_model"] == {"a": 0.1235, "b": 0.5}
    assert result["by_day"] == {"2026-01-01": 0.1235, "2026-01-02": 0.5}
    assert result["count"] == 3


def test_add_creates_parents_and_appends(tmp_path):
    path = tmp_path / "nested" / "costs.jsonl"
    costlog.add(path, "deepseek-flash", 0.5, "hello", day="2026-01-02")
    costlog.add(path, "deepseek-chat", 0.25, "world")

    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0]) == {
        "at": "2026-01-02",
        "model": "deepseek-flash",
        "usd": 0.5,
        "what": "hello",
    }
    assert json.loads(lines[1])["usd"] == 0.25


def test_add_rejects_negative_usd(tmp_path):
    path = tmp_path / "costs.jsonl"
    with pytest.raises(ValueError):
        costlog.add(path, "m", -0.01, "x")
    assert not path.exists()


def test_cli_report(tmp_path):
    write(
        tmp_path,
        "costs.jsonl",
        '{"t": "2026-01-01", "model": "b", "usd": 1.0}',
        '{"t": "2026-01-01", "model": "a", "usd": 2.0}',
        '{"t": "2026-01-02", "model": "a", "usd": 0.5}',
        "bad",
    )
    result = run_cli("report", str(tmp_path))
    assert result.returncode == 0
    assert result.stdout.splitlines() == [
        "a  $2.5000  2",
        "b  $1.0000  1",
        "TOTAL  $3.5000  3",
        "bad lines: 1",
    ]


def test_cli_add_and_bad_arguments(tmp_path):
    path = tmp_path / "sub" / "costs.jsonl"
    result = run_cli(
        "add", str(path), "--model", "deepseek-flash", "--usd", "0.75", "--what", "cli"
    )
    assert result.returncode == 0
    assert json.loads(path.read_text(encoding="utf-8").strip())["usd"] == 0.75

    negative = run_cli(
        "add", str(path), "--model", "m", "--usd", "-1", "--what", "x"
    )
    assert negative.returncode == 2

    missing = run_cli("report")
    assert missing.returncode == 2
