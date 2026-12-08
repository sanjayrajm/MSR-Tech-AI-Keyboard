import pytest

from msr_ai_keyboard.search.web_search import (
    SearchError,
    SearchResult,
    _SearchRedirectHandler,
    parse_search_results,
    search_web,
)


SAMPLE = """
<div class="result">
<a class="result__a" href="https://example.com/page"> Example <b>Title</b> </a>
<a class="result__snippet">A useful description.</a>
</div>
<div class="result">
<a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fdocs.example.org%2Fguide">Docs Guide</a>
<a class="result__snippet">Documentation summary.</a>
</div>
<div class="result">
<a class="result__a" href="javascript:alert(1)">Bad script link</a>
<a class="result__snippet">Must not be included.</a>
</div>
"""


def test_parse_search_results_extracts_titles_snippets_and_safe_urls():
    results = parse_search_results(SAMPLE)
    assert results == [
        SearchResult("Example Title", "https://example.com/page", "A useful description."),
        SearchResult("Docs Guide", "https://docs.example.org/guide", "Documentation summary."),
    ]


def test_parse_search_results_deduplicates_and_limits():
    document = SAMPLE.replace("</div>", "</div>") + SAMPLE
    assert len(parse_search_results(document, limit=1)) == 1
    assert len(parse_search_results(document)) == 2


@pytest.mark.parametrize("limit", [0, -1, 11, True])
def test_parser_rejects_invalid_limit(limit):
    with pytest.raises(ValueError, match="limit"):
        parse_search_results(SAMPLE, limit)


def test_search_requires_query_and_bounds_length():
    with pytest.raises(ValueError, match="query"):
        search_web(" ")
    with pytest.raises(ValueError, match="300"):
        search_web("x" * 301)


def test_search_rejects_private_search_provider_dns():
    def resolver(host, port, type):
        return [(2, 1, 6, "", ("10.0.0.1", port))]
    with pytest.raises(SearchError, match="resolves to a private"):
        search_web("test", resolver=resolver)


def test_search_redirect_rejects_private_destination():
    def resolver(host, port, type):
        return [(2, 1, 6, "", ("192.168.1.2", port))]
    from urllib.request import Request
    handler = _SearchRedirectHandler(resolver)
    request = Request("https://html.duckduckgo.com/html/")
    with pytest.raises(SearchError, match="Unsafe search redirect"):
        handler.redirect_request(request, None, 302, "Found", {}, "https://internal.example/")


def test_search_result_parser_ignores_non_http_urls():
    html = '<a class="result__a" href="file:///C:/secret">Local file</a>'
    assert parse_search_results(html) == []



def test_parser_keeps_nested_snippet_markup():
    html = """
    <a class="result__a" href="https://example.com">Example</a>
    <div class="result__snippet">A <b>bold</b> and <span>nested</span> snippet.</div>
    """
    results = parse_search_results(html)
    assert results[0].snippet == "A bold and nested snippet."


def test_parser_does_not_unwrap_lookalike_duckduckgo_domain():
    html = """
    <a class="result__a" href="//duckduckgo.com.evil.example/l/?uddg=https%3A%2F%2Fattacker.example">Bad</a>
    """
    assert parse_search_results(html) == []


def test_search_redirect_rejects_http_downgrade():
    from urllib.request import Request
    handler = _SearchRedirectHandler()
    request = Request("https://html.duckduckgo.com/html/")
    with pytest.raises(SearchError, match="remain on HTTPS"):
        handler.redirect_request(request, None, 302, "Found", {}, "http://example.com/unsafe")



def test_parser_unwraps_absolute_duckduckgo_redirect():
    html = """
    <a class="result__a" href="https://duckduckgo.com/l/?uddg=https%3A%2F%2Fdocs.example.org%2Fguide">Guide</a>
    """
    assert parse_search_results(html)[0].url == "https://docs.example.org/guide"


def test_parser_accepts_protocol_relative_public_result():
    html = '<a class="result__a" href="//example.com/article">Article</a>'
    assert parse_search_results(html)[0].url == "https://example.com/article"
