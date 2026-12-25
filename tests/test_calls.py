from datetime import date

import pytest

from japply.calls import new_calls, read_calls
from japply.db import Change, Page
from japply.emails import page_changes

TODAY = date(2027, 1, 25)
NAMES = ("Physics", "Data and Economic Decisions")


def windows(text):
    return [(str(c.opens or ""), str(c.closes or "")) for c in read_calls(text, NAMES).calls]


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Applications open 20 January 2027 and close March 31st, 2027", ("2027-01-20", "2027-03-31")),
        ("Call 2: from 12 to 20 January 2027", ("2027-01-12", "2027-01-20")),
        ("Call 1: 1 December to 1 March 2027", ("2026-12-01", "2027-03-01")),
        ("Domande di ammissione dal 1° dicembre 2026 al 1 marzo 2027", ("2026-12-01", "2027-03-01")),
        ("Scadenza del bando: 30/04/2027", ("", "2027-04-30")),
        ("Applications\nOpening date\n12 January 2027\nDeadline\n20 January 2027, 23:59", ("2027-01-12", "2027-01-20")),
        ("Call one closes 1 March 2027. Results on 1 April 2027", ("", "2027-03-01")),
    ],
)  # fmt: skip
def test_clear_dates_are_read(text, expected):
    assert windows(text) == [expected]


@pytest.mark.parametrize(
    "text",
    [
        "Applications close on 03/04/2027",  # March or April
        "Applications close on 5 March",  # no year
        "Applications close on 31 February 2027",
        "Applications: 5 March 2027",  # opens or closes?
        "Applications for the scholarship close on 5 March 2027",
        "Deadline 5 March 2027 for applications to scholarships",
        "Admission results by 5 March 2027",
        "Applications are expected to close on 5 March 2027",
        "Bachelor's programmes\nApplication deadline: 5 March 2027",
        "Call published on 5 March 2027",
        "The library closes on 5 March 2027",
        "The call is open to graduates in Physics",
        "Applications are not open yet",
        "Applications will open soon",
    ],
)
def test_anything_else_is_left_alone(text):
    assert windows(text) == []


def test_course_is_named_only_when_the_page_names_it():
    def course(text):
        return read_calls(text, NAMES).calls[0].course

    assert course("MSc in Physics: applications close 4 March 2027") == "Physics"
    assert course("Data and Economic Decisions 2027-28\nApplication deadline: 4 March 2027") == NAMES[1]
    assert course("Applications for Medical Physics close 4 March 2027") is None
    assert course("Physics\nMaster in Law: applications close 4 March 2027") is None
    assert course("Department of Physics: applications close 4 March 2027") is None


def test_extended_deadline_keeps_its_unchanged_opening_date():
    text = "Applications\nOpens\n12 January 2027\nDeadline\n30 April 2027"
    [call] = new_calls(read_calls(text), text, ["30 April 2027"])
    assert (call.opens, call.closes) == (date(2027, 1, 12), date(2027, 4, 30))
    assert new_calls(read_calls(text), text, ["Something else"]) == []


def alert(text, covers=("Physics",), subjects=None, added=None):
    page = Page(school="A", url="https://example.edu", covers=list(covers), text=text)
    change = Change(page=page, added=added or text.splitlines(), removed=[])
    return page_changes({change: subjects or covers}, today=TODAY)


def test_one_clear_call_becomes_the_headline():
    email = alert("Applications are open from 20 January to 31 March 2027")
    assert email.title == "Physics call is open, closes 31 March 2027"
    assert email.subject == "A: Physics call is open, closes 31 March 2027"
    assert "https://example.edu" in email.as_text()


@pytest.mark.parametrize(
    "text, covers",
    [
        ("EU applicants: applications close 31 March 2027", ["Physics"]),
        ("Choose your citizenship\nSee below\nMore\nMore\nApplications close 31 March 2027", ["Physics"]),
        ("Applications close 31 March 2027\nSecond call closes 5 May 2027", ["Physics"]),
        ("Applications close 31 March 2027\nLate applications close 5 May", ["Physics"]),
        ("Applications close 31 March 2027", ["Physics", "Law"]),
    ],
)
def test_headline_makes_no_claim_that_may_not_fit_everybody(text, covers):
    email = alert(text, covers)
    assert "2027" not in email.title + email.subject
    assert "closes 31 march 2027" in email.as_text().lower()


def test_dates_that_passed_or_are_unclear_are_not_announced():
    for text in (
        "Applications close 5 January 2027",
        "Applications close 5 March",
        "Applications open 10 February 2025",
    ):
        email = alert(text)
        assert email.subject == "Admission page changed at A"
        assert "couldn't read a clear opening date or deadline" in email.as_text()


def test_dates_for_other_courses_are_left_out(monkeypatch):
    known = {"Physics": ("Physics", {"Physics"}), "Law": ("Law", {"Law"})}
    monkeypatch.setattr("japply.emails.courses_at", lambda school: known)
    text = "MSc in Law: applications close 5 May 2027\nMSc in Physics: applications close 31 March 2027"
    email = alert(text, ["Physics", "Law"], {"Physics"})
    assert email.title == "Physics call closes 31 March 2027"
    assert "Law: closes" not in email.as_text()


def test_a_reader_that_crashes_does_not_stop_the_alert(monkeypatch):
    def crash(*args):
        raise RuntimeError("bug")

    monkeypatch.setattr("japply.emails.read_calls", crash)
    assert "Applications close 31 March 2027" in alert("Applications close 31 March 2027").as_text()
