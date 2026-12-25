"""Which master's courses match what a subscriber wants to study."""

import json
from datetime import date, datetime
from typing import List, Optional
from zoneinfo import ZoneInfo

from pydantic import BaseModel

from japply.config import settings

ORDER = ("open", "upcoming", "unknown", "closed")


class Match(BaseModel):
    school: str
    course: str
    subject: str
    url: str
    is_course_page: bool
    watched: bool  # False when no page we check covers it, so no alerts will come
    status: str  # one of ORDER
    opens: Optional[date] = None
    closes: Optional[date] = None


class Matches(BaseModel):
    course: str
    exact: List[Match]
    related: List[Match]


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def related_subjects():
    """Map every subject to the ones closest to it, best match first."""
    return {item["name"]: item["related"] for item in _read(settings.subject_list)["subjects"]}


def wanted_subjects(course):
    return {course, *related_subjects().get(course, [])}


def watched_subjects():
    """Every (school, subject) that a watched page covers."""
    return {
        (school["name"], subject)
        for school in _read(settings.school_list)["schools"]
        for page in school["pages"]
        for subject in page["covers"]
    }


def call_status(windows, today):
    """Return (status, opens, closes) for the window that matters most today."""
    windows = [
        tuple(w[key] and date.fromisoformat(w[key]) for key in ("opens", "closes"))
        for w in windows
    ]
    is_open = [w for w in windows if w[0] and w[0] <= today and (not w[1] or w[1] >= today)]
    if is_open:
        return ("open", *min(is_open, key=lambda w: w[1] or date.max))
    upcoming = [w for w in windows if w[0] and w[0] > today]
    if upcoming:
        return ("upcoming", *min(upcoming))
    closed = [w for w in windows if w[1] and w[1] < today]
    if closed and len(closed) == len(windows):
        return ("closed", *max(closed, key=lambda w: w[1]))
    # No dates, or only a closing date, which doesn't say whether the call is open yet.
    return ("unknown", None, next((w[1] for w in windows if w[1] and w[1] >= today), None))


def find_matches(course):
    related = related_subjects()[course]
    today = datetime.now(ZoneInfo("Europe/Rome")).date()
    watched = watched_subjects()
    exact, close = [], []
    for item in _read(settings.course_list)["courses"]:
        if item["subject"] != course and item["subject"] not in related:
            continue
        status, opens, closes = call_status(item["windows"], today)
        match = Match(
            school=item["school"],
            course=item["name"],
            subject=item["subject"],
            url=item["url"],
            is_course_page=item.get("url_kind") == "course",
            watched=(item["school"], item["subject"]) in watched,
            status=status,
            opens=opens,
            closes=closes,
        )
        (exact if item["subject"] == course else close).append(match)

    def rank(match):
        nearness = related.index(match.subject) if match.subject in related else 0
        deadline = match.opens if match.status == "upcoming" else match.closes
        return ORDER.index(match.status), nearness, deadline or date.max, match.school

    return Matches(course=course, exact=sorted(exact, key=rank), related=sorted(close, key=rank))
