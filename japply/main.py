from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from japply import mailer, subscribers
from japply.config import settings
from japply.db import Base, Change, Page, Session, engine, now
from japply.fetcher import load_targets
from japply.watcher import run_check


def check_is_due():
    """True if no check has run lately, for example because the computer was off."""
    with Session() as session:
        last = session.scalar(select(func.max(Page.checked_at)))
    return last is None or now() - last > timedelta(hours=24)


@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    scheduler = BackgroundScheduler(
        timezone=settings.timezone, job_defaults={"misfire_grace_time": 12 * 3600}
    )
    scheduler.add_job(run_check, "cron", hour=settings.check_hour)
    if check_is_due():
        scheduler.add_job(run_check)
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)


app = FastAPI(title="Japply", lifespan=lifespan)
app.include_router(subscribers.router)


class CheckSummary(BaseModel):
    checked: int
    readable: int
    changed: int
    email: str
    subscribers_emailed: int


class PageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    school: str
    covers: List[str]
    kind: str
    url: str
    result: Optional[str]
    detail: Optional[str]
    checked_at: Optional[datetime]


class ChangeOut(BaseModel):
    id: int
    school: str
    url: str
    found_at: datetime
    emailed_at: Optional[datetime]
    added: List[str]
    removed: List[str]


def as_utc(value):
    return value and value.replace(tzinfo=timezone.utc)


@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/docs")


@app.get("/pages", response_model=List[PageOut])
def list_pages():
    """Every page being watched and how its last check went."""
    watched = [target["url"] for target in load_targets(settings.school_list)]
    query = select(Page).where(Page.url.in_(watched)).order_by(Page.school, Page.id)
    with Session() as session:
        pages = session.scalars(query).all()
        for page in pages:
            page.checked_at = as_utc(page.checked_at)
        return [PageOut.model_validate(page) for page in pages]


@app.get("/changes", response_model=List[ChangeOut])
def list_changes(limit: int = 50):
    """The latest changes found, newest first."""
    query = select(Change).options(joinedload(Change.page)).order_by(Change.id.desc())
    with Session() as session:
        return [
            ChangeOut(
                id=change.id,
                school=change.page.school,
                url=change.page.url,
                found_at=as_utc(change.found_at),
                emailed_at=as_utc(change.emailed_at),
                added=change.added,
                removed=change.removed,
            )
            for change in session.scalars(query.limit(limit))
        ]


@app.post("/check", response_model=CheckSummary)
def check_now():
    """Check every page now. This can take a minute."""
    summary = run_check()
    if summary is None:
        raise HTTPException(409, "A check is already running")
    return summary


@app.post("/test-email")
def test_email():
    """Send yourself a sample email to confirm the mail settings."""
    try:
        outcome = mailer.send("Japply test email", "Your Japply email settings work.")
    except Exception as error:  # show the mail server's own message
        raise HTTPException(502, f"Could not send: {error}") from error
    return {"email": outcome}
