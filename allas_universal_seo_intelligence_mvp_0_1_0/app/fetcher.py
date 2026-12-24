from __future__ import annotations

import asyncio
import ipaddress
import socket
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit, urlunsplit

import aiohttp

MAX_RESPONSE_BYTES = 2 * 1024 * 1024
MAX_REDIRECTS = 5
REQUEST_TIMEOUT_SECONDS = 12
REDIRECT_STATUSES = {301, 302, 303, 307, 308}


class FetchError(Exception):
    """A safe, user-presentable fetch failure."""


@dataclass(frozen=True)
class ValidatedTarget:
    url: str
    host: str
    port: int
    scheme: str


def validate_target_url(url: str) -> ValidatedTarget:
    try:
        parts = urlsplit(url.strip())
        port = parts.port
    except ValueError as exc:
        raise FetchError("The URL is invalid.") from exc

    scheme = parts.scheme.lower()
    if scheme not in {"http", "https"} or not parts.hostname:
        raise FetchError("Only absolute HTTP or HTTPS URLs are accepted.")
    if parts.username is not None or parts.password is not None:
        raise FetchError("URLs containing credentials are not accepted.")

    expected_port = 80 if scheme == "http" else 443
    if port not in {None, expected_port}:
        raise FetchError("Only HTTP port 80 and HTTPS port 443 are accepted.")

    host = parts.hostname.rstrip(".").lower()
    if not host or "%" in host:
        raise FetchError("The URL host is invalid.")

    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        try:
            host = host.encode("idna").decode("ascii")
        except UnicodeError as exc:
            raise FetchError("The URL host is invalid.") from exc
    else:
        validate_public_addresses([address])

    netloc = f"[{host}]" if ":" in host else host
    path = parts.path or "/"
    normalized = urlunsplit((scheme, netloc, path, parts.query, ""))
    return ValidatedTarget(normalized, host, expected_port, scheme)


def validate_public_addresses(addresses: list[ipaddress.IPv4Address | ipaddress.IPv6Address]) -> None:
    if not addresses or any(not address.is_global for address in addresses):
        raise FetchError("The host must resolve exclusively to public IP addresses.")


class PublicPinnedResolver(aiohttp.abc.AbstractResolver):
    """Resolve each host once per request and pin only globally routable answers."""

    def __init__(self) -> None:
        self._pinned: dict[str, list[dict[str, object]]] = {}

    async def resolve(
        self,
        host: str,
        port: int = 0,
        family: int = socket.AF_INET,
    ) -> list[dict[str, object]]:
        cached = self._pinned.get(host)
        if cached is None:
            try:
                literal = ipaddress.ip_address(host)
            except ValueError:
                loop = asyncio.get_running_loop()
                try:
                    results = await loop.getaddrinfo(
                        host,
                        port,
                        family=socket.AF_UNSPEC,
                        type=socket.SOCK_STREAM,
                    )
                except OSError as exc:
                    raise OSError("DNS lookup failed") from exc

                addresses = list(
                    dict.fromkeys(ipaddress.ip_address(item[4][0]) for item in results)
                )
            else:
                addresses = [literal]

            validate_public_addresses(addresses)
            cached = [
                {
                    "hostname": host,
                    "host": str(address),
                    "port": port,
                    "family": socket.AF_INET6 if address.version == 6 else socket.AF_INET,
                    "proto": socket.IPPROTO_TCP,
                    "flags": socket.AI_NUMERICHOST,
                }
                for address in addresses
            ]
            self._pinned[host] = cached

        return [{**record, "port": port} for record in cached]

    async def close(self) -> None:
        self._pinned.clear()


async def fetch_public_html(url: str) -> tuple[str, str]:
    target = validate_target_url(url)
    resolver = PublicPinnedResolver()
    connector = aiohttp.TCPConnector(
        resolver=resolver,
        use_dns_cache=False,
        force_close=True,
        limit=1,
    )
    timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT_SECONDS)
    headers = {
        "User-Agent": "ALLAS-SEO-Prototype/0.1 (read-only public-page analyzer)",
        "Accept": "text/html,application/xhtml+xml",
    }

    async with aiohttp.ClientSession(
        connector=connector,
        timeout=timeout,
        headers=headers,
        trust_env=False,
        auto_decompress=True,
    ) as session:
        for redirect_count in range(MAX_REDIRECTS + 1):
            try:
                async with session.get(
                    target.url,
                    allow_redirects=False,
                    max_redirects=0,
                ) as response:
                    if response.status in REDIRECT_STATUSES:
                        location = response.headers.get("Location")
                        if not location or redirect_count == MAX_REDIRECTS:
                            raise FetchError("The page redirect could not be followed.")
                        target = validate_target_url(urljoin(target.url, location))
                        continue

                    if response.status < 200 or response.status >= 300:
                        raise FetchError("The target page returned an unsuccessful status.")
                    if response.content_type not in {
                        "text/html",
                        "application/xhtml+xml",
                        "application/octet-stream",
                    }:
                        raise FetchError("The target did not return an HTML page.")

                    length = response.content_length
                    if length is not None and length > MAX_RESPONSE_BYTES:
                        raise FetchError("The page exceeds the 2 MiB response limit.")

                    body = bytearray()
                    async for chunk in response.content.iter_chunked(16 * 1024):
                        body.extend(chunk)
                        if len(body) > MAX_RESPONSE_BYTES:
                            raise FetchError("The page exceeds the 2 MiB response limit.")

                    encoding = response.charset or "utf-8"
                    try:
                        html = bytes(body).decode(encoding, errors="replace")
                    except LookupError:
                        html = bytes(body).decode("utf-8", errors="replace")
                    return html, str(response.url)
            except FetchError:
                raise
            except (aiohttp.ClientError, asyncio.TimeoutError, OSError) as exc:
                raise FetchError("The page could not be fetched safely.") from exc

    raise FetchError("The redirect limit was exceeded.")
