from __future__ import annotations

import ipaddress
from typing import Any, Mapping
from urllib.parse import urlparse

DnsOverrides = dict[str, str]


def validate_dns_overrides(overrides: Mapping[str, Any] | None) -> DnsOverrides:
    """Validate and normalize a host→IP mapping."""
    if not overrides:
        return {}

    valid: DnsOverrides = {}
    for host, ip in overrides.items():
        hostname = str(host).strip().lower().rstrip(".")
        if not hostname:
            raise ValueError(f"Invalid DNS override host {host!r}: empty hostname")
        if "://" in hostname or "/" in hostname:
            raise ValueError(
                f"Invalid DNS override host {host!r}: use a bare hostname "
                f"(e.g. 'example.com'), not a URL"
            )
        address = str(ip).strip()
        if not address:
            raise ValueError(f"Invalid DNS override for {hostname!r}: empty IP")
        try:
            ipaddress.ip_address(address)
        except ValueError as exc:
            raise ValueError(
                f"Invalid DNS override for {hostname!r}: {address!r} is not a "
                f"valid IPv4/IPv6 address"
            ) from exc
        valid[hostname] = address
    return valid


def default_port_for_url(url: str) -> int | None:
    parsed = urlparse(url)
    if parsed.port:
        return parsed.port
    return 443 if (parsed.scheme or "https").lower() == "https" else 80


def build_curl_resolve(overrides: DnsOverrides, url: str) -> list[str]:
    """
    Build libcurl ``CURLOPT_RESOLVE`` entries (``host:port:ip``).

    Also emits entries for ports 80 and 443 so redirects stay pinned.
    """
    if not overrides:
        return []

    port = default_port_for_url(url)
    entries: list[str] = []
    seen: set[str] = set()
    for host, ip in overrides.items():
        for candidate in (port, 80, 443):
            entry = f"{host}:{candidate}:{ip}"
            if entry not in seen:
                entries.append(entry)
                seen.add(entry)
    return entries
