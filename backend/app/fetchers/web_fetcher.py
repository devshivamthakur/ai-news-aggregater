from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

from app.config.settings import settings
from app.fetchers.base import safe_http_get
from app.fetchers.models import WebContent
from app.logging.logger import logger, safe_log_text, safe_log_url
from app.utils.errors import retry_on_failure
from app.utils.url_security import UnsafeUrlError


class WebScraper:
    """Scrape and extract content from web pages."""

    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        self.timeout = settings.fetcher.timeout

    @retry_on_failure(max_retries=3, delay=2.0)
    def fetch_content(self, url: str, source_name: str = "Web") -> WebContent | None:
        """Fetch and parse content from a web URL."""
        try:
            body, encoding = safe_http_get(
                url, headers=self.headers, timeout=self.timeout
            )
            try:
                text = body.decode(encoding, errors="replace")
            except LookupError:
                text = body.decode("utf-8", errors="replace")

            soup = BeautifulSoup(text, 'html.parser')

            # Extract title
            title = None
            if soup.find('h1'):
                title = soup.find('h1').text.strip()
            elif soup.find('title'):
                title = soup.find('title').text.strip()
            title = title or "No Title"

            # Extract main content
            content_elem = soup.find('article') or soup.find('main') or soup.find('body')
            if content_elem:
                # Remove script and style elements
                for elem in content_elem(['script', 'style', 'nav']):
                    elem.decompose()
                content = content_elem.get_text(separator=' ', strip=True)
            else:
                content = soup.get_text(separator=' ', strip=True)

            # Limit content length
            max_length = settings.fetcher.content_max_length
            content = content[:max_length] if len(content) > max_length else content

            return WebContent(
                title=title,
                content=content,
                url=url,
                published_at=datetime.now(timezone.utc),
                source=source_name
            )
        except (requests.RequestException, UnsafeUrlError) as e:
            logger.error("Failed to fetch %s: %s", safe_log_url(url), safe_log_text(e))
            return None
        except Exception as e:
            logger.error("Error parsing %s: %s", safe_log_url(url), safe_log_text(e))
            return None

    def fetch_multiple(self, urls: list[str], source_name: str = "Web") -> list[WebContent]:
        """Fetch content from multiple URLs."""
        results = []
        for url in urls:
            content = self.fetch_content(url, source_name)
            if content:
                results.append(content)
        return results


# Initialize global scraper instance
web_scraper = WebScraper()

# Convenience functions for backward compatibility
def fetch_web_content(url: str, source_name: str = "Web") -> WebContent | None:
    """Fetch content from a web URL."""
    return web_scraper.fetch_content(url, source_name)

def fetch_medium_post(url: str) -> WebContent | None:
    """Fetch a Medium blog post."""
    return web_scraper.fetch_content(url, "Medium")

def fetch_website_content(url: str) -> WebContent | None:
    """Fetch content from any website."""
    return web_scraper.fetch_content(url, "Web")


if __name__ == "__main__":
    # Test fetching web content
    try:
        scraper = WebScraper()
        content = scraper.fetch_content("https://example.com", "Example")
        if content:
            print(f"Title: {content.title}")
            print(f"Content length: {len(content.content)}")
        logger.info("Web scraper initialized and ready")
    except Exception as e:
        logger.error(f"Error in web scraper: {e}")
