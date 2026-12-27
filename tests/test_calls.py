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


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Call Two: 1 December 2026 – 1 March 2027", "is open, closes 1 March 2027"),
        ("Registering\nThe first call for admission is open from 15 January to 15 March 2027.", "opens 15 January 2027, closes 15 March 2027"),
        ("Enrolment\nVisa applicants must apply by 31 March 2027", "closes 31 March 2027"),
        ("2027/28 APPLICATIONS NOW OPEN!\n21 Oct 2026", "is open"),  # the day it was posted
        ("Application open Master's degree PHYSICS(WPH-LM) 2026-11-09 00:00 2027-02-01 23:59 2027-08-31 23:59", "is open"),
        ("Status Course Call opening date(1) Deadline Non-EU students(1) Deadline EU students(1) Link\nNote\nApplication open Master's degree PHYSICS(WPH-LM) 2026-11-09 00:00 2027-02-01 23:59 2027-08-31 23:59 https://a.it/uploads/2026/11/call.pdf", "is open, closes 1 February 2027 for non-EU students"),
        ("Course Opening date Deadline for A Deadline for B\nApplication open Physics 2026-11-09 2027-02-01 2027-08-31", "is open"),
        ("Procedure for admission\nFollow the online pre-evaluation procedure, available from 01/12/2026 to 06/05/2027;\nOffice closed on 24/12/2026", "is open, closes 6 May 2027"),
        ("Closing date for applications (Section 0)\nAt 1 PM on the 1st March 2027", "closes 1 March 2027"),
        ("Applications for applicants holding a non-Italian Bachelor’s degree will be accepted from 9 November 2026 to 30 April 2027", "is open, closes 30 April 2027"),
        ("• The 2027-2028 deadline for visa seeking candidates applying to\none or more programmes on the MoveIN pre -selection platform is\nApril 30, 2027.", "closes 30 April 2027"),
        ("Bachelor's\nThe first call for admission to Master’s Degree programmes is open from 15 January to 15 March 2027.", "opens 15 January 2027, closes 15 March 2027"),
        ("Winter Intake\nSummer Intake\nUntil May 5, 2027", None),
        ("The call center is open", None),
        ("Application calls\nuntil 15/06/2027", None),
        ("Applications to the a.y. 2024/2025 are now open!\n1 Oct 2023", None),
        ("The second call for the Academic Year 2026/2027 is now open.", None),
        ("2027/28 Applications opening soon!\n21 Dec 2026", None),
        ("Applications for 2027/2028 are open exclusively to candidates with a diploma.", None),
        ("Admission\nRegistrations open until 26th January 2027, 1 pm", None),
        ("Admission\nBy June 15th, 2027: pre-accepted students will have to register", None),
        ("A partire dal 10 febbraio 2025 i bandi sono pubblicati alla pagina", None),
    ],
)  # fmt: skip
def test_wording_from_real_pages(text, expected):
    day = date(2026, 12, 25)
    calls = [call for call in read_calls(text, NAMES).calls if not call.is_past(day)]
    assert [call.summary(day) for call in calls] == ([expected] if expected else [])


def test_calls_for_some_applicants_are_marked():
    email = alert("Call Three: 1 April 2027 – 1 June 2027 (only for EU students)")
    assert "Only some applicants can use this one" in email.as_text()
    assert "2027" not in email.subject


def test_two_ranges_under_one_title_are_both_read():
    text = "APPLICATION\nSUBMISSION DEADLINES\n01/12/2026 - 15/01/2027 16/01/2027 – 06/05/2027"
    assert windows(text) == [("2026-12-01", "2027-01-15"), ("2027-01-16", "2027-05-06")]


@pytest.mark.parametrize(
    "text, limited",
    [
        ("All other candidates (EU or equivalent): application deadline set on July 30, 2027.", True),
        ("Call for EU and non-EU students closes July 30, 2027", False),
        ("Call for non-EU citizens closes July 30, 2027", False),
        ("Call closes July 30, 2027", False),
    ],
)
def test_deadlines_for_eu_students_are_marked(text, limited):
    assert read_calls(text).calls[0].limited is limited


def test_open_call_without_a_year_says_so():
    email = alert("The Call for Applications is now open.")
    assert "check that this is the call for your year" in email.as_text()
    assert email.title == "A changed its admission page"


def test_date_that_does_not_say_what_it_is_for_comes_with_its_heading():
    email = alert("Master in Law, first call\nDeadline Thu 04 Mar 2027 12:00")
    assert "Master in Law, first call / Deadline Thu 04 Mar 2027" in email.as_text()
    assert "Campus A / Application period" in alert("Campus A\nApplication period 1st March - 18th March 2027").as_text()
    text = "Welcome\nThe first call for admission to our programmes is open until 4 March 2027"
    assert "Welcome /" not in alert(text).as_text()


def test_heading_for_eu_students_covers_the_dates_under_it():
    text = "Call One for EU citizens:\nEnglish-taught programmes: 15 March 2027 - 7 April 2027"
    [call] = read_calls(text).calls
    assert call.limited
    [call] = read_calls("EU citizens:\nCall for non-EU citizens: 15 March 2027 - 7 April 2027").calls
    assert not call.limited


def test_rounds_after_the_last_one_for_visas_are_marked():
    text = (
        "Candidature\nRound Apertura Chiusura Esito candidatura\n1° 17 febbraio 2027 5 maggio 2027\n"
        "(ultima sessione per non-EU richiedenti visto) Disponibile entro 6 settimane\n"
        "2° 6 maggio 2027 23 giugno 2027\n"
        "Round Apertura Chiusura Esito candidatura\n1° 16 dicembre 2026 17 febbraio 2027"
    )
    calls = read_calls(text).calls
    assert [call.limited for call in calls] == [False, True, False]
    assert "ultima sessione" in calls[0].quote
    assert calls[1].heading.startswith("Round Apertura")


def test_page_code_is_not_a_heading():
    assert read_calls("Admission\n.entry-header\nDeadline: 4 March 2027").calls[0].heading == "Admission"


@pytest.mark.parametrize(
    "text, limited",
    [
        # The call is for non-EU students, and a note for the others comes before its deadline.
        ("The Call for Pre-Admission is now open for Non-EU students only.\n"
         "EU and EU-equivalent students should contact the office.\n"
         "Pre-admission application (deadline 31 March 2027)", False),
        ("EU students should contact the office.\nApplication deadline 31 March 2027", False),
        ("Applications for the European Institutions degree can be submitted from 16 January 2027", False),
        ("Admission\nDeadlines - Intake 3 Open to EU and EU equivalent\nOpening of applications: 11th May 2027", True),
        ("Non-EU students\nDeadline 1 March 2027\nMaster in Data Science for Europeans\nDeadline 4 March 2027 for applications", True),
        ("Additional call only for EEA students and non-EEA resident in Italy\nApplication period 1st March - 18th March 2027", True),
    ],
)  # fmt: skip
def test_only_a_heading_for_eu_students_limits_a_call(text, limited):
    assert read_calls(text).calls[-1].limited is limited
