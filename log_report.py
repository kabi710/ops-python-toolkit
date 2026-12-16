import argparse
import json
import logging
import sys
from collections import Counter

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


def build_report(records, bad_lines, top):
    """Summarise the records into a dict (the report)."""
    status_classes = {}
    server_error_paths = Counter()
    slowest = None

    for record in records:
        if "status" in record:
            name = status_class(record["status"])
            status_classes[name] = status_classes.get(name, 0) + 1
            if name == "5xx":
                server_error_paths[record.get("path", "unknown")] += 1

        duration = record.get("duration_ms")
        if not isinstance(duration, (int, float)):
            continue
        if slowest is None or duration > slowest["duration_ms"]:
            slowest = {
                "method": record.get("method", "?"),
                "path": record.get("path", "unknown"),
                "duration_ms": duration,
            }

    return {
        "total_records": len(records),
        "bad_lines": bad_lines,
        "levels": count_by(records, "level"),
        "status_classes": status_classes,
        "top_5xx_paths": server_error_paths.most_common(top),
        "slowest_request": slowest,
    }


def format_text(report, logfile, top):
    """Turn the report dict into human-readable text."""
    lines = [
        f"Log report: {logfile}",
        f"records: {report['total_records']}, malformed lines: {report['bad_lines']}",
        "",
        "Records by level:",
    ]
    for level, count in sorted(report["levels"].items()):
        lines.append(f"  {level:<8} {count}")

    lines.append("")
    lines.append("Requests by status class:")
    for name, count in sorted(report["status_classes"].items()):
        lines.append(f"  {name:<4} {count}")

    lines.append("")
    lines.append(f"Top 5xx paths (up to {top}):")
    if not report["top_5xx_paths"]:
        lines.append("  none")
    for path, count in report["top_5xx_paths"]:
        lines.append(f"  {path}  {count}")

    lines.append("")
    slowest = report["slowest_request"]
    if slowest is None:
        lines.append("Slowest request: none")
    else:
        lines.append(
            f"Slowest request: {slowest['method']} {slowest['path']} "
            f"({slowest['duration_ms']} ms)"
        )
    return "\n".join(lines)


def parse_args(argv):
    parser = argparse.ArgumentParser(
    description="Summarise a JSON Lines application log.",
    epilog="Exit codes: 0 ok, 1 --max-errors exceeded, 2 usage or file error.",
    )
    parser.add_argument("logfile", help="path to the JSON Lines log file")
    parser.add_argument("--top", type=int, default=5,
                        help="how many 5xx paths to list (default 5)")
    parser.add_argument("--max-errors", type=int, default=None,
                        help="exit 1 if more than this many ERROR-level records")
    parser.add_argument("--format", choices=["text", "json"], default="text",
                        help="output format (default text)")
    args = parser.parse_args(argv)
    if args.top < 1:
        parser.error("--top must be 1 or more")
    if args.max_errors is not None and args.max_errors < 0:
        parser.error("--max-errors must be 0 or more")
    return args


def main(argv=None):
    args = parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")

    try:
        records, bad_lines = load_log_records(args.logfile)
    except OSError as error:
        logger.error("cannot read %s: %s", args.logfile, error)
        return 2
    except UnicodeDecodeError:
        logger.error("%s is not a UTF-8 text file", args.logfile)
        return 2

    report = build_report(records, bad_lines, args.top)
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print(format_text(report, args.logfile, args.top))

    error_count = report["levels"].get("ERROR", 0)
    if args.max_errors is not None and error_count > args.max_errors:
        logger.error("%d ERROR-level records exceed --max-errors %d",
                     error_count, args.max_errors)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())