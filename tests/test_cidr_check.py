import ipaddress
from pathlib import Path

import pytest

from cidr_check import check_plan, load_plan, main, parse_cidr, usable_ips

ROOT = Path(__file__).resolve().parent.parent
GOOD_PLAN = ROOT / "examples" / "vpc-plan.good.json"
BAD_PLAN = ROOT / "examples" / "vpc-plan.bad.json"


def make_plan(cidrs):
    """Build a small plan with a 10.0.0.0/16 VPC and one subnet per CIDR."""
    subnets = []
    for number, cidr in enumerate(cidrs, start=1):
        subnets.append({"name": f"s{number}", "cidr": cidr})
    return {"vpc": "10.0.0.0/16", "subnets": subnets}


def test_usable_ips():
    assert usable_ips(ipaddress.ip_network("10.0.0.0/24")) == 251
    assert usable_ips(ipaddress.ip_network("10.0.0.0/28")) == 11
    assert usable_ips(ipaddress.ip_network("10.0.0.5/32")) == 0


def test_parse_cidr_rejects_bad_input():
    with pytest.raises(TypeError):
        parse_cidr(5)

    with pytest.raises(ValueError):
        parse_cidr("10.0.0.0")

    with pytest.raises(ValueError):
        parse_cidr("10.0.1.5/24")

    assert parse_cidr(" 10.0.0.0/24 ").prefixlen == 24


def test_good_plan_exits_0():
    assert main([str(GOOD_PLAN)]) == 0


def test_bad_plan_finds_all_six_problems():
    problems, _ = check_plan(load_plan(BAD_PLAN))
    assert len(problems) == 6
    text = "\n".join(problems)
    for expected in [
        "host bits",
        "not inside the VPC",
        "outside the allowed range",
        "duplicate subnet name",
        "no /prefix",
        "overlap",
    ]:
        assert expected in text


def test_overlap_only_for_real_overlaps():
    problems, _ = check_plan(make_plan(["10.0.0.0/24", "10.0.0.128/25"]))
    assert len(problems) == 1
    assert "overlap" in problems[0]

    problems, _ = check_plan(make_plan(["10.0.0.0/24", "10.0.1.0/24"]))
    assert problems == []


def test_unreadable_plan_exits_2(tmp_path):
    broken = tmp_path / "broken.json"
    broken.write_text("this is not json", encoding="utf-8")
    assert main([str(broken)]) == 2