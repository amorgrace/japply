"""Which master's courses match what a subscriber wants to study."""

import json
from collections import Counter
from datetime import date, datetime
from functools import lru_cache
from typing import List, Optional
from zoneinfo import ZoneInfo

from pydantic import BaseModel

from japply.config import settings

ORDER = ("open", "upcoming", "unknown", "closed")
LANGUAGES = ("en", "mixed", None, "it")  # most readers apply from abroad, so English first


# Too common in course names to say anything about the subject.
COMMON_WORDS = {"advanced", "applied", "engineering", "science", "sciences", "studies", "with"}


class Match(BaseModel):
    school: str
    course: str
    language: Optional[str] = None  # one of LANGUAGES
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


class Suggestion(BaseModel):
    subject: str
    example: str


def _read(path):
    return _parse(path, path.stat().st_mtime_ns)


@lru_cache(maxsize=8)
def _parse(path, modified):  # `modified` makes an edited file load again
    return json.loads(path.read_text(encoding="utf-8"))


def _subjects(item):
    """A course can belong to two subjects."""
    return [name for name in (item["subject"], item.get("other_subject")) if name]


def suggest_subjects(search, limit=5):
    """Subjects with a course whose name contains the search, each with one such course.

    If no course has the whole search in its name, its words are tried one by one.
    """
    search = search.lower()
    words = [word for word in search.split() if len(word) > 3 and word not in COMMON_WORDS]
    found = _subjects_naming(search, limit)
    for word in words if not found else []:
        known = {suggestion.subject for suggestion in found}
        found += [s for s in _subjects_naming(word, limit) if s.subject not in known]
    return found[:limit]


def _subjects_naming(text, limit):
    counts, examples = Counter(), {}
    for item in _read(settings.course_list)["courses"]:
        names = [item["name"], item.get("original_name") or ""]
        if any(text in name.lower() for name in names):
            counts[item["subject"]] += 1
            examples.setdefault(item["subject"], item["name"])
    return [
        Suggestion(subject=name, example=examples[name]) for name, _ in counts.most_common(limit)
    ]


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


def courses_at(school):
    """Map the names of a school's courses, in English and Italian, to (course, subjects)."""
    named = {}
    for item in _read(settings.course_list)["courses"]:
        if item["school"] == school:
            for name in filter(None, (item["name"], item.get("original_name"))):
                known = named.setdefault(name, (item["name"], set()))
                known[1].update(_subjects(item))
    return named


def today_in_italy():
    return datetime.now(ZoneInfo("Europe/Rome")).date()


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
    # We have no dates, or only a closing date, which doesn't say if the call is open yet.
    return ("unknown", None, next((w[1] for w in windows if w[1] and w[1] >= today), None))


def find_matches(course):
    nearest = [course, *related_subjects()[course]]
    today = today_in_italy()
    watched = watched_subjects()
    exact, close = [], []
    for item in _read(settings.course_list)["courses"]:
        subjects = _subjects(item)
        nearness = [nearest.index(name) for name in subjects if name in nearest]
        if not nearness:
            continue
        status, opens, closes = call_status(item["windows"], today)
        match = Match(
            school=item["school"],
            course=item["name"],
            language=item.get("language"),
            url=item["url"],
            is_course_page=item.get("url_kind") == "course",
            watched=any((item["school"], name) in watched for name in subjects),
            status=status,
            opens=opens,
            closes=closes,
        )
        deadline = opens if status == "upcoming" else closes
        rank = (
            ORDER.index(status),
            min(nearness),
            LANGUAGES.index(match.language),
            deadline or date.max,
            match.school,
            match.course,
        )
        (close if min(nearness) else exact).append((rank, match))

    exact, close = (
        [match for _, match in sorted(found, key=lambda pair: pair[0])] for found in (exact, close)
    )
    return Matches(course=course, exact=exact, related=close)
