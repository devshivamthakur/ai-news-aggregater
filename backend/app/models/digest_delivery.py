"""Per-user record of news items already delivered in a digest email."""

from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, UniqueConstraint

from app.models.base import Base


def _utcnow():
    return datetime.now(timezone.utc)


class DigestDelivery(Base):
    """Marks a news item as sent to a user so it is never emailed twice.

    One row per (user, news) pair. The unique constraint makes recording
    deliveries idempotent even when two aggregation runs overlap.
    """

    __tablename__ = "digest_deliveries"
    __table_args__ = (
        UniqueConstraint("user_id", "news_id", name="uq_digest_deliveries_user_news"),
        # Covers "which of these candidates were already sent to this user"
        # and future "last digest for user" queries.
        Index("ix_digest_deliveries_user_sent_at", "user_id", "sent_at"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    news_id = Column(
        Integer, ForeignKey("news.id", ondelete="CASCADE"), nullable=False
    )
    sent_at = Column(DateTime, default=_utcnow, nullable=False)

    def __repr__(self):
        return f"<DigestDelivery(user_id={self.user_id}, news_id={self.news_id})>"
