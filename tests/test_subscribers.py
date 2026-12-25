import json
import re
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from japply import mailer, subscribers
from japply.config import settings
from japply.courses import call_status
from japply.db import Change, Page, Session, Subscriber, now
from japply.emails import page_changes
from japply.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def lists(tmp_path, monkeypatch):
    def course(school, subject, windows=(), other=None, name=None):
        return {
            "school": school,
            "name": name or subject,
            "original_name": None,
            "other_subject": other,
            "language": "en",
            "subject": subject,
            "url": "https://example.edu/course",
            "url_kind": "course",
            "windows": list(windows),
        }

    related = {
        "Physics": ["Astrophysics"],
        "Astrophysics": ["Physics"],
        "Optics": ["Physics"],
        "Cosmology": ["Physics"],
        "Law": [],
    }
    subjects = [{"name": name, "related": names} for name, names in related.items()]
    yesterday, tomorrow = (str(date.today() + timedelta(days=d)) for d in (-2, 2))
    is_open = {"label": "Call", "opens": yesterday, "closes": tomorrow}
    courses = [
        course("A University", "Physics"),
        course("B University", "Physics", [is_open]),
        course("C University", "Astrophysics"),
        course("D University", "Law", other="Optics", name="Patents and Light"),
    ]
    page = {
        "covers": ["Physics"],
        "url": "https://example.edu/call",
        "intake_shown": "",
        "documents": [],
    }
    for name, content in (
        ("school_list", {"schools": [{"name": "A University", "pages": [page]}]}),
        ("subject_list", {"subjects": subjects}),
        ("course_list", {"courses": courses}),
    ):
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(content))
        monkeypatch.setattr(settings, name, path)


def sign_up(email="ada@example.com", course="Physics", accept=True):
    form = {"email": email, "course": course, "accept_terms": accept}
    return client.post("/api/subscriptions", json=form).status_code


def token(text):
    return re.search(r"token=([\w-]+)", text).group(1)


def confirm(email_text):
    return client.post("/api/subscriptions/confirm", json={"token": token(email_text)})


@pytest.fixture
def subscribed(emails):
    def run(email="ada@example.com", course="Physics"):
        assert sign_up(email, course) == 202
        assert confirm(emails()[-1]).json() == {"course": course}

    return run


def alerts(emails, address="ada@example.com"):
    return [e for e in emails() if f"To: {address}\nSubject: Admission page changed" in e]


def test_matches_put_open_calls_first_and_keep_related_apart():
    found = client.get("/api/matches", params={"course": "Physics"}).json()
    assert [m["school"] for m in found["exact"]] == ["B University", "A University"]
    assert [m["status"] for m in found["exact"]] == ["open", "unknown"]
    assert [m["school"] for m in found["related"]] == ["C University"]
    assert [m["watched"] for m in found["exact"]] == [False, True]


def test_second_subject_counts_as_a_match():
    found = client.get("/api/matches", params={"course": "Optics"}).json()
    assert [m["course"] for m in found["exact"]] == ["Patents and Light"]
    assert len(found["related"]) == 2


def test_course_nobody_offers_still_gets_related_ones():
    found = client.get("/api/matches", params={"course": "Cosmology"}).json()
    assert found["exact"] == []
    assert len(found["related"]) == 2


def test_searching_a_course_name_suggests_its_subject():
    def search(text):
        return client.get("/api/suggestions", params={"search": text}).json()

    assert search("patents") == [{"subject": "Law", "example": "Patents and Light"}]
    assert search("patents mechanics") == search("patents")
    assert search("zzz") == search("p") == []


@pytest.mark.parametrize(
    "windows, status",
    [
        ([], "unknown"),
        ([("2027-01-01", "2027-02-01")], "open"),
        ([("2027-01-01", None)], "open"),
        ([("2026-10-01", "2026-11-01"), ("2027-03-01", "2027-04-01")], "upcoming"),
        ([("2026-10-01", "2026-11-01")], "closed"),
        ([(None, "2027-04-01")], "unknown"),
    ],
)
def test_call_status(windows, status):
    windows = [{"opens": opens, "closes": closes} for opens, closes in windows]
    assert call_status(windows, date(2027, 1, 15))[0] == status


def test_sign_up_needs_terms_a_real_address_and_a_known_course(emails):
    assert sign_up(accept=False) == 422
    assert sign_up(email="ada@") == 422
    assert sign_up(course="Wizardry") == 422
    assert emails() == []


def test_nobody_gets_alerts_before_confirming(check, emails):
    sign_up()
    check("Closed")
    check("Open")
    assert alerts(emails) == []


def test_confirming_twice_sends_one_welcome_with_the_courses(emails):
    sign_up()
    [confirmation] = emails()
    assert confirm(confirmation).status_code == confirm(confirmation).status_code == 200
    [_, welcome] = emails()
    assert "B University" in welcome and "Related courses" in welcome
    assert client.post("/api/subscriptions/confirm", json={"token": "nope"}).status_code == 404


