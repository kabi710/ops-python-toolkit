import json
import logging

logger = logging.getLogger(__name__)


def status_class(code):
    if not isinstance(code, int):
        return "other"

    first_digit = code // 100

    if 2 <= first_digit <= 5:
        return f"{first_digit}xx"

    return "other"


def count_by(records, key):
    counts = {}

    for record in records:
        value = record.get(key, "missing")
        counts[value] = counts.get(value, 0) + 1

    return counts


def load_log_records(path):
    """Read a JSON Lines log file. Return (records, bad_line_count)."""
    records = []
    bad_lines = 0
    with open(path, encoding="utf-8") as log_file:
        for number, line in enumerate(log_file, start=1):
            line = line.strip()
            if line == "":
                continue
            try:
                data = json.loads(line)
            except json.JSONDecodeError:
                logger.warning("line %d: not valid JSON, skipped", number)
                bad_lines += 1
                continue
            if not isinstance(data, dict):
                logger.warning("line %d: not a JSON object, skipped", number)
                bad_lines += 1
                continue
            records.append(data)
    return records, bad_lines