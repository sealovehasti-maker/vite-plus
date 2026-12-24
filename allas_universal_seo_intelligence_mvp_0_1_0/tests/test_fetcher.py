import ipaddress

import pytest

from app.fetcher import FetchError, validate_public_addresses, validate_target_url


@pytest.mark.parametrize(
    "url",
    [
        "file:///etc/passwd",
        "http://127.0.0.1/",
        "http://user:pass@example.com/",
        "http://example.com:8080/",
        "https://[::1]/",
    ],
)
def test_rejects_unsafe_urls(url: str) -> None:
    with pytest.raises(FetchError):
        validate_target_url(url)


def test_accepts_public_http_and_https_defaults() -> None:
    assert validate_target_url("https://example.com/path").port == 443
    assert validate_target_url("http://example.com").url == "http://example.com/"


def test_rejects_any_non_public_dns_answer() -> None:
    answers = [
        ipaddress.ip_address("93.184.216.34"),
        ipaddress.ip_address("10.0.0.2"),
    ]

    with pytest.raises(FetchError, match="public IP"):
        validate_public_addresses(answers)
