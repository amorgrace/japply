import os

# Set before japply is imported, so tests never touch the real database or mail account.
os.environ.update(
    DATABASE_URL="sqlite://", ALERT_EMAIL="", SMTP_USER="", SMTP_PASSWORD="",
    MAIL_FROM="", REPLY_TO="",
)

import pytest  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from japply import main, subscribers, watcher  # noqa: E402
from japply.config import settings  # noqa: E402
from japply.db import Base, Session  # noqa: E402

URL = "https://example.edu/call"


@pytest.fixture(autouse=True)
def database(tmp_path, monkeypatch):
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(engine)
    Session.configure(bind=engine)
    monkeypatch.setattr(settings, "output_dir", tmp_path)
    subscribers.by_visitor.reset()
    subscribers.by_everyone.reset()


@pytest.fixture
def check(monkeypatch):
    """Run a check that sees the given text, or a failed fetch when text is None."""

    def run(text):
        row = {"url": URL, "school": "Test University", "kind": "page", "covers": ["Physics"]}
        if text is None:
            row.update(result="ERROR", detail="timeout", text="")
        else:
            row.update(result="OK", detail="", text=text)
        monkeypatch.setattr(watcher, "fetch_all", lambda targets: [row])
        monkeypatch.setattr(main, "load_targets", lambda path: [row])
        return watcher.run_check()

    return run


@pytest.fixture
def emails(tmp_path):
    return lambda: [p.read_text() for p in sorted((tmp_path / "emails").glob("*.txt"))]
