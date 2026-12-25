"""Sign up, confirm and unsubscribe, and the emails each subscriber gets."""

import logging
import secrets
from datetime import timedelta
from itertools import groupby
from typing import List, Literal
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, EmailStr
from sqlalchemy import delete, func, select, update

from japply import emails, mailer
from japply.config import settings
from japply.courses import (
    Matches,
    Suggestion,
    find_matches,
    related_subjects,
    suggest_subjects,
    wanted_subjects,
)
from japply.db import Change, Session, Subscriber, now
from japply.limits import DailyLimit, visitor

log = logging.getLogger("uvicorn.error")

TERMS_VERSION = "2026-12-25"  # change it with web/app/terms/page.tsx
RESEND_AFTER = timedelta(minutes=5)
FORGET_AFTER = timedelta(days=7)
MAX_UNCONFIRMED = 5  # per address, so nobody can flood a stranger's inbox

by_visitor = DailyLimit(settings.signups_per_visitor)
by_everyone = DailyLimit(settings.signups_per_day)

router = APIRouter(prefix="/api", tags=["website"])


class Options(BaseModel):
    courses: List[str]


class SignUp(BaseModel):
    email: EmailStr
    course: str
    accept_terms: Literal[True]
    nickname: str = ""  # hidden on the website, so only a bot fills it in


class Token(BaseModel):
    token: str


class Confirmed(BaseModel):
    course: str


def _require_course(course):
    if course not in related_subjects():
        raise HTTPException(422, "Unknown course")


@router.get("/options", response_model=Options)
def options():
    return {"courses": sorted(related_subjects())}


@router.get("/suggestions", response_model=List[Suggestion])
def suggestions(search: str):
    """Subjects to pick when the search is the name of a course, such as cosmology."""
    search = search.strip()
    return suggest_subjects(search) if len(search) >= 3 else []


@router.get("/matches", response_model=Matches)
def matches(course: str):
    """Courses in the chosen subject, then courses in related subjects."""
    _require_course(course)
    return find_matches(course)


@router.post("/subscriptions", status_code=202)
def sign_up(form: SignUp, request: Request):
    """Send a confirmation link. The answer never reveals whether the address is known."""
    _require_course(form.course)
    if form.nickname:
        return {"status": "check your inbox"}
    if not by_visitor.use(visitor(request.client.host)):
        raise HTTPException(429, "Too many sign-ups from this address today")
    email = form.email.lower()
    with Session() as session:
        rows = session.scalars(select(Subscriber).where(Subscriber.email == email)).all()
        subscriber = next((row for row in rows if row.course == form.course), None)
        if subscriber is None:
            if sum(row.confirmed_at is None for row in rows) >= MAX_UNCONFIRMED:
                return {"status": "check your inbox"}
            subscriber = Subscriber(
                email=email,
                course=form.course,
                token=secrets.token_urlsafe(32),
                terms_version=TERMS_VERSION,
            )
            session.add(subscriber)
        elif subscriber.mailed_at and now() - subscriber.mailed_at < RESEND_AFTER:
            return {"status": "check your inbox"}

        if subscriber.confirmed_at:
            message = emails.already_confirmed(subscriber.course)
        else:
            message = emails.confirmation(subscriber.course, _link("confirm", subscriber))
        if not by_everyone.use():
            log.warning("Reached SIGNUPS_PER_DAY, so new sign-ups are refused for now")
            raise HTTPException(429, "Too many sign-ups today")
        try:
            _send(subscriber, message)
        except Exception as error:  # nothing is saved, so trying again works
            log.exception("Could not send a confirmation email")
            raise HTTPException(502, "Could not send the email") from error
        subscriber.mailed_at = now()
        session.commit()
    return {"status": "check your inbox"}


@router.post("/subscriptions/confirm", response_model=Confirmed)
def confirm(form: Token):
    with Session() as session:
        subscriber = session.scalar(select(Subscriber).where(Subscriber.token == form.token))
        if subscriber is None:
            raise HTTPException(404, "This link no longer works")
        # Checked in the update itself, so opening the link twice sends one welcome email.
        first_time = session.execute(
            update(Subscriber)
            .where(Subscriber.id == subscriber.id, Subscriber.confirmed_at.is_(None))
            .values(
                confirmed_at=now(),
                last_change_id=select(func.coalesce(func.max(Change.id), 0)).scalar_subquery(),
            )
        ).rowcount
        session.commit()
        if first_time:
            try:
                course = subscriber.course
                _send(subscriber, emails.welcome(course, find_matches(course)))
            except Exception:  # they are subscribed and the page shows the same list
                log.exception("Could not send a welcome email")
        return {"course": subscriber.course}


@router.post("/subscriptions/unsubscribe", status_code=204)
def unsubscribe(form: Token):
    """Delete everything held for this address. A second click is not an error."""
    with Session() as session:
        email = select(Subscriber.email).where(Subscriber.token == form.token)
        session.execute(
            delete(Subscriber).where(Subscriber.email.in_(email)),
            execution_options={"synchronize_session": False},
        )
        session.commit()


def _link(page, subscriber):
    return f"{settings.website_url.rstrip('/')}/{page}?token={quote(subscriber.token)}"


def _send(subscriber, message):
    return mailer.send(message, to=subscriber.email, unsubscribe=_link("unsubscribe", subscriber))


def forget_unconfirmed(session):
    """Delete addresses whose owner never confirmed them."""
    session.execute(
        delete(Subscriber).where(
            Subscriber.confirmed_at.is_(None), Subscriber.mailed_at < now() - FORGET_AFTER
        )
    )
    session.commit()


def send_alerts(session):
    """Email each confirmed address the changes it has not had yet. Return how many were sent.

    A failed email leaves that person's changes pending until the next check.
    """
    latest = session.scalar(select(func.max(Change.id))) or 0
    behind = session.scalars(
        select(Subscriber)
        .where(Subscriber.confirmed_at.is_not(None), Subscriber.last_change_id < latest)
        .order_by(Subscriber.email, Subscriber.id)
    ).all()
    if not behind:
        return 0
    oldest = min(row.last_change_id for row in behind)
    changes = session.scalars(
        select(Change).where(Change.id > oldest).order_by(Change.id)
    ).all()

    sent = 0
    people = [list(rows) for _, rows in groupby(behind, key=lambda row: row.email)]
    for rows in people:
        wanted = {}  # change -> the subjects on that page this person cares about
        for row in rows:
            subjects = wanted_subjects(row.course)
            for change in changes:
                hits = subjects.intersection(change.page.covers)
                if hits and change.id > row.last_change_id:
                    wanted.setdefault(change, set()).update(hits)
        if wanted:
            try:
                _send(rows[0], emails.page_changes(wanted))
            except Exception:
                log.exception("Could not email a subscriber")
                continue
            sent += 1
        # A plain update, because the person may have unsubscribed meanwhile.
        session.execute(
            update(Subscriber)
            .where(Subscriber.id.in_([row.id for row in rows]))
            .values(last_change_id=latest),
            execution_options={"synchronize_session": False},
        )
        # Saved per person, so a crash can't email the same people twice.
        session.commit()
    return sent
