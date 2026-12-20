"""Digest delivery tests: ranking, per-user caps, and no-resend tracking."""

import os
import subprocess
import sys
import types
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker

import app.core.pipeline as pipeline
from app.email.sender import EmailSender
from app.models import Base, DigestDelivery, News, User
from app.models.news import NewsType

BACKEND_DIR = Path(__file__).resolve().parent.parent


class FakeEmailSender:
    """Capture digest calls instead of hitting the Brevo API."""

    def __init__(self):
        self.calls: list[dict] = []
        self.result = True

    def build_digest_articles(self, news_items, user_interests, scores=None):
        scores = scores or {}
        return [
            {
                "title": item.title,
                "summary": item.summary,
                "url": item.url,
                "category": item.category,
                "source": item.source,
                "news_type": getattr(item.news_type, "value", item.news_type),
                "relevance_score": scores.get(item.id),
            }
            for item in news_items
        ]

    def send_news_digest(self, **kwargs):
        self.calls.append(kwargs)
        return self.result


@pytest.fixture
def db(tmp_path, monkeypatch):
    """File-backed SQLite so the worker session is independent of the test one."""
    engine = create_engine(f"sqlite:///{tmp_path / 'digest.db'}")
    Base.metadata.create_all(bind=engine)
    session_local = sessionmaker(bind=engine)
    monkeypatch.setattr(pipeline, "SessionLocal", session_local)
    session = session_local()
    yield session
    session.close()


@pytest.fixture
def fake_sender(monkeypatch):
    sender = FakeEmailSender()
    monkeypatch.setattr(pipeline, "email_sender", sender)
    return sender


def _make_user(db, **overrides) -> User:
    data = {
        "email": "reader@example.com",
        "name": "Reader",
        "interests": ["AI"],
        "digest_max_articles": 10,
    }
    data.update(overrides)
    user = User(**data)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _make_news(db, count, category="AI", hours_ago=1, summary="A summary"):
    rows = []
    for i in range(count):
        news = News(
            title=f"Story {hours_ago}h-{i}",
            content="content",
            summary=summary,
            category=category,
            source="Test Source",
            url=f"https://example.com/{category}/{hours_ago}/{i}",
            published_at=datetime.now(timezone.utc)
            - timedelta(hours=hours_ago, minutes=i),
            news_type=NewsType.ARTICLE,
        )
        db.add(news)
        rows.append(news)
    db.commit()
    for row in rows:
        db.refresh(row)
    return rows


def _snapshots(news_rows):
    return [
        types.SimpleNamespace(
            id=n.id,
            title=n.title,
            summary=n.summary,
            category=n.category,
            source=n.source,
            url=n.url,
            news_type=n.news_type,
            published_at=n.published_at,
            created_at=n.created_at,
        )
        for n in news_rows
    ]


def _send(user, news_rows):
    pipeline._send_email_to_user(
        user, pipeline._group_news_by_category(_snapshots(news_rows))
    )


# ---------------------------------------------------------------------------
# Per-user cap (#1 + #4)
# ---------------------------------------------------------------------------


def test_caps_fifty_matches_to_user_preference(db, fake_sender):
    user = _make_user(db, digest_max_articles=3)
    _send(user, _make_news(db, 50))

    assert len(fake_sender.calls) == 1
    assert len(fake_sender.calls[0]["articles"]) == 3
    assert fake_sender.calls[0]["more_count"] == 47


def test_uses_default_when_user_preference_is_unset(db, fake_sender):
    user = _make_user(db, digest_max_articles=None)
    _send(user, _make_news(db, 50))

    assert len(fake_sender.calls[0]["articles"]) == pipeline.settings.digest_default_max_articles


def test_user_preference_cannot_exceed_hard_cap(db, fake_sender, monkeypatch):
    monkeypatch.setattr(
        pipeline,
        "settings",
        types.SimpleNamespace(
            digest_default_max_articles=10,
            digest_max_articles=5,
        ),
    )
    user = _make_user(db, digest_max_articles=999)
    _send(user, _make_news(db, 20))

    assert len(fake_sender.calls[0]["articles"]) == 5


def test_no_email_when_user_has_no_matching_interest(db, fake_sender):
    user = _make_user(db, interests=["Finance"])
    _send(user, _make_news(db, 5, category="AI"))

    assert fake_sender.calls == []


# ---------------------------------------------------------------------------
# Never resend (#3)
# ---------------------------------------------------------------------------


def test_skips_already_delivered_items(db, fake_sender):
    user = _make_user(db, digest_max_articles=10)
    news_rows = _make_news(db, 5)
    for news in news_rows[:2]:
        db.add(DigestDelivery(user_id=user.id, news_id=news.id))
    db.commit()

    _send(user, news_rows)

    sent_titles = {a["title"] for a in fake_sender.calls[0]["articles"]}
    assert sent_titles == {n.title for n in news_rows[2:]}
    assert fake_sender.calls[0]["more_count"] == 0


