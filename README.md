# ops-python-toolkit

![CI](https://github.com/kabi710/ops-python-toolkit/actions/workflows/ci.yml/badge.svg)

Two Python command-line tools for log analysis and AWS VPC subnet validation. Built with Python's standard library, with automated testing using pytest and CI using GitHub Actions.

## Tools

| Tool | Description |
|---|---|
| `log_report.py` | Analyzes JSON Lines application logs, summarizes errors, and identifies slow requests. |
| `cidr_check.py` | Validates VPC subnet plans, detects overlapping subnets, and calculates usable IP addresses. |

## Quick Start

Requires Python 3.12 or newer. Developed on Ubuntu under WSL2 with Python 3.14.4.

```bash
git clone https://github.com/kabi710/ops-python-toolkit.git
cd ops-python-toolkit

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

## 1. Log Analysis

Analyze application logs:

```bash
python log_report.py examples/app.example.jsonl
```

Example output (warnings omitted):

```text
Log report: examples/app.example.jsonl
records: 9, malformed lines: 3

Records by level:
  ERROR    3
  INFO     5
  WARNING  1

Requests by status class:
  2xx  4
  4xx  1
  5xx  3

Top 5xx paths (up to 5):
  /notes  3

Slowest request: GET /notes (3000 ms)
```

**Options:**

- `--top N` — Display the top N paths with 5xx responses.
- `--max-errors N` — Return exit code 1 if ERROR-level records exceed N.
- `--format text|json` — Choose the report format.

Malformed JSON lines are counted and skipped without stopping the analysis.

## 2. VPC Subnet Validation

Validate a subnet plan:

```bash
python cidr_check.py examples/vpc-plan.good.json
```

Expected result:

```text
OK: 6 subnets, no problems found
```

Test an invalid plan:

```bash
python cidr_check.py examples/vpc-plan.bad.json
```

Expected result:

```text
Problems found (6):
  - subnet 'private-a': 10.0.1.5/24 has host bits set
  - subnet 'private-b': 10.9.0.0/24 is not inside the VPC 10.0.0.0/16
  - subnet 'db-a': prefix /29 is outside the allowed range /16 to /28
  - duplicate subnet name: 'public-a'
  - subnet 'db-b': '10.0.4.0' has no /prefix (example: 10.0.0.0/24)
  - subnets 'public-a' (10.0.0.0/24) and 'public-b' (10.0.0.128/25) overlap
```

The validator checks CIDR syntax, private IPv4 ranges, subnet sizes (/16–/28), VPC containment, duplicate names, and overlapping subnets.

It also calculates usable IP addresses after subtracting the five addresses AWS reserves per subnet.

## Testing and CI

Run automated tests:

```bash
pytest -q
```

Expected: `17 passed`

Run static code analysis:

```bash
ruff check .
```

Expected: `All checks passed!`

GitHub Actions automatically runs both checks on pushes to `main` and pull requests.

## Exit Codes

| Code | `log_report.py` | `cidr_check.py` |
|---|---|---|
| `0` | Successful analysis | Valid subnet plan |
| `1` | Error threshold exceeded | Validation problems found |
| `2` | Invalid arguments or file error | Invalid arguments or file error |

## Limitations

- IPv4 only; no live AWS integration.
- VPC validation uses simplified AWS subnet rules.
- Log analysis expects fields such as `level`, `status`, `path`, and `duration_ms`.

## Development

Developed through guided, hands-on Python learning with AI assistance. Implemented and tested CLI functionality, log-processing logic, CIDR validation, error handling, and automated tests. The project includes example datasets and GitHub Actions CI for reproducible verification.