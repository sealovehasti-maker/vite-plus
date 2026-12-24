from pathlib import Path


STATIC_DIR = Path(__file__).resolve().parents[1] / "app" / "static"


def test_application_shell_is_served() -> None:
    html = (STATIC_DIR / "index.html").read_text()

    assert "ALL'AS SEO Intelligence" in html
    assert 'href="/manifest.webmanifest"' in html


def test_logo_and_manifest_are_served() -> None:
    logo = (STATIC_DIR / "all-as-logo.svg").read_text()
    manifest = (STATIC_DIR / "manifest.webmanifest").read_text()

    assert "<title id=\"title\">ALL'AS</title>" in logo
    assert '"short_name": "ALL\'AS SEO"' in manifest


def test_service_worker_is_served() -> None:
    worker = (STATIC_DIR / "sw.js").read_text()

    assert "CACHE_NAME" in worker