def test_records_deliveries_after_successful_send(db, fake_sender):
    user = _make_user(db, digest_max_articles=3)
    news_rows = _make_news(db, 5)

    _send(user, news_rows)

    recorded = {
        row.news_id for row in db.query(DigestDelivery).filter_by(user_id=user.id).all()
    }
    sent_ids = {
        n.id for n in news_rows if n.title in {a["title"] for a in fake_sender.calls[0]["articles"]}
    }
    assert recorded == sent_ids
    assert len(recorded) == 3


def test_does_not_record_deliveries_when_send_fails(db, fake_sender):
    fake_sender.result = False
    user = _make_user(db, digest_max_articles=3)

    _send(user, _make_news(db, 5))

    assert db.query(DigestDelivery).count() == 0


def test_no_email_when_everything_was_already_delivered(db, fake_sender):
    user = _make_user(db)
    news_rows = _make_news(db, 3)
    for news in news_rows:
        db.add(DigestDelivery(user_id=user.id, news_id=news.id))
    db.commit()

    _send(user, news_rows)

    assert fake_sender.calls == []


def test_record_deliveries_survives_a_concurrent_duplicate(db):
    """A racing run that inserts one row first must not lose the others."""
    user = _make_user(db)
    news_rows = _make_news(db, 3)
    db.add(DigestDelivery(user_id=user.id, news_id=news_rows[0].id))
    db.commit()

    pipeline._record_deliveries(db, user.id, [n.id for n in news_rows])

    recorded = {
        row.news_id for row in db.query(DigestDelivery).filter_by(user_id=user.id).all()
    }
    assert recorded == {n.id for n in news_rows}


def test_delivery_is_per_user(db, fake_sender):
    """One user's deliveries must not suppress another user's digest."""
    first = _make_user(db, email="first@example.com")
    second = _make_user(db, email="second@example.com")
    news_rows = _make_news(db, 2)
    for news in news_rows:
        db.add(DigestDelivery(user_id=first.id, news_id=news.id))
    db.commit()

    _send(first, news_rows)
    _send(second, news_rows)

    assert len(fake_sender.calls) == 1
    assert fake_sender.calls[0]["user_email"] == "second@example.com"


def test_rerun_does_not_resend_the_same_items(db, fake_sender):
    """The core regression: running delivery twice emails each story once."""
    user = _make_user(db, digest_max_articles=3)
    news_rows = _make_news(db, 3)

    _send(user, news_rows)
    _send(user, news_rows)

    assert len(fake_sender.calls) == 1


def test_next_digest_only_contains_new_items(db, fake_sender):
    user = _make_user(db, digest_max_articles=10)
    first_batch = _make_news(db, 2, hours_ago=2)
    _send(user, first_batch)

    second_batch = _make_news(db, 3, hours_ago=1)
    _send(user, first_batch + second_batch)

    assert len(fake_sender.calls) == 2
    assert len(fake_sender.calls[1]["articles"]) == 3
    assert {a["title"] for a in fake_sender.calls[1]["articles"]} == {
        n.title for n in second_batch
    }


# ---------------------------------------------------------------------------
# Ranking (#1)
# ---------------------------------------------------------------------------


def _candidate(news_id, *, category="AI", hours_ago=1, summary="s", source="Test Source"):
    return types.SimpleNamespace(
        id=news_id,
        category=category,
        summary=summary,
        source=source,
        published_at=datetime.now(timezone.utc) - timedelta(hours=hours_ago),
        created_at=datetime.now(timezone.utc) - timedelta(hours=hours_ago),
    )


def test_ranking_prefers_fresher_news():
    old = _candidate(1, hours_ago=24 * 6)
    fresh = _candidate(2, hours_ago=1)

    ranked = pipeline._rank_digest_candidates([old, fresh], ["AI"])

    assert [item.id for _score, item in ranked] == [2, 1]


def test_ranking_prefers_interest_match_over_off_topic():
    off_topic = _candidate(1, category="Sports", hours_ago=1)
    on_topic = _candidate(2, category="AI", hours_ago=1)

    ranked = pipeline._rank_digest_candidates([off_topic, on_topic], ["AI"])

    assert [item.id for _score, item in ranked] == [2, 1]


def test_ranking_handles_naive_timestamps():
    item = _candidate(1)
    item.published_at = datetime.now() - timedelta(hours=1)  # naive, as SQLite stores it

    ranked = pipeline._rank_digest_candidates([item], ["AI"])

    assert 0.0 <= ranked[0][0] <= 1.0


# ---------------------------------------------------------------------------
# Source diversity
# ---------------------------------------------------------------------------


def _ranked(items, interests=("AI",)):
    return pipeline._rank_digest_candidates(items, list(interests))


