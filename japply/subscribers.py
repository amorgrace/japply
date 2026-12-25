"""Sign up, confirm and unsubscribe, and the emails each subscriber gets."""

import logging
import secrets
from datetime import timedelta
from itertools import groupby
from typing import List, Literal
from urllib.parse import quote

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy import delete, func, select, update

from japply import mailer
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

log = logging.getLogger("uvicorn.error")

TERMS_VERSION = "2026-12-25"  # change it with web/app/terms/page.tsx
RESEND_AFTER = timedelta(minutes=5)
FORGET_AFTER = timedelta(days=7)
MAX_UNCONFIRMED = 5  # per address, so nobody can flood a stranger's inbox
MAX_COURSES = 10  # per section in the welcome email
WHEN = {
    "open": "open now",
    "upcoming": "not open yet",
    "unknown": "check the site for dates",
    "closed": "closed",
}

TAUGHT_IN = {"en": "in English", "it": "in Italian", "mixed": "partly in English"}

router = APIRouter(prefix="/api", tags=["website"])


class Options(BaseModel):
    courses: List[str]


class SignUp(BaseModel):
    email: EmailStr
    course: str
    accept_terms: Literal[True]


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
def sign_up(form: SignUp):
    """Send a confirmation link. The answer never reveals whether the address is known."""
    _require_course(form.course)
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

        subject, lines = _confirmation(subscriber)
        try:
            _send(subscriber, subject, lines)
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
                _send(subscriber, *_welcome(subscriber))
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


def _send(subscriber, subject, lines):
    unsubscribe_link = _link("unsubscribe", subscriber)
    footer = ["", "--", f"Stop these emails and delete your details: {unsubscribe_link}"]
    return mailer.send(
        subject,
        "\n".join([*lines, *footer]),
        to=subscriber.email,
        headers={"List-Unsubscribe": f"<{unsubscribe_link}>"},
    )


def _confirmation(subscriber):
    course = subscriber.course
    if subscriber.confirmed_at:
        return f"You already get {course} calls from Japply", [
            f"This address is already signed up for {course} MSc calls in Italy.",
            "There is nothing else to do. We'll email you when a call changes.",
        ]
    return "Confirm your email for Japply", [
        f"Confirm that you want an email when Italian universities open {course} MSc calls:",
        "",
        _link("confirm", subscriber),
        "",
        "If you didn't ask for this, ignore this email and we'll delete your address in a week.",
    ]


def _course_lines(title, found):
    if not found:
        return []
    lines = [title, ""]
    for match in found[:MAX_COURSES]:
        when = WHEN[match.status]
        if match.status == "open" and match.closes:
            when = f"open until {match.closes:%d %B %Y}"
        elif match.status == "upcoming":
            when = f"opens {match.opens:%d %B %Y}"
        details = "; ".join(filter(None, [TAUGHT_IN.get(match.language), when]))
        lines += [f"{match.course}, {match.school} ({details})", match.url]
        lines += [] if match.watched else ["We don't check this university yet, so look yourself."]
        lines.append("")
    if len(found) > MAX_COURSES:
        lines += [f"...and {len(found) - MAX_COURSES} more.", ""]
    return lines


def _welcome(subscriber):
    course = subscriber.course
    found = find_matches(course)
    lines = [f"You're in. We'll email you when {course} MSc calls in Italy open or change.", ""]
    if not found.exact:
        lines += [f"We don't have an MSc in {course} on our list yet.", ""]
    lines += _course_lines(f"{course} courses:", found.exact)
    lines += _course_lines("Related courses you may like:", found.related)
    lines.append("Always confirm dates on the official page before you apply.")
    return f"You're signed up for {course} calls", lines


def forget_unconfirmed(session):
    """Delete addresses whose owner never confirmed them."""
    session.execute(
        delete(Subscriber).where(
            Subscriber.confirmed_at.is_(None), Subscriber.mailed_at < now() - FORGET_AFTER
        )
    )
    session.commit()


def send_alerts(session, compose):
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
            subject, body = compose(wanted)
            try:
                _send(rows[0], subject, [body])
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
