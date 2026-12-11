"""Focused regression tests for the security hardening changes."""

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.schemas.auth import PasswordChange, UserRegister, UserUpdate
from app.logging.logger import safe_log_text, safe_log_url
from app.models import Base
from app.models.news import News
from app.services.category_service import CategoryService
from app.storage.cache import RedisCache
from app.storage.db import mask_db_url
from app.utils.url_security import (
    UnsafeUrlError,
    is_safe_http_url,
    validate_public_http_url,
)


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/feed",
        "http://10.0.0.5/feed",
        "http://169.254.169.254/latest/meta-data",
        "http://[::1]/feed",
        "javascript:alert(1)",
        "file:///etc/passwd",
        "https://user:pass@example.com/feed",
    ],
)
def test_unsafe_urls_rejected(url):
    with pytest.raises(UnsafeUrlError):
        validate_public_http_url(url, resolve=False)


def test_public_url_allowed():
    assert validate_public_http_url("https://example.com/feed.xml", resolve=False)
    assert is_safe_http_url("https://example.com/article")
    assert not is_safe_http_url("javascript:alert(1)")


def test_log_values_are_sanitized():
    sanitized = safe_log_text("evil\r\nINFO forged\x1b[31m")
    assert "\n" not in sanitized and "\r" not in sanitized
    assert "\x1b" not in sanitized
    assert safe_log_url("https://user:pw@example.com/secret?token=abc") == (
        "https://example.com"
    )


def test_database_url_credentials_are_masked():
    assert "s3cret" not in mask_db_url("postgresql://user:s3cret@db.example.com/app")
    masked = mask_db_url("postgresql://db.example.com/app?password=s3cret&sslmode=require")
    assert "s3cret" not in masked
    assert "sslmode=require" in masked
    assert mask_db_url("sqlite:///local.db") == "sqlite:///local.db"


def test_password_schemas_enforce_bcrypt_byte_limit():
    with pytest.raises(ValidationError):
        UserRegister(email="a@example.com", password="a" * 73, name="A")
    with pytest.raises(ValidationError):
        PasswordChange(current_password="ok", new_password="é" * 37)  # 74 bytes
    # Exactly 72 bytes is accepted by bcrypt.
    assert UserRegister(email="a@example.com", password="a" * 72, name="A")


def test_interests_are_normalized_and_bounded():
    update = UserUpdate(interests=[" AI ", "AI", "", "Technology"])
    assert update.interests == ["AI", "Technology"]
    with pytest.raises(ValidationError):
        UserUpdate(interests=["x" * 101])
    with pytest.raises(ValidationError):
        UserUpdate(interests=[f"topic-{i}" for i in range(51)])


def test_news_model_rejects_unsafe_url():
    with pytest.raises(ValueError):
        News(title="Bad", url="javascript:alert(1)")
    news = News(title="Good", url="https://example.com/a")
    assert news.url == "https://example.com/a"


def test_category_lookup_treats_like_wildcards_literally():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(bind=engine)
    db = sessionmaker(bind=engine)()
    try:
        svc = CategoryService(db)
        svc.create(name="AI")
        assert svc.get_by_name("A%") is None
        assert svc.get_by_name("ai").name == "AI"
    finally:
        db.close()


def test_cache_keys_are_namespaced():
    cache = RedisCache()
    assert cache.generate_key("news_list", 1).startswith(f"{RedisCache.NAMESPACE}:")


def test_pooler_disables_prepared_statements(monkeypatch):
    from app.storage.db import _connect_args

    monkeypatch.delenv("DB_PREPARE_THRESHOLD", raising=False)
    pooler = "postgresql://user:pass@pooler.example.com:6543/postgres"
    assert _connect_args(pooler) == {"prepare_threshold": None}
    assert _connect_args("postgresql://user:pass@db.example.com:5432/app") == {}
    assert _connect_args("sqlite:///local.db") == {}


def test_prepare_threshold_can_be_overridden(monkeypatch):
    from app.storage.db import _connect_args

    monkeypatch.setenv("DB_PREPARE_THRESHOLD", "none")
    assert _connect_args("postgresql://u:p@db.example.com:5432/app") == {
        "prepare_threshold": None
    }
    monkeypatch.setenv("DB_PREPARE_THRESHOLD", "3")
    assert _connect_args("postgresql://u:p@db.example.com:5432/app") == {
        "prepare_threshold": 3
    }
