"""Check every page, record what changed and email it."""

import logging
import threading

from sqlalchemy import select

from japply import emails, mailer, subscribers
from japply.config import settings
from japply.db import Change, Page, Session, now
from japply.fetcher import READABLE, fetch_all, load_targets

log = logging.getLogger("uvicorn.error")

FAILURES_BEFORE_WARNING = 3

_running = threading.Lock()


def compare(old, new):
    """Return (added, removed) lines. Lines that only moved are ignored."""
    old_lines, new_lines = old.splitlines(), new.splitlines()
    old_set, new_set = set(old_lines), set(new_lines)
    added = [line for line in dict.fromkeys(new_lines) if line not in old_set]
    removed = [line for line in dict.fromkeys(old_lines) if line not in new_set]
    return added, removed


def record(session, row):
    """Store one fetch result. Return True if the page changed."""
    page = session.scalar(select(Page).where(Page.url == row["url"]))
    if page is None:
        page = Page(url=row["url"], failures=0, failure_reported=False)
        session.add(page)
    page.school, page.kind, page.covers = row["school"], row["kind"], row["covers"]
    page.result, page.detail, page.checked_at = row["result"], row["detail"], now()

    if row["result"] not in READABLE:
        # Keep the last good text, or the recovery would look like a change.
        page.failures += 1
        return False

    page.failures, page.failure_reported = 0, False
    previous, page.text = page.text, row["text"]
    if previous is None:
        return False
    added, removed = compare(previous, row["text"])
    if not added and not removed:
        return False
    session.add(Change(page=page, added=added, removed=removed))
    return True


def send_pending(session, watched):
    """Email everything not yet emailed. A failed send is retried at the next check.

    Only pages whose URL is in `watched` are reported as unreadable.
    """
    changes = session.scalars(
        select(Change).where(Change.emailed_at.is_(None)).order_by(Change.id)
    ).all()
    broken = session.scalars(
        select(Page).where(
            Page.failures >= FAILURES_BEFORE_WARNING,
            Page.failure_reported.is_(False),
            Page.url.in_(watched),
        )
    ).all()
    if not changes and not broken:
        return "nothing to send"

    try:
        outcome = mailer.send(emails.page_changes({c: c.page.covers for c in changes}, broken))
    except Exception as error:  # any mail problem must leave the changes pending
        log.exception("Could not send the alert email")
        return f"failed, will retry at the next check: {error}"
    for change in changes:
        change.emailed_at = now()
    for page in broken:
        page.failure_reported = True
    session.commit()
    return outcome


def run_check():
    """Check all pages once. Return a summary, or None if a check is already running."""
    if not _running.acquire(blocking=False):
        return None
    try:
        rows = fetch_all(load_targets(settings.school_list))
        with Session() as session:
            changed = sum([record(session, row) for row in rows])
            session.commit()
            email = send_pending(session, [row["url"] for row in rows])
            subscribers.forget_unconfirmed(session)
            emailed = subscribers.send_alerts(session)
        summary = {
            "checked": len(rows),
            "readable": sum(row["result"] in READABLE for row in rows),
            "changed": changed,
            "email": email,
            "subscribers_emailed": emailed,
        }
        log.info("Check finished: %s", summary)
        return summary
    finally:
        _running.release()
