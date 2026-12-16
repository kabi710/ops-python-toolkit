AWS_RESERVED_IPS = 5


def usable_ips(network):
    """Calculate usable IP addresses in an AWS subnet."""
    return max(0, network.num_addresses - AWS_RESERVED_IPS)