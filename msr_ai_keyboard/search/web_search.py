"""Public web search using DuckDuckGo's HTML results page.

Search result titles, snippets, and URLs are untrusted data. This module only
retrieves and parses result metadata; it never opens a result or executes it.
"""
from __future__ import annotations

from html.parser import HTMLParser
import socket
import urllib.error
import urllib.parse
import urllib.request

from msr_ai_keyboard.browser.controller import validate_public_destination


SEARCH_URL = "https://html.duckduckgo.com/html/"
MAX_RESPONSE_BYTES = 1_000_000
MAX_RESULTS = 10


class SearchError(RuntimeError):
    """Raised when public web search cannot safely complete."""


class SearchResult:
    __slots__ = ("title", "url", "snippet")

    def __init__(self, title: str, url: str, snippet: str) -> None:
        self.title = title
        self.url = url
        self.snippet = snippet

    def __repr__(self) -> str:
        return f"SearchResult(title={self.title!r}, url={self.url!r})"

    def __eq__(self, other) -> bool:
        return (
            isinstance(other, SearchResult)
            and (self.title, self.url, self.snippet)
            == (other.title, other.url, other.snippet)
        )


class _ResultParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.results: list[SearchResult] = []
        self._anchor = None
        self._snippet = None
        self._snippet_tag = None
        self._current_title = []
        self._current_url = ""
        self._current_snippet = []
        self._capture = None

    @staticmethod
    def _classes(attrs) -> set[str]:
        return set(dict(attrs).get("class", "").split())

    def handle_starttag(self, tag, attrs):
        classes = self._classes(attrs)
        values = dict(attrs)
        if tag == "a" and "result__a" in classes:
            self._anchor = True
            self._current_title = []
            self._current_url = values.get("href", "")
            self._capture = "title"
        elif "result__snippet" in classes:
            self._snippet = True
            self._snippet_tag = tag
            self._current_snippet = []
            self._capture = "snippet"

    def handle_data(self, data):
        if self._capture == "title" and self._anchor:
            self._current_title.append(data)
        elif self._capture == "snippet" and self._snippet:
            self._current_snippet.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._anchor:
            title = " ".join("".join(self._current_title).split())
            url = _unwrap_result_url(self._current_url)
            if title and url and len(self.results) < MAX_RESULTS:
                self.results.append(SearchResult(title[:300], url, ""))
            self._anchor = False
            self._capture = None
        elif self._snippet and tag == self._snippet_tag and self._capture == "snippet":
            snippet = " ".join("".join(self._current_snippet).split())[:600]
            if self.results and not self.results[-1].snippet:
                self.results[-1].snippet = snippet
            self._snippet = False
            self._snippet_tag = None
            self._capture = None


def _unwrap_result_url(raw_url: str) -> str:
    if not raw_url:
        return ""
    candidate = "https:" + raw_url if raw_url.startswith("//") else raw_url
    parsed = urllib.parse.urlparse(candidate)
    hostname = (parsed.hostname or "").lower()
    is_duckduckgo = (
        hostname == "duckduckgo.com"
        or hostname.endswith(".duckduckgo.com")
    )
    # Reject deceptive hosts such as duckduckgo.com.attacker.example.
    if hostname.startswith("duckduckgo.com."):
        return ""
    if is_duckduckgo and parsed.path == "/l/":
        values = urllib.parse.parse_qs(parsed.query)
        target = values.get("uddg", [""])[0]
        target_parsed = urllib.parse.urlparse(target)
        if target_parsed.scheme in {"http", "https"} and target_parsed.hostname:
            return target
        return ""
    if parsed.scheme in {"http", "https"} and parsed.hostname:
        return candidate
    return ""


def parse_search_results(document: str, limit: int = MAX_RESULTS) -> list[SearchResult]:
    if type(limit) is not int or not 1 <= limit <= MAX_RESULTS:
        raise ValueError(f"limit must be between 1 and {MAX_RESULTS}.")
    parser = _ResultParser()
    parser.feed(document[:MAX_RESPONSE_BYTES])
    unique = []
    seen = set()
    for result in parser.results:
        if result.url in seen:
            continue
        seen.add(result.url)
        unique.append(result)
        if len(unique) >= limit:
            break
    return unique


class _SearchRedirectHandler(urllib.request.HTTPRedirectHandler):
    max_redirections = 4
    max_repeats = 2

    def __init__(self, resolver=None):
        super().__init__()
        self._resolver = resolver

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        try:
            if not newurl.lower().startswith("https://"):
                raise ValueError("Search redirects must remain on HTTPS.")
            validate_public_destination(newurl, self._resolver)
        except ValueError as exc:
            raise SearchError(f"Unsafe search redirect rejected: {exc}") from exc
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def search_web(query: str, *, resolver=None, max_results: int = MAX_RESULTS) -> list[SearchResult]:
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Enter a search query.")
    clean_query = " ".join(query.split())
    if len(clean_query) > 300:
        raise ValueError("Search queries are limited to 300 characters.")
    if type(max_results) is not int or not 1 <= max_results <= MAX_RESULTS:
        raise ValueError(f"max_results must be between 1 and {MAX_RESULTS}.")

    try:
        validate_public_destination(SEARCH_URL, resolver)
        url = SEARCH_URL + "?" + urllib.parse.urlencode({"q": clean_query})
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), _SearchRedirectHandler(resolver)
        )
        request = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; MSR-Tech-AI-Keyboard/1.0)",
                "Accept": "text/html",
            },
        )
        with opener.open(request, timeout=15) as response:
            if response.status != 200:
                raise SearchError(f"Search provider returned HTTP {response.status}.")
            final_url = response.geturl()
            validate_public_destination(final_url, resolver)
            content_type = response.headers.get("Content-Type", "")
            if "text/html" not in content_type.lower():
                raise SearchError("Search provider returned an unexpected content type.")
            body = response.read(MAX_RESPONSE_BYTES + 1)
            if len(body) > MAX_RESPONSE_BYTES:
                raise SearchError("Search response exceeded the 1 MB safety limit.")
        document = body.decode("utf-8", errors="replace")
        results = parse_search_results(document, max_results)
        if not results:
            raise SearchError("No search results were found. The search provider may have changed its page format.")
        safe_results = []
        for result in results:
            try:
                validate_public_destination(result.url, resolver)
            except ValueError:
                continue
            safe_results.append(result)
        return safe_results
    except SearchError:
        raise
    except (OSError, urllib.error.URLError, TimeoutError, ValueError, socket.gaierror) as exc:
        raise SearchError(f"Web search failed: {exc}") from exc
