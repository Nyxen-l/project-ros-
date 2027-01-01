"""HTTP opening for a configurable, normally local, model server."""
from ipaddress import ip_address
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener
from urllib.request import urlopen as _default_urlopen


def _is_loopback(host: str | None) -> bool:
    if not host:
        return False
    # A trailing dot denotes an absolute DNS name such as localhost.
    host = host.removesuffix(".")
    if host.lower() == "localhost":
        return True
    try:
        address = ip_address(host)
    except ValueError:
        return False
    # IPv4-mapped IPv6 addresses inherit the IPv4 loopback result.
    mapped = getattr(address, "ipv4_mapped", None)
    return mapped.is_loopback if mapped is not None else address.is_loopback


def urlopen(request: Request, *, timeout: float):
    """Open requests directly for loopback; preserve proxy support elsewhere."""
    if _is_loopback(urlsplit(request.full_url).hostname):
        return build_opener(ProxyHandler({})).open(request, timeout=timeout)
    return _default_urlopen(request, timeout=timeout)
