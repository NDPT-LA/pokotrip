"""Shared TLS-aware HTTP client configuration and SSRF-safe URL validation."""

from __future__ import annotations

import ipaddress
import os
import socket
import ssl
from pathlib import Path
from urllib.parse import urlparse

import httpx

try:
    import certifi
except ImportError:  # pragma: no cover
    certifi = None


def build_ssl_context() -> ssl.SSLContext:
    """Create a strict TLS verifying context using certifi plus any configured enterprise CA bundle."""
    ctx = ssl.create_default_context(cafile=certifi.where() if certifi else None)
    for env_key in ("SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "NODE_EXTRA_CA_CERTS"):
        extra = os.environ.get(env_key, "").strip()
        if extra and Path(extra).is_file():
            try:
                ctx.load_verify_locations(cafile=extra)
            except Exception:
                pass
    return ctx


def make_async_client(
    timeout: float = 10.0,
    headers: dict[str, str] | None = None,
    follow_redirects: bool = True,
) -> httpx.AsyncClient:
    """Create an httpx.AsyncClient that respects both certifi and local/enterprise extra CA certs."""
    return httpx.AsyncClient(
        timeout=timeout,
        headers=headers,
        follow_redirects=follow_redirects,
        verify=build_ssl_context(),
    )


def is_safe_public_http_url(url: str) -> bool:
    """Validate that a URL is public HTTP(S) and does not resolve to private/loopback/link-local IPs."""
    try:
        parsed = urlparse(url.strip())
    except Exception:
        return False

    if parsed.scheme not in {"http", "https"}:
        return False
    host = (parsed.hostname or "").strip().lower()
    if not host or host in {"localhost", "0.0.0.0"} or host.endswith(".local"):
        return False

    # Check literal IP first
    try:
        ip = ipaddress.ip_address(host)
        return ip.is_global
    except ValueError:
        pass

    # Resolve DNS and verify every address is globally routable
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80))
    except socket.gaierror:
        return False

    if not infos:
        return False
    for info in infos:
        addr = info[4][0]
        try:
            ip = ipaddress.ip_address(addr)
        except ValueError:
            return False
        if not ip.is_global:
            return False
    return True
