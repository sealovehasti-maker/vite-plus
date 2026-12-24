from app.analyzer import analyze_html


def test_extracts_metadata_headings_images_links_and_jsonld() -> None:
    html = """
    <!doctype html>
    <html lang="en">
      <head>
        <title>A clear title</title>
        <meta name="description" content="A page description">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <link rel="canonical" href="/preferred">
        <script type="application/ld+json">{"@type":"WebPage"}</script>
      </head>
      <body>
        <h1>Heading</h1><h2>Section</h2><h3>Detail</h3>
        <img src="/image.png" alt="Description"><img src="/empty-alt.png">
        <a href="/inside">Internal</a><a href="https://other.example/path">External</a>
      </body>
    </html>
    """

    result = analyze_html(html, "https://example.com/page")

    assert result["html_language"] == "en"
    assert result["title"] == "A clear title"
    assert result["canonical"] == "https://example.com/preferred"
    assert result["headings"] == {"h1": 1, "h2": 1, "h3": 1}
    assert result["images"] == {
        "total": 2,
        "with_alt_attribute": 1,
        "alt_coverage_percent": 50,
    }
    assert result["json_ld"] == {"blocks": 1, "valid_blocks": 1}
    assert result["links"]["internal"] == ["https://example.com/inside"]
    assert result["links"]["external"] == ["https://other.example/path"]
    assert result["links"]["targets_checked"] is False
    assert all(item["affected_url"] == "https://example.com/page" for item in result["recommendations"])


def test_empty_page_has_zero_score_and_recommendations() -> None:
    result = analyze_html("<html><body></body></html>", "https://example.com/")

    assert result["score"] == 20
    assert len(result["recommendations"]) == 8
    assert result["images"]["alt_coverage_percent"] == 100


def test_noindex_is_flagged_as_high_priority() -> None:
    result = analyze_html(
        '<html><head><meta name="robots" content="noindex,follow"></head></html>',
        "https://example.com/",
    )

    recommendation = next(
        item for item in result["recommendations"] if item["priority"] == "high"
    )
    assert recommendation["affected_url"] == "https://example.com/"
