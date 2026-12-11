import json
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

import feedparser

from app.fetchers.base import REDDIT_HEADERS, fetch_feed_bytes
from app.fetchers.models import BlogPost
from app.logging.logger import logger, safe_log_text, safe_log_url
from app.utils.url_security import safe_link


class RSSScraper:
    """Scrape RSS feeds and return a list of blog posts."""

    def fetch_feed(
        self,
        feed_url: str,
        source_name: str,
        hours: int = 24,
        limit: int = 100,
    ) -> list[BlogPost]:
        """Fetch RSS feed and return a list of posts from the last N hours."""
        logger.info("Fetching RSS from %s: %s", safe_log_text(source_name), safe_log_url(feed_url))
        try:
            is_reddit = self._is_reddit_url(feed_url)
            headers = REDDIT_HEADERS if is_reddit else None

            # For Reddit, prefer the JSON listing endpoint: it's more reliable
            # than RSS and avoids Reddit's aggressive RSS rate limiting/blocking.
            if is_reddit:
                posts = self._fetch_reddit_json(feed_url, source_name, hours=hours, limit=limit)
                if posts:
                    logger.info(
                        "Successfully fetched %d posts from %s (reddit json)",
                        len(posts),
                        safe_log_text(source_name),
                    )
                    return posts
                logger.warning(
                    "Reddit JSON fetch returned no posts for %s, falling back to RSS",
                    safe_log_text(source_name),
                )

            raw = fetch_feed_bytes(feed_url, headers=headers)
            if raw is None:
                logger.warning("Could not retrieve RSS feed for %s", safe_log_text(source_name))
                return []

            feed = feedparser.parse(raw)
            if feed.bozo:
                logger.warning(
                    "RSS feed malformed for %s: %s",
                    safe_log_text(source_name),
                    safe_log_text(feed.bozo_exception),
                )

            cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours)
            posts = []

            for entry in feed.entries:
                # One malformed entry must not discard the rest of the feed.
                try:
                    published_time = self._parse_published_time(entry)
                    if published_time and published_time < cutoff_time:
                        logger.debug(
                            "Skipping old post: %s",
                            safe_log_text(getattr(entry, "title", "")),
                        )
                        continue

                    title = (getattr(entry, "title", None) or "Untitled").strip()
                    link = safe_link(getattr(entry, "link", None))
                    if not link:
                        logger.warning(
                            "Skipping entry with missing or unsafe link in %s",
                            safe_log_text(source_name),
                        )
                        continue

                    image_url = safe_link(self._extract_image_url(entry))
                    content = self._extract_content(entry)
                    author = self._extract_author(entry)

                    post = BlogPost(
                        title=title,
                        url=link,
                        source=source_name,
                        author=author,
                        content=content,
                        published_at=published_time or datetime.now(timezone.utc),
                        image_url=image_url,
                    )
                    posts.append(post)
                    if len(posts) >= limit:
                        logger.info(
                            "Reached limit of %d posts for %s",
                            limit,
                            safe_log_text(source_name),
                        )
                        break
                except Exception as entry_error:
                    logger.warning(
                        "Skipping malformed RSS entry for %s: %s",
                        safe_log_text(source_name),
                        safe_log_text(entry_error),
                    )
                    continue

            logger.info(
                "Successfully fetched %d posts from %s", len(posts), safe_log_text(source_name)
            )
            return posts

        except Exception as e:
            logger.error(
                "Error fetching or parsing RSS feed for %s: %s",
                safe_log_text(source_name),
                safe_log_text(e),
            )
            return []

    def _is_reddit_url(self, url: str) -> bool:
        host = (urlparse(url).hostname or "").lower()
        return host == "reddit.com" or host.endswith(".reddit.com")

    def _reddit_json_url(self, feed_url: str, limit: int) -> str:
        """Convert a Reddit feed/subreddit URL to a JSON listing URL.

        Accepts forms like:
          https://www.reddit.com/r/foo/.rss
          https://www.reddit.com/r/foo.rss
          https://www.reddit.com/r/foo/
          https://www.reddit.com/r/foo
        Returns a /hot.json listing URL (real, current posts).
        """
        parsed = urlparse(feed_url)
        # Normalize path: strip .rss/.xml suffix and trailing slashes
        path = parsed.path or ""
        for suffix in ("/.rss", ".rss", "/.xml", ".xml"):
            if path.lower().endswith(suffix):
                path = path[: -len(suffix)]
                break
        path = path.rstrip("/")
        # If it's already a .json endpoint, keep it (just ensure limit).
        if path.lower().endswith(".json"):
            base = f"{parsed.scheme}://{parsed.netloc}{path}"
        else:
            # Default to /hot for "real" current posts.
            base = f"{parsed.scheme}://{parsed.netloc}{path}/hot.json"
        # raw_json=1 avoids HTML-escaped entities in titles/selftext.
        sep = "&" if "?" in base else "?"
        # Preserve existing query params (e.g. t=day) but ensure limit/raw_json.
        query = parsed.query
        params = f"{query}&" if query else ""
        if "limit=" not in params.lower():
            params += f"limit={max(1, min(limit, 100))}&"
        if "raw_json=" not in params.lower():
            params += "raw_json=1&"
        return f"{base}?{params.rstrip('&')}"

    def _fetch_reddit_json(
        self,
        feed_url: str,
        source_name: str,
        *,
        hours: int,
        limit: int,
    ) -> list[BlogPost]:
        """Fetch posts from Reddit's JSON listing endpoint.

        This is more reliable than Reddit RSS (which is frequently rate-limited
        or blocked for bot-like clients) and returns the real current posts.
        """
        json_url = self._reddit_json_url(feed_url, limit)
        logger.info("Fetching Reddit JSON for %s: %s", safe_log_text(source_name), safe_log_url(json_url))

        # Small polite delay to avoid hitting Reddit's rate limit when multiple
        # subreddits are fetched close together.
        time.sleep(1.0)

        raw = fetch_feed_bytes(json_url, headers=REDDIT_HEADERS)
        if raw is None:
            return []

        try:
            payload = json.loads(raw)
        except Exception as e:
            logger.warning("Reddit JSON parse failed for %s: %s", safe_log_text(source_name), safe_log_text(e))
            return []

        children = (
            payload.get("data", {}).get("children", [])
            if isinstance(payload, dict)
            else []
        )

        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours)
        posts: list[BlogPost] = []

        for child in children:
            try:
                data = child.get("data", {}) if isinstance(child, dict) else {}
                if not isinstance(data, dict):
                    continue
                # Skip stickied/mod posts and removed items.
                if data.get("stickied"):
                    continue

                created = data.get("created_utc")
                published_time = None
                if created is not None:
                    try:
                        published_time = datetime.fromtimestamp(float(created), tz=timezone.utc)
                    except (TypeError, ValueError, OSError):
                        published_time = None

                if published_time and published_time < cutoff_time:
                    continue

                title = (data.get("title") or "Untitled").strip()
                # Prefer the discussion URL (permalink) so we link to the Reddit post.
                permalink = data.get("permalink")
                if permalink:
                    link = safe_link(f"https://www.reddit.com{permalink}")
                else:
                    link = safe_link(data.get("url_overridden_by_dest") or data.get("url"))
                if not link:
                    continue

                author = data.get("author")
                if author:
                    author = f"u/{author}"

                # Content: selftext for text posts, else link/title.
                selftext = (data.get("selftext") or "").strip()
                content = selftext if selftext else (data.get("url_overridden_by_dest") or data.get("url") or title)

                image_url = None
                preview = data.get("preview")
                if isinstance(preview, dict):
                    images = preview.get("images")
                    if isinstance(images, list) and images:
                        source = images[0].get("source", {}) if isinstance(images[0], dict) else {}
                        image_url = safe_link(source.get("url"))
                if not image_url:
                    thumb = data.get("thumbnail")
                    if isinstance(thumb, str) and thumb.startswith("http"):
                        image_url = safe_link(thumb)

                posts.append(
                    BlogPost(
                        title=title,
                        url=link,
                        source=source_name,
                        author=author,
                        content=content,
                        published_at=published_time or datetime.now(timezone.utc),
                        image_url=image_url,
                    )
                )
                if len(posts) >= limit:
                    break
            except Exception as entry_error:
                logger.warning(
                    "Skipping malformed Reddit entry for %s: %s",
                    safe_log_text(source_name),
                    safe_log_text(entry_error),
                )
                continue

        return posts

    def fetch_multiple_feeds(self, feeds: dict, hours: int = 24, limit: int = 20) -> list[BlogPost]:
        """Fetch from multiple RSS feeds.

        Args:
            feeds: Dict of {source_name: [urls]} pairs
            hours: Only return posts from last N hours
            limit: Maximum posts per feed
        """
        all_posts = []
        for source_name, urls in feeds.items():
            if isinstance(urls, list):
                for url in urls:
                    posts = self.fetch_feed(url, source_name, hours, limit)
                    all_posts.extend(posts)
            else:
                posts = self.fetch_feed(urls, source_name, hours, limit)
                all_posts.extend(posts)
        return all_posts

    def _parse_published_time(self, entry) -> datetime | None:
        """Parse the published time from a feed entry.

        Falls back through the common feedparser date fields and returns a
        timezone-aware UTC datetime, or None if no date is available.
        """
        for field in ("published_parsed", "updated_parsed", "created_parsed"):
            parsed = getattr(entry, field, None)
            if parsed:
                try:
                    return datetime(*parsed[:6], tzinfo=timezone.utc)
                except (TypeError, ValueError):
                    continue

        for field in ("published", "updated", "created"):
            raw = getattr(entry, field, None)
            if raw:
                try:
                    return datetime.fromisoformat(raw.replace("Z", "+00:00"))
                except (TypeError, ValueError):
                    continue

        return None

    def _extract_image_url(self, entry) -> str | None:
        """Extract a representative image URL from a feed entry if present."""
        # RSS media thumbnail / enclosure
        media_thumbnail = getattr(entry, "media_thumbnail", None)
        if isinstance(media_thumbnail, list) and media_thumbnail:
            url = media_thumbnail[0].get("url")
            if url:
                return url

        media_content = getattr(entry, "media_content", None)
        if isinstance(media_content, list) and media_content:
            url = media_content[0].get("url")
            if url:
                return url

        enclosure = getattr(entry, "enclosure", None)
        if enclosure and getattr(enclosure, "type", "").startswith("image/"):
            return getattr(enclosure, "href", None)

        return None

    def _extract_content(self, entry) -> str:
        """Extract the main content/summary text from a feed entry."""
        content = getattr(entry, "content", None)
        if isinstance(content, list) and content:
            value = content[0].get("value")
            if value:
                return value

        summary = getattr(entry, "summary", None)
        if summary:
            return summary

        description = getattr(entry, "description", None)
        return description or ""

    def _extract_author(self, entry) -> str | None:
        """Extract the author name from a feed entry if present."""
        author = getattr(entry, "author", None)
        if author:
            return author

        authors = getattr(entry, "authors", None)
        if isinstance(authors, list) and authors:
            return authors[0].get("name") if isinstance(authors[0], dict) else str(authors[0])

        return None


# Initialize scraper
rss_scraper = RSSScraper()
