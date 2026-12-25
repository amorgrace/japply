from conftest import URL
from fastapi.testclient import TestClient

from japply import mailer, main
from japply.main import app

client = TestClient(app)


def test_first_check_only_saves_the_page(check, emails):
    assert check("Call closes 1 March")["changed"] == 0
    assert emails() == []


def test_change_is_emailed_once_with_the_official_link(check, emails):
    check("Physics\nCall closes 1 March")
    assert check("Physics\nCall closes 30 April")["changed"] == 1
    check("Physics\nCall closes 30 April")

    [email] = emails()
    assert URL in email
    assert "Call closes 30 April" in email
    assert "Call closes 1 March" in email
    [change] = client.get("/changes").json()
    assert change["added"] == ["Call closes 30 April"]
    assert change["emailed_at"]


def test_moved_lines_are_not_a_change(check):
    check("A\nB")
    assert check("B\nA")["changed"] == 0


def test_change_during_an_outage_is_still_caught(check, emails):
    check("Closed")
    check(None)
    assert emails() == []
    assert check("Open")["changed"] == 1
    assert check("Open")["changed"] == 0


def test_page_that_keeps_failing_is_reported_once(check, emails):
    check("Closed")
    for _ in range(5):
        check(None)
    [email] = emails()
    assert "can't read" in email and URL in email


def test_failed_email_is_retried(check, emails, monkeypatch):
    check("Closed")
    with monkeypatch.context() as patch:

        def refuse(subject, body):
            raise OSError("mail server down")

        patch.setattr(mailer, "send", refuse)
        assert "will retry" in check("Open")["email"]
    check("Open")
    assert len(emails()) == 1


def test_endpoints(check):
    check("Closed")
    [page] = client.get("/pages").json()
    assert page["school"] == "Test University"
    assert client.post("/check").json()["checked"] == 1
    assert client.post("/test-email").status_code == 200


def test_page_taken_off_the_list_is_hidden(check, monkeypatch):
    check("Closed")
    monkeypatch.setattr(main, "load_targets", lambda path: [])
    assert client.get("/pages").json() == []
