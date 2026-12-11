"""Abstract base fetcher for consistent news fetching patterns."""

import time
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urljoin

import requests

from app.config.settings import settings
from app.logging.logger import logger, safe_log_text, safe_log_url
from app.utils.url_security import UnsafeUrlError, validate_public_http_url

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.36"
    ),
    "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, application/json, */*;q=0.8",
}

# Reddit aggressively rate-limits generic/bot-like requests. Use a descriptive
# UA and prefer the JSON listing endpoint (handled in RSSScraper) when possible.
REDDIT_HEADERS = {
    "User-Agent": "ai-news-aggregater/1.0 (RSS news reader; +https://github.com/devshivamthakur/ai-news-aggregater)",
    "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, application/json, */*;q=0.8",
}


def safe_http_get(
    url: str,
    *,
    headers: dict[str, str] | None = None,
    timeout: int = 20,
    max_bytes: int | None = None,
    max_redirects: int | None = None,
    max_retries: int = 2,
) -> tuple[bytes, str]:
    """Fetch an HTTP(S) URL with SSRF and response-size protections.

    Every hop (the initial URL and each redirect target) is validated to be a
    public http(s) destination, redirects are followed manually, and the body
    is streamed with a hard byte cap so a hostile server cannot exhaust memory.

    Retries transient 429 (rate limit) and 5xx responses a small number of
    times, respecting ``Retry-After`` when present.

    Returns:
        ``(body_bytes, encoding)``.

    Raises:
        UnsafeUrlError: On an unsafe URL, too many redirects, or oversized body.
        requests.RequestException: On network/HTTP errors.
    """
    max_bytes = max_bytes if max_bytes is not None else settings.fetcher.max_response_bytes
    max_redirects = (
        max_redirects if max_redirects is not None else settings.fetcher.max_redirects
    )
    headers = headers or DEFAULT_HEADERS
    current_url = url
    deadline = time.monotonic() + timeout

    for _ in range(max_redirects + 1):
        validate_public_http_url(current_url, resolve=True)
        for attempt in range(max_retries + 1):
            response = requests.get(
                current_url,
                headers=headers,
                timeout=timeout,
                allow_redirects=False,
                stream=True,
            )
            try:
                if 300 <= response.status_code < 400:
                    location = response.headers.get("location")
                    if not location:
                        raise UnsafeUrlError("Redirect response without a Location header")
                    current_url = urljoin(current_url, location)
                    break  # follow redirect (outer loop)

                # Retry on rate limit / transient server errors.
                if response.status_code == 429 or 500 <= response.status_code < 600:
                    if attempt < max_retries:
                        retry_after = response.headers.get("retry-after")
                        delay = 2.0 * (attempt + 1)
                        if retry_after:
                            try:
                                delay = min(float(retry_after), 10.0)
                            except ValueError:
                                pass
                        logger.warning(
                            "HTTP %s for %s; retrying in %.1fs (%s/%s)",
                            response.status_code,
                            safe_log_url(current_url),
                            delay,
                            attempt + 1,
                            max_retries,
                        )
                        time.sleep(delay)
                        continue

                response.raise_for_status()
                content_length = response.headers.get("content-length")
                if content_length:
                    try:
                        if int(content_length) > max_bytes:
                            raise UnsafeUrlError("Response is larger than the allowed limit")
                    except ValueError:
                        pass

                chunks: list[bytes] = []
                total = 0
                for chunk in response.iter_content(chunk_size=64 * 1024):
                    if not chunk:
                        continue
                    total += len(chunk)
                    if total > max_bytes:
                        raise UnsafeUrlError("Response exceeded the allowed size while streaming")
                    if time.monotonic() > deadline:
                        raise UnsafeUrlError("Response exceeded the time budget")
                    chunks.append(chunk)
                return b"".join(chunks), response.encoding or "utf-8"
            finally:
                response.close()
        else:
            # exhausted retries without a `break` (redirect) or return
            continue

    raise UnsafeUrlError("Too many redirects")


