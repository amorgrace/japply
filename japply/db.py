from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import JSON, ForeignKey, UniqueConstraint, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

from japply.config import settings


def now():
    """Current UTC time, stored without a timezone because SQLite drops it."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


class Page(Base):
    """A page or PDF being watched, with the last text we managed to read."""

    __tablename__ = "pages"

    id: Mapped[int] = mapped_column(primary_key=True)
    url: Mapped[str] = mapped_column(unique=True)
    school: Mapped[str]
    kind: Mapped[str]
    covers: Mapped[List[str]] = mapped_column(JSON)
    text: Mapped[Optional[str]]
    result: Mapped[Optional[str]]
    detail: Mapped[Optional[str]]
    checked_at: Mapped[Optional[datetime]]
    failures: Mapped[int] = mapped_column(default=0)
    failure_reported: Mapped[bool] = mapped_column(default=False)


class Change(Base):
    __tablename__ = "changes"

    id: Mapped[int] = mapped_column(primary_key=True)
    page_id: Mapped[int] = mapped_column(ForeignKey("pages.id"))
    found_at: Mapped[datetime] = mapped_column(default=now)
    added: Mapped[List[str]] = mapped_column(JSON)
    removed: Mapped[List[str]] = mapped_column(JSON)
    emailed_at: Mapped[Optional[datetime]]

    page: Mapped[Page] = relationship()


class Subscriber(Base):
    """One address waiting for calls in one course. Deleted when they unsubscribe."""

    __tablename__ = "subscribers"
    __table_args__ = (UniqueConstraint("email", "course"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str]
    course: Mapped[str]
    country: Mapped[str] = mapped_column(default="IT")
    degree: Mapped[str] = mapped_column(default="MSc")
    token: Mapped[str] = mapped_column(unique=True)
    terms_version: Mapped[str]
    terms_accepted_at: Mapped[datetime] = mapped_column(default=now)
    mailed_at: Mapped[Optional[datetime]]
    confirmed_at: Mapped[Optional[datetime]]
    last_change_id: Mapped[int] = mapped_column(default=0)


engine = create_engine(settings.database_url)
Session = sessionmaker(engine)