def test_change_reaches_exact_and_related_courses_only_once(check, emails, subscribed):
    check("Closed")
    subscribed("ada@example.com", "Physics")
    subscribed("bola@example.com", "Astrophysics")
    subscribed("chi@example.com", "Law")
    assert check("Open")["subscribers_emailed"] == 2
    assert check("Open")["subscribers_emailed"] == 0
    [email] = alerts(emails)
    assert "https://example.edu/call" in email and "/unsubscribe?token=" in email
    assert len(alerts(emails, "bola@example.com")) == 1
    assert alerts(emails, "chi@example.com") == []


def test_new_subscriber_does_not_get_old_changes(check, emails, subscribed):
    check("Closed")
    check("Open")
    subscribed()
    assert check("Open")["subscribers_emailed"] == 0


def test_two_courses_share_one_email_per_change(check, emails, subscribed):
    check("Closed")
    subscribed(course="Physics")
    subscribed(course="Astrophysics")
    assert check("Open")["subscribers_emailed"] == 1


def test_failed_alert_is_retried(check, emails, subscribed, monkeypatch):
    check("Closed")
    subscribed()
    with monkeypatch.context() as patch:

        def refuse(*args, **kwargs):
            raise OSError("mail server down")

        patch.setattr(mailer, "send", refuse)
        assert check("Open")["subscribers_emailed"] == 0
    assert check("Open")["subscribers_emailed"] == 1


def test_failed_confirmation_can_be_tried_again(monkeypatch):
    with monkeypatch.context() as patch:

        def refuse(*args, **kwargs):
            raise OSError("mail server down")

        patch.setattr(mailer, "send", refuse)
        assert sign_up() == 502
    assert sign_up() == 202


def test_unsubscribe_deletes_every_course_for_the_address(emails, subscribed):
    subscribed(course="Physics")
    subscribed(course="Law")
    subscribed("bola@example.com")
    link = {"token": token(emails()[0])}
    for _ in range(2):
        assert client.post("/api/subscriptions/unsubscribe", json=link).status_code == 204
    with Session() as session:
        assert [row.email for row in session.query(Subscriber)] == ["bola@example.com"]


def test_repeat_sign_ups_do_not_flood_an_inbox(emails):
    for _ in range(3):
        assert sign_up() == sign_up(email="ADA@example.com") == 202
    assert len(emails()) == 1


def test_unconfirmed_addresses_are_forgotten_after_a_week(check, emails):
    sign_up()
    with Session() as session:
        session.query(Subscriber).one().mailed_at = now() - subscribers.FORGET_AFTER * 2
        session.commit()
    check("Closed")
    with Session() as session:
        assert session.query(Subscriber).count() == 0


def test_sent_email_has_both_versions_and_its_picture(monkeypatch):
    sent = []

    class Server:
        def __init__(self, *args, **kwargs): ...
        def __enter__(self):
            return self

        def __exit__(self, *args): ...
        def starttls(self): ...
        def login(self, *args): ...
        def send_message(self, message):
            sent.append(message)

    monkeypatch.setattr(mailer.smtplib, "SMTP", Server)
    monkeypatch.setattr(settings, "smtp_user", "sender@example.com")
    monkeypatch.setattr(settings, "smtp_password", "secret")
    assert sign_up() == 202
    [message] = sent
    assert message["From"] == "Japply <sender@example.com>"
    html = message.get_body(("html",)).get_content()
    assert token(html) == token(message.get_body(("plain",)).get_content())
    [picture] = [part for part in message.walk() if part.get_content_type() == "image/png"]
    assert picture["Content-ID"] == "<picture>" and "cid:picture" in html

    monkeypatch.setattr(settings, "mail_from", "alerts@example.com")
    monkeypatch.setattr(settings, "reply_to", "help@example.com")
    assert sign_up("b@example.com") == 202
    assert sent[1]["From"] == "Japply <alerts@example.com>"
    assert sent[1]["Reply-To"] == "help@example.com"


def test_page_text_cannot_add_markup_to_an_alert():
    page = Page(school="<b>A</b>", url='https://example.edu/?a=1&b="', covers=["Physics"])
    change = Change(page=page, added=["<script>x</script>"], removed=[])
    html = page_changes({change: page.covers}).as_html()
    assert "<script" not in html and "<b>" not in html and '&b="' not in html


def test_one_visitor_cannot_sign_up_without_end(emails, monkeypatch):
    monkeypatch.setattr(subscribers.by_visitor, "most", 2)
    assert [sign_up(f"{n}@example.com") for n in range(3)] == [202, 202, 429]
    assert len(emails()) == 2


def test_all_sign_ups_together_are_limited(emails, monkeypatch):
    monkeypatch.setattr(subscribers.by_everyone, "most", 2)
    assert [sign_up(f"{n}@example.com") for n in range(3)] == [202, 202, 429]
    assert len(emails()) == 2


def test_bot_that_fills_the_hidden_field_gets_no_email(emails):
    form = {"email": "a@example.com", "course": "Physics", "accept_terms": True, "nickname": "x"}
    assert client.post("/api/subscriptions", json=form).status_code == 202
    assert emails() == []
