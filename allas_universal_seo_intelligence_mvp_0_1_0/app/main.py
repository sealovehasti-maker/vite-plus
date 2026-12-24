from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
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
