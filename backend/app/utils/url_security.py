"""URL safety helpers for outbound fetches and stored links.

This module centralizes the checks used to prevent server-side request
forgery (SSRF) and unsafe link schemes:

* only absolute ``http``/``https`` URLs are accepted,
* embedded credentials (``user:pass@host``) are rejected,
* hostnames that resolve to private, loopback, link-local, reserved,
  multicast, or unspecified addresses are rejected.

Call :func:`validate_public_http_url` before every outbound request (and again
for every redirect hop) and :func:`is_safe_http_url` for links that are only
stored or rendered.
"""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlsplit

ALLOWED_SCHEMES = frozenset({"http", "https"})
MAX_URL_LENGTH = 2048


class UnsafeUrlError(ValueError):
    """Raised when a URL is not safe to fetch or render."""


def _split_and_check(url: str):
    if not isinstance(url, str) or not url.strip():
        raise UnsafeUrlError("URL is empty")
    url = url.strip()
    if len(url) > MAX_URL_LENGTH:
        raise UnsafeUrlError(f"URL is longer than {MAX_URL_LENGTH} characters")
    try:
        parts = urlsplit(url)
        port = parts.port  # may raise ValueError for a malformed port
    except ValueError as exc:
        raise UnsafeUrlError(f"Malformed URL: {exc}") from exc

    if parts.scheme.lower() not in ALLOWED_SCHEMES:
        raise UnsafeUrlError("Only http and https URLs are allowed")
    if not parts.hostname:
        raise UnsafeUrlError("URL must include a hostname")
    if parts.username is not None or parts.password is not None:
        raise UnsafeUrlError("URLs with embedded credentials are not allowed")
    if port is not None and not 1 <= port <= 65535:
        raise UnsafeUrlError("URL port is out of range")
    return parts


def is_public_ip(value: str) -> bool:
    """Return True only for globally routable unicast addresses."""
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        return False
    return bool(
        address.is_global
        and not address.is_private
        and not address.is_loopback
        and not address.is_link_local
        and not address.is_reserved
        and not address.is_multicast
        and not address.is_unspecified
    )


def _resolve_hostname(hostname: str) -> set[str]:
    infos = socket.getaddrinfo(hostname, None, proto=socket.IPPROTO_TCP)
    return {info[4][0] for info in infos}


def validate_public_http_url(
    url: str,
    *,
    resolve: bool = True,
    allow_dns_failure: bool = False,
) -> str:
    """Validate that ``url`` is a safe public HTTP(S) destination.

    Args:
        url: Candidate URL.
        resolve: When True, resolve the hostname and reject non-public IPs.
        allow_dns_failure: When True, an unresolvable hostname is accepted at
            this call site (the later fetch will resolve it and fail safely).
            Use this for creation-time validation, not before a request.

    Returns:
        The stripped URL.

    Raises:
        UnsafeUrlError: If the URL is unsafe.
    """
    parts = _split_and_check(url)
    hostname = parts.hostname or ""

    try:
        ipaddress.ip_address(hostname)
        is_literal_ip = True
    except ValueError:
        is_literal_ip = False

    if is_literal_ip:
        if not is_public_ip(hostname):
            raise UnsafeUrlError("URL points to a non-public address")
        return url.strip()

    if resolve:
        try:
            addresses = _resolve_hostname(hostname)
        except OSError as exc:
            if allow_dns_failure:
                return url.strip()
            raise UnsafeUrlError(f"Could not resolve host {hostname}") from exc
        if not addresses:
            if allow_dns_failure:
                return url.strip()
            raise UnsafeUrlError(f"Could not resolve host {hostname}")
        for address in addresses:
            if not is_public_ip(address):
                raise UnsafeUrlError("URL resolves to a non-public address")

    return url.strip()


def is_safe_http_url(url: str) -> bool:
    """Return True when ``url`` is an absolute http(s) URL with a hostname.

    Only syntax and scheme are checked (no DNS), so this is suitable for
    stored/rendered links.
    """
    try:
        _split_and_check(url)
        return True
    except UnsafeUrlError:
        return False


def safe_link(url: str | None) -> str | None:
    """Return ``url`` when it is a safe http(s) link, else ``None``."""
    if not url:
        return None
    return url.strip() if is_safe_http_url(url) else None
