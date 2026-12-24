from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.analyzer import analyze_html
from app.fetcher import FetchError, fetch_public_html

app = FastAPI(
    title="ALL'AS Universal SEO Intelligence",
    version="0.1.0",
    description=(
        "Read-only analyzer for a single public HTML page. "
        "Its score is a heuristic, not a search ranking prediction."
    ),
)

APP_DIR = Path(__file__).resolve().parent
STATIC_DIR = APP_DIR / "static"

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/manifest.webmanifest", include_in_schema=False)
async def manifest() -> FileResponse:
    return FileResponse(STATIC_DIR / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/sw.js", include_in_schema=False)
async def service_worker() -> FileResponse:
    return FileResponse(STATIC_DIR / "sw.js", media_type="application/javascript")


class AnalyzeRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048)


@app.post("/api/analyze")
async def analyze(request: AnalyzeRequest) -> dict[str, object]:
    try:
        html, final_url = await fetch_public_html(request.url)
    except FetchError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    result = analyze_html(html, final_url)
    result["fetched_at"] = datetime.now(timezone.utc).isoformat()
    result["method"] = "single public-page HTTP GET"
    result["verification_state"] = "UNVERIFIED_PROTOTYPE_EVIDENCE"
    result["limitations"] = [
        "Only one page was fetched.",
        "Link targets were extracted but not checked.",
        "The score is a transparent heuristic, not a ranking prediction.",
    ]
    return result
