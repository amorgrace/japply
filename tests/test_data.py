"""The data files are read by the website and the watcher, so they must agree with each other."""

import json

import pytest

from japply.config import ROOT
from japply.fetcher import load_targets
from scripts.build_courses import course_url, make_courses, subject_for, tidy_name, update_call_pages


def read(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))


SUBJECTS = read("subjects.json")["subjects"]
COURSES = read("italy_courses.json")["courses"]
CALL_PAGES = read("italy_call_pages.json")["schools"]
NAMES = {subject["name"] for subject in SUBJECTS}
SCHOOL = {
    "name": "Test University",
    "city": "Rome",
    "domain": "test.it",
    "universitaly_name": "Università TEST",
    "admissions_page": "https://test.it/apply",
    "page_language": "en",
    "intake_shown": "unclear",
}


def row(**changes):
    return {
        "nomeStruttura": "Università TEST",
        "nomeCorso": "FISICA",
        "nomeCorsoEn": "PHYSICS",
        "classe": {"codice": "LM-17  "},
        "classeInterclasse": None,
        "lingua": "EN",
        "url": "https://test.it/physics",
        "anno": {"descrizione": "2026/2027"},
        **changes,
    }


def test_related_subjects_exist():
    assert len(NAMES) == len(SUBJECTS)
    for subject in SUBJECTS:
        assert subject["related"], subject["name"]
        assert set(subject["related"]) <= NAMES - {subject["name"]}, subject["name"]


def test_physics_suggests_the_close_subjects():
    physics = next(s for s in SUBJECTS if s["name"] == "Physics")
    assert physics["related"][:2] == ["Astrophysics and Space Science", "Quantum Science"]


def test_every_subject_has_a_course():
    assert NAMES == {course["subject"] for course in COURSES}


def test_courses_are_complete():
    for course in COURSES:
        assert course["name"] and course["subject"] in NAMES, course
        assert course["url"].startswith(("http://", "https://")), course
        assert course["url_kind"] in {"course", "school"}, course


def test_school_names_match_and_alerts_cover_every_course():
    covers = {s["name"]: {c for p in s["pages"] for c in p["covers"]} for s in CALL_PAGES}
    assert set().union(*covers.values()) <= NAMES
    unwatched = {c["school"] for c in COURSES if c["subject"] not in covers.get(c["school"], ())}
    schools = read("italy_schools.json")["schools"]
    blocked = {school["name"] for school in schools if school.get("blocked")}
    assert unwatched == {"Neuromed Mediterranean University"} | blocked


def test_no_page_is_watched_twice():
    urls = [target["url"] for target in load_targets(ROOT / "data" / "italy_call_pages.json")]
    assert len(urls) == len(set(urls))


def test_name_rules_win_over_the_degree_class():
    by_class = {"LM-17": "Physics", "LM-44": "Mathematical Modelling"}
    assert subject_for("Physics", "LM-17", by_class) == "Physics"
    assert subject_for("Quantum Science and Engineering", "LM-44", by_class) == "Quantum Science"
    assert subject_for("Astrophysics", "LM-17", by_class) == "Astrophysics and Space Science"


def test_names_in_capitals_are_tidied():
    assert tidy_name("  ECONOMICS  AND FINANCE ") == "Economics and Finance"
    assert tidy_name("MSc in AI") == "MSc in AI"


def test_home_pages_are_not_called_course_pages():
    assert course_url(row(), SCHOOL) == ("https://test.it/physics", "course")
    assert course_url(row(url="http://www.fisica.test.it"), SCHOOL)[1] == "school"
    assert course_url(row(url=None), SCHOOL) == ("https://test.it/apply", "school")


def test_building_keeps_known_dates_and_merges_campuses():
    subjects = [{"name": "Physics", "classes": ["LM-17"]}]
    dates = [{"label": "Call", "opens": None, "closes": "2027-03-01"}]
    known = {("Test University", "physics"): dates}
    courses = make_courses([row(), row()], [SCHOOL], subjects, known)
    assert [(c["name"], c["original_name"], c["windows"]) for c in courses] == [
        ("Physics", "Fisica", dates)
    ]

    pages = {"schools": []}
    update_call_pages(pages, [SCHOOL], courses)
    update_call_pages(pages, [SCHOOL], courses)
    assert [(p["url"], p["covers"]) for p in pages["schools"][0]["pages"]] == [
        ("https://test.it/apply", ["Physics"])
    ]


def test_changing_or_blocking_a_page_drops_the_old_one():
    courses = [{"school": "Test University", "subject": "Physics", "other_subject": None}]
    pages = {"schools": []}
    update_call_pages(pages, [SCHOOL], courses)
    moved = {**SCHOOL, "admissions_page": "https://test.it/new"}
    update_call_pages(pages, [moved], courses)
    assert [p["url"] for p in pages["schools"][0]["pages"]] == ["https://test.it/new"]
    update_call_pages(pages, [{**moved, "blocked": True}], courses)
    assert pages["schools"][0]["pages"] == []
    assert pages["schools"][0]["blocked_pages"] == ["https://test.it/new"]


def test_new_degree_class_stops_the_build():
    with pytest.raises(SystemExit, match="LM-99"):
        make_courses([row(classe={"codice": "LM-99"})], [SCHOOL], [], {})
