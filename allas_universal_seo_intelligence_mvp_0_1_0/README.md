# ALL'AS Universal SEO Intelligence — MVP 0.1.0

Evidence-first, read-only analyzer for one public HTML page. This is a local development prototype, not a deployed service.

## Included

- One public-page fetch and HTML analysis: title, meta description, canonical, robots meta, viewport, HTML language, H1/H2/H3 counts, image-alt coverage, JSON-LD parse status, and internal/external link extraction.
- Transparent weighted heuristic score (not a Google ranking prediction) and prioritized recommendations with measured evidence and the affected URL.
- HTTP/HTTPS URL and port validation, public-IP DNS checks pinned for the request, manual redirect validation, request timeout, and a 2 MiB response limit.
- Read-only behavior: the analyzer does not modify the target website.

## Not included or claimed

No full-domain crawler, broken-link target verification, robots.txt or sitemap parsing, browser/device simulation, Lighthouse, Core Web Vitals, keyword volume, ranking, competitor intelligence, live trends, user accounts, persistent history, or production integrations.

## Run locally

Python 3.11+ is required.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` and POST `/api/analyze` with:

```json
{"url":"https://example.com"}
```

Open `http://127.0.0.1:8000/` for the responsive application shell. It is installable as a PWA on mobile and desktop browsers. iOS, Android, Windows, macOS, and Linux users install it through their browser's “Add to Home Screen” or “Install app” flow. This is a single web app surface, not separate native binaries.

Run tests with `pytest`.

## Security notes

- Only HTTP on port 80 and HTTPS on port 443 are accepted.
- Every redirect destination is revalidated; redirects are limited to five.
- DNS answers must all be globally routable and are pinned by a request-scoped resolver.
- Responses are bounded to 2 MiB and use a 12-second total timeout.
- Hosting-layer network egress controls are still recommended.
- This prototype has not undergone independent penetration testing or production security review. Do not expose it publicly without authentication, rate limiting, abuse monitoring, logging controls, and a deployment security review.

## ALL'AS integration boundary

No production Supabase connection, migrations, secrets, or external writes are included. Add integration adapters only after schema and authorization review. Any future evidence records should preserve source URL, fetch time, method, measured values, limitations, and verification state.
