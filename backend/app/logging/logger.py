import logging
import re
import sys
from urllib.parse import urlsplit

from app.config.settings import settings

# C0 control characters except tab/newline (which we escape explicitly).
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def safe_log_text(value: object, max_length: int = 200) -> str:
    """Escape log-record delimiters and control bytes from untrusted text.

    Remote titles, URLs, and exception messages can contain CR/LF or terminal
    escape sequences. Logging them raw lets an attacker forge extra log records
    or inject control sequences into operator terminals.
    """
    text = str(value)
    text = text.replace("\r", "\\r").replace("\n", "\\n")
    text = _CONTROL_RE.sub("", text)
    if len(text) > max_length:
        text = text[:max_length] + "..."
    return text


def safe_log_url(url: object, max_length: int = 200) -> str:
    """Log only the origin of a URL, never credentials, path, or query values."""
    try:
        parts = urlsplit(str(url))
        if not parts.scheme or not parts.hostname:
            return "<invalid-url>"
        netloc = parts.hostname
        if parts.port:
            netloc = f"{netloc}:{parts.port}"
        return safe_log_text(f"{parts.scheme}://{netloc}", max_length)
    except Exception:
        return "<invalid-url>"


def mask_email(email: object) -> str:
    """Mask a recipient address before logging it (keeps the domain)."""
    text = str(email or "")
    local, sep, domain = text.partition("@")
    if not sep:
        return safe_log_text(text, 40)
    return f"{local[:1]}***@{safe_log_text(domain, 60)}"


def setup_logger(name: str = "ai_news_aggregater") -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, settings.log_level.upper(), logging.INFO))

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger


logger = setup_logger()