def test_selection_does_not_let_one_source_fill_the_digest():
    items = [_candidate(i, hours_ago=0) for i in range(1, 11)]
    items.append(_candidate(99, hours_ago=5, source="Other Channel"))

    selected = pipeline._select_diverse_candidates(_ranked(items), 10)

    sources = [item.source for _score, item in selected]
    assert len(selected) == 10
    assert "Other Channel" in sources


def test_selection_caps_a_dominant_source_while_others_have_supply():
    items = [_candidate(i, hours_ago=0, source="Big Channel") for i in range(1, 21)]
    items += [_candidate(100 + i, hours_ago=2, source="Small Channel") for i in range(5)]

    selected = pipeline._select_diverse_candidates(_ranked(items), 10)

    counts = {}
    for _score, item in selected:
        counts[item.source] = counts.get(item.source, 0) + 1
    # ceil(10 / 2 sources) = 5, so even the dominant source is capped.
    assert counts == {"Big Channel": 5, "Small Channel": 5}


def test_selection_matches_top_n_for_a_single_source():
    items = [_candidate(i, hours_ago=i) for i in range(1, 6)]

    ranked = _ranked(items)
    selected = pipeline._select_diverse_candidates(ranked, 3)

    assert [item.id for _score, item in selected] == [item.id for _score, item in ranked[:3]]


def test_selection_keeps_score_order_within_a_source():
    items = [_candidate(i, hours_ago=i) for i in range(1, 6)]

    selected = pipeline._select_diverse_candidates(_ranked(items), 5)

    scores = [score for score, _item in selected]
    assert scores == sorted(scores, reverse=True)


def test_selection_handles_empty_and_zero_limit():
    assert pipeline._select_diverse_candidates([], 10) == []
    assert pipeline._select_diverse_candidates(_ranked([_candidate(1)]), 0) == []


# ---------------------------------------------------------------------------
# Full delivery loop (async batching)
# ---------------------------------------------------------------------------


async def test_deliver_digests_skips_when_nothing_new_stored(monkeypatch):
    called = []

    async def fake_send(users, stored):
        called.append(users)

    monkeypatch.setattr(pipeline, "_send_emails_to_users", fake_send)
    await pipeline._deliver_digests([])
    assert called == []


async def test_deliver_digests_batches_subscribers(monkeypatch):
    users = [types.SimpleNamespace(id=i) for i in range(1, 6)]
    batches = []

    def fake_iter(page_size):
        yield from users

    async def fake_send(batch, stored):
        batches.append([u.id for u in batch])

    monkeypatch.setattr(pipeline, "_iter_digest_subscribers", fake_iter)
    monkeypatch.setattr(pipeline, "_send_emails_to_users", fake_send)
    monkeypatch.setattr(
        pipeline,
        "settings",
        types.SimpleNamespace(digest_user_page_size=1000, digest_batch_size=2),
    )

    await pipeline._deliver_digests([object()])

    assert batches == [[1, 2], [3, 4], [5]]


# ---------------------------------------------------------------------------
# Email sender behavior
# ---------------------------------------------------------------------------


def test_build_digest_articles_filters_and_carries_scores():
    sender = EmailSender()
    items = [
        types.SimpleNamespace(
            id=1, title="AI one", summary="s", url="https://example.com/1",
            category="AI", source="Src", news_type=NewsType.ARTICLE,
        ),
        types.SimpleNamespace(
            id=2, title="Finance one", summary="s", url="https://example.com/2",
            category="Finance", source="Src", news_type=NewsType.ARTICLE,
        ),
    ]

    articles = sender.build_digest_articles(items, ["AI"], {1: 0.9, 2: 0.1})

    assert [a["title"] for a in articles] == ["AI one"]
    assert articles[0]["relevance_score"] == 0.9
    assert articles[0]["news_type"] == "article"


def test_send_news_digest_renders_more_note(monkeypatch):
    sender = EmailSender()
    captured = {}

    def fake_send(to_email, subject, body, is_html=True):
        captured.update(
            to_email=to_email, subject=subject, body=body, is_html=is_html
        )
        return True

    monkeypatch.setattr(sender, "send_email", fake_send)
    ok = sender.send_news_digest(
        user_email="reader@example.com",
        user_name="Reader",
        articles=[
            {
                "title": "T",
                "summary": "S",
                "url": "https://example.com/x",
                "source": "Src",
                "category": "AI",
                "news_type": "article",
            }
        ],
        user_interests=["AI"],
        more_count=4,
    )

    assert ok is True
    assert captured["to_email"] == "reader@example.com"
    assert "AIPulse Digest" in captured["subject"]
    assert "4 more stories" in captured["body"]
    assert captured["is_html"] is True