def fetch_feed_bytes(
    url: str,
    *,
    timeout: int = 20,
    headers: dict[str, str] | None = None,
) -> str | None:
    """Fetch a feed's raw content as text.

    Performs the HTTP request ourselves (instead of letting feedparser do it)
    so we can:
    - send a browser-like User-Agent,
    - honour a timeout,
    - ignore the server's ``Content-Type`` (GitHub raw serves feeds as
      ``text/plain``, which feedparser otherwise refuses to parse),
    - reject private/internal destinations and cap the response size.

    Returns the decoded body, or ``None`` on failure.
    """
    try:
        body, encoding = safe_http_get(url, timeout=timeout, headers=headers)
        try:
            return body.decode(encoding, errors="replace")
        except LookupError:
            return body.decode("utf-8", errors="replace")
    except UnsafeUrlError as e:
        logger.warning(
            "Refused to download feed %s: %s", safe_log_url(url), safe_log_text(e)
        )
        return None
    except requests.RequestException as e:
        logger.warning(
            "Failed to download feed %s: %s", safe_log_url(url), safe_log_text(e)
        )
        return None


class BaseFetcher(ABC):
    """Abstract base class for all news fetchers.

    Provides common patterns:
    - Retry mechanism for failed requests
    - Logging and error handling
    - Data validation with Pydantic
    - Timeout management
    """

    def __init__(self, timeout: int = 15, max_retries: int = 3):
        """Initialize fetcher with configuration.

        Args:
            timeout: Request timeout in seconds
            max_retries: Maximum retry attempts for failed requests
        """
        self.timeout = timeout
        self.max_retries = max_retries
        self.fetcher_name = self.__class__.__name__

    @abstractmethod
    def fetch(self) -> list[dict[str, Any]]:
        """Fetch news from source.

        Returns:
            List of article dictionaries with keys: url, title, content,
            summary, category, published_at, source, news_type

        Raises:
            Exception: If fetching fails after retries
        """
        pass

    @abstractmethod
    def validate_data(self, item: dict) -> bool:
        """Validate fetched item before processing.

        Args:
            item: Item dictionary to validate

        Returns:
            True if valid, False otherwise
        """
        pass

    def log_fetch_summary(self, count: int, duration: float, errors: int = 0):
        """Log standardized fetch summary.

        Args:
            count: Number of items fetched
            duration: Fetch duration in seconds
            errors: Number of errors encountered
        """
        logger.info(
            f"{self.fetcher_name}: Fetched {count} items in {duration:.2f}s "
            f"({errors} errors)" if errors else
            f"{self.fetcher_name}: Fetched {count} items in {duration:.2f}s"
        )

    def sanitize_text(self, text: str | None, max_length: int = 5000) -> str:
        """Sanitize and truncate text.

        Args:
            text: Text to sanitize
            max_length: Maximum length

        Returns:
            Sanitized text
        """
        if not text:
            return ""

        # Remove extra whitespace
        text = ' '.join(text.split())

        # Truncate if necessary
        if len(text) > max_length:
            text = text[:max_length].rsplit(' ', 1)[0] + "..."

        return text.strip()

    def ensure_published_date(self, date: datetime | None) -> datetime:
        """Ensure we have a valid published date.

        Args:
            date: Date to validate

        Returns:
            Provided date or current UTC time
        """
        if isinstance(date, datetime):
            return date
        return datetime.now(timezone.utc)


class FetcherRegistry:
    """Registry for managing fetchers."""

    _fetchers: dict[str, BaseFetcher] = {}

    @classmethod
    def register(cls, name: str, fetcher: BaseFetcher):
        """Register a fetcher.

        Args:
            name: Unique fetcher name
            fetcher: Fetcher instance
        """
        cls._fetchers[name] = fetcher
        logger.info(f"Registered fetcher: {name}")

    @classmethod
    def get(cls, name: str) -> BaseFetcher | None:
        """Get a registered fetcher.

        Args:
            name: Fetcher name

        Returns:
            Fetcher instance or None
        """
        return cls._fetchers.get(name)

    @classmethod
    def get_all(cls) -> dict[str, BaseFetcher]:
        """Get all registered fetchers."""
        return cls._fetchers.copy()

    @classmethod
    def unregister(cls, name: str):
        """Unregister a fetcher.

        Args:
            name: Fetcher name
        """
        if name in cls._fetchers:
            del cls._fetchers[name]
            logger.info(f"Unregistered fetcher: {name}")
