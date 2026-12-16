from pathlib import Path

import pytest

from log_report import load_log_records, main, status_class

ROOT = Path(__file__).resolve().parent.parent
SAMPLE_LOG = ROOT / "examples" / "app.example.jsonl"


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (200, "2xx"),
        (301, "3xx"),
        (404, "4xx"),
        (503, "5xx"),
        (99, "other"),
        (None, "other"),
        ("200", "other"),
    ],
)
def test_status_class(code, expected):
    assert status_class(code) == expected


def test_load_log_records_skips_bad_lines(tmp_path):
    log_file = tmp_path / "app.jsonl"
    log_file.write_text(
        '{"level": "INFO"}\n'
        "not json at all\n"
        "123\n"
        "\n"
        '{"level": "ERROR"}\n',
        encoding="utf-8",
    )
    records, bad_lines = load_log_records(log_file)
    assert len(records) == 2
    assert bad_lines == 2
    assert records[0] == {"level": "INFO"}


def test_main_on_sample_log_returns_0(capsys):
    assert main([str(SAMPLE_LOG)]) == 0
    captured = capsys.readouterr()
    assert "records: 9, malformed lines: 3" in captured.out


def test_main_max_errors_exceeded_returns_1():
    assert main([str(SAMPLE_LOG), "--max-errors", "2"]) == 1
    assert main([str(SAMPLE_LOG), "--max-errors", "3"]) == 0


def test_main_missing_file_returns_2(tmp_path):
    assert main([str(tmp_path / "does-not-exist.jsonl")]) == 2