def test_send_email_without_brevo_key_fails_cleanly(monkeypatch):
    import app.email.sender as sender_module

    monkeypatch.setattr(
        sender_module,
        "settings",
        types.SimpleNamespace(
            brevo=types.SimpleNamespace(
                api_key="", sender_email="", sender_name="AIPulse"
            ),
            admin_email="sender@example.com",
            frontend_url="",
        ),
    )

    assert EmailSender().send_email("reader@example.com", "Subject", "<p>Body</p>") is False


# ---------------------------------------------------------------------------
# Email template (dark mode on iPhone + CTA)
# ---------------------------------------------------------------------------


def _render_digest(more_count=0, title="Hello <script>alert('x')</script>"):
    sender = EmailSender()
    return sender.render_template(
        "news_digest.html",
        user_name="Reader",
        digest_date="December 13, 2026",
        timezone="UTC",
        articles=[
            {
                "title": title,
                "summary": "Summary text",
                "url": "https://example.com/story",
                "category": "AI",
                "source": "Test Source",
                "news_type": "article",
                "relevance_score": 0.87,
            }
        ],
        articles_count=1,
        sources_count=1,
        total_reading_time=1,
        user_interests=["AI"],
        unsubscribe_url="https://example.com/unsubscribe",
        preferences_url="https://example.com/settings",
        frontend_url="https://example.com",
        more_count=more_count,
    )


def test_template_renders_more_stories_note():
    html = _render_digest(more_count=12)
    assert "12 more stories matching your interests" in html


def test_template_omits_more_note_when_zero():
    html = _render_digest(more_count=0)
    assert "more stories matching your interests" not in html
    assert "more story matching your interests" not in html


def test_template_singular_more_note():
    html = _render_digest(more_count=1)
    assert "1 more story matching your interests" in html


def test_template_escapes_article_title():
    html = _render_digest(title="<script>alert('x')</script>")
    assert "<script>alert" not in html
    assert "&lt;script&gt;" in html


def test_template_declares_and_styles_dark_mode():
    html = _render_digest(more_count=3)

    # The color-scheme hints Apple Mail / iOS Mail use to pick dark styles.
    assert 'name="color-scheme" content="light dark"' in html
    assert 'name="supported-color-schemes" content="light dark"' in html
    assert "@media (prefers-color-scheme: dark)" in html

    # Every surface touched by this change has an explicit dark override.
    for selector in (
        ".article-card",
        ".article-title",
        ".article-summary",
        ".cta-card",
        ".cta-title",
        ".cta-text",
        ".more-note",
    ):
        dark_block = html.split("@media (prefers-color-scheme: dark)", 1)[1]
        dark_block = dark_block.split("/* Outlook.com dark mode */", 1)[0]
        assert selector in dark_block, f"{selector} missing from dark-mode styles"

    # Outlook.com dark mode also covers the new note.
    assert "[data-ogsc] .more-note" in html

    # The header keeps a solid background-color fallback (light and dark):
    # some dark-mode engines cannot parse gradients, treat the header as
    # background-less and darken its light text until it is unreadable.
    assert 'style="background-color:#1a4f3b;"' in html
    assert "background-color: #1a4f3b;" in html
    assert "background-color: #163f31 !important;" in html


def test_template_has_mobile_breakpoint_for_iphone():
    html = _render_digest()
    assert "@media (max-width: 480px)" in html


# ---------------------------------------------------------------------------
# Migration: upgrade -> downgrade -> upgrade on a scratch SQLite DB
# ---------------------------------------------------------------------------


def test_digest_migration_roundtrip(tmp_path):
    db_path = tmp_path / "migration.db"
    engine = create_engine(f"sqlite:///{db_path}")

    # Simulate the schema as it existed before this migration.
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        conn.execute(text("DROP TABLE digest_deliveries"))
        conn.execute(text("ALTER TABLE users DROP COLUMN digest_max_articles"))
        conn.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL)"))
        conn.execute(
            text("INSERT INTO alembic_version (version_num) VALUES ('4e3df588d7af')")
        )

    env = {**os.environ, "DATABASE_URL": f"sqlite:///{db_path}"}

    def run_alembic(*args):
        result = subprocess.run(
            [sys.executable, "-m", "alembic", *args],
            cwd=BACKEND_DIR,
            env=env,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr

    def columns():
        return {c["name"] for c in inspect(engine).get_columns("users")}

    def tables():
        return set(inspect(engine).get_table_names())

    run_alembic("upgrade", "head")
    assert "digest_max_articles" in columns()
    assert "digest_deliveries" in tables()

    run_alembic("downgrade", "-1")
    assert "digest_max_articles" not in columns()
    assert "digest_deliveries" not in tables()

    # Idempotent: running it again after a downgrade works.
    run_alembic("upgrade", "head")
    assert "digest_max_articles" in columns()
    assert "digest_deliveries" in tables()
