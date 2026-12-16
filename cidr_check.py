import argparse
import ipaddress
import json
import logging
import sys
from itertools import combinations

logger = logging.getLogger(__name__)

AWS_RESERVED_IPS = 5
MIN_PREFIX = 16
MAX_PREFIX = 28
PRIVATE_RANGES = [
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
]


def usable_ips(network):
    """Calculate usable IP addresses in an AWS subnet."""
    return max(0, network.num_addresses - AWS_RESERVED_IPS)


def parse_cidr(value):
    """Turn text like '10.0.0.0/24' into an IPv4Network, or raise TypeError/ValueError."""
    if not isinstance(value, str):
        raise TypeError('CIDR must be text like "10.0.0.0/16"')
    text = value.strip()
    if "/" not in text:
        raise ValueError(f"'{text}' has no /prefix (example: 10.0.0.0/24)")
    network = ipaddress.ip_network(text)
    if network.version != 4:
        raise ValueError("only IPv4 is supported")
    return network


def load_plan(path):
    """Read the plan file. Raise TypeError/ValueError if it is not shaped like a plan."""
    with open(path, encoding="utf-8") as plan_file:
        try:
            plan = json.load(plan_file)
        except json.JSONDecodeError as error:
            raise ValueError(f"not valid JSON: {error}") from error
    if not isinstance(plan, dict):
        raise TypeError("the plan must be a JSON object")
    if "vpc" not in plan:
        raise ValueError('missing "vpc"')
    if not isinstance(plan.get("subnets"), list):
        raise TypeError('"subnets" must be a list')
    for number, subnet in enumerate(plan["subnets"], start=1):
        if (
            not isinstance(subnet, dict)
            or not isinstance(subnet.get("name"), str)
            or "cidr" not in subnet
        ):
            raise ValueError(
                f'subnet number {number} must be an object with a text "name" and a "cidr"'
            )
    return plan


def check_plan(plan):
    """Return (problems, parsed). parsed lists the subnets whose CIDR was valid."""
    problems = []
    vpc = None

    try:
        vpc = parse_cidr(plan["vpc"])
    except (TypeError, ValueError) as error:
        problems.append(f"vpc: {error}")

    if vpc is not None:
        in_private_range = False
        for private in PRIVATE_RANGES:
            if vpc.subnet_of(private):
                in_private_range = True
        if not in_private_range:
            problems.append(
                f"vpc: {vpc} is not in a private range "
                "(10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16)"
            )
        if not MIN_PREFIX <= vpc.prefixlen <= MAX_PREFIX:
            problems.append(
                f"vpc: prefix /{vpc.prefixlen} is outside the allowed range "
                f"/{MIN_PREFIX} to /{MAX_PREFIX}"
            )

    parsed = []
    seen_names = set()
    for subnet in plan["subnets"]:
        name = subnet["name"]
        label = f"subnet '{name}'"

        if name in seen_names:
            problems.append(f"duplicate subnet name: '{name}'")
        seen_names.add(name)

        try:
            network = parse_cidr(subnet["cidr"])
        except (TypeError, ValueError) as error:
            problems.append(f"{label}: {error}")
            continue

        if not MIN_PREFIX <= network.prefixlen <= MAX_PREFIX:
            problems.append(
                f"{label}: prefix /{network.prefixlen} is outside the allowed range "
                f"/{MIN_PREFIX} to /{MAX_PREFIX}"
            )
        if vpc is not None and not network.subnet_of(vpc):
            problems.append(f"{label}: {network} is not inside the VPC {vpc}")

        parsed.append({"name": name, "az": subnet.get("az", "-"), "network": network})

    for first, second in combinations(parsed, 2):
        if first["network"].overlaps(second["network"]):
            problems.append(
                f"subnets '{first['name']}' ({first['network']}) "
                f"and '{second['name']}' ({second['network']}) overlap"
            )

    return problems, parsed


def format_report(plan, parsed, problems):
    """Turn the results into text: a table of subnets, then the problems."""
    lines = [f"VPC: {plan['vpc']}", ""]
    lines.append(f"{'Subnet':<12} {'CIDR':<18} {'AZ':<17} Usable IPs")
    for item in parsed:
        network = item["network"]
        lines.append(
            f"{item['name']:<12} {network!s:<18} {item['az']!s:<17} "
            f"{usable_ips(network)}"
        )
    lines.append("")
    if problems:
        lines.append(f"Problems found ({len(problems)}):")
        for problem in problems:
            lines.append(f"  - {problem}")
    else:
        lines.append(f"OK: {len(parsed)} subnets, no problems found")
    return "\n".join(lines)


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description="Validate a VPC subnet plan: CIDR syntax, size, containment, overlaps.",
        epilog="Exit codes: 0 plan is clean, 1 problems found, 2 usage or file error.",
    )
    parser.add_argument("planfile", help="path to the JSON plan file")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")

    try:
        plan = load_plan(args.planfile)
    except OSError as error:
        logger.error("cannot read %s: %s", args.planfile, error)
        return 2
    except (TypeError, ValueError) as error:
        logger.error("%s: %s", args.planfile, error)
        return 2

    problems, parsed = check_plan(plan)
    print(format_report(plan, parsed, problems))
    if problems:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())