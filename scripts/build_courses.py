"""Download every Italian master's course from Universitaly and save it for the app.

Reads   data/italy_schools.json and data/subjects.json (edited by hand)
Writes  data/italy_courses.json
Updates data/italy_call_pages.json: adds missing schools and what each general page covers
"""

import argparse
import json
import re
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

import requests

DATA = Path(__file__).resolve().parent.parent / "data"
API = "https://universitaly-backend.cineca.it/api/offerta-formativa/cerca-corsi"
MASTER = 2  # Universitaly's id for two-year master's degrees
LANGUAGES = {"IT": "it", "EN": "en", "mu": "mixed"}

# A course normally gets its subject from its degree class. These names say more than the class
# does, so they win. The first match counts. None means any class.
NAME_RULES = [
    (r"\boptometry\b", None, "Health Technical Sciences"),
    (r"\bquantum\b", None, "Quantum Science"),
    (r"^astro", {"LM-17"}, "Astrophysics and Space Science"),
    (r"^(cyber ?security|cyber risk)", None, "Cybersecurity"),
    (
        r"^(artificial intelligence|human-centered artificial)",
        {"LM-18", "LM-32", "LM-55", "LM-91", "LM-Data"},
        "Artificial Intelligence",
    ),
    (r"^data (science|analy)", None, "Data Science"),
    (
        r"nano",
        {"LM Sc. Mat.", "LM-17", "LM-22", "LM-29", "LM-53", "LM-71"},
        "Nanotechnology",
    ),
    (r"^(?!.*psycholog).*neuro(science|biolog)", {"LM-6", "LM-9", "LM-51"}, "Neuroscience"),
    (r"\bfashion\b", None, "Fashion"),
    (r"\bmarketing\b", {"LM-59", "LM-77"}, "Marketing"),
    (r"^(banking|finance|corporate finance)\b", {"LM-56", "LM-77"}, "Finance"),
]


def read(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def write(name, content):
    text = json.dumps(content, indent=2, ensure_ascii=False)
    (DATA / name).write_text(text + "\n", encoding="utf-8")


def fetch_page(session, number):
    params = {
        "searchType": "u",
        "searchText": "",
        "tipoLaurea": MASTER,
        "order": "ASC",
        "page": number,
    }
    for attempt in range(4):
        try:
            response = session.get(API, params=params, timeout=40)
            response.raise_for_status()
            time.sleep(0.3)  # be gentle with a public service
            return response.json()
        except (requests.RequestException, ValueError):
            if attempt == 3:
                raise
            time.sleep(2 * (attempt + 1))


def download():
    with requests.Session() as session:
        first = fetch_page(session, 1)
        with ThreadPoolExecutor(max_workers=3) as pool:
            rest = pool.map(lambda n: fetch_page(session, n), range(2, first["totalPages"] + 1))
            rows = {row["id"]: row for page in [first, *rest] for row in page["corsi"]}
    if len(rows) != first["totalResults"]:
        sys.exit(f"Expected {first['totalResults']} courses but got {len(rows)}. Try again.")
    return list(rows.values())


def tidy_name(text):
    """Collapse spaces, and turn names written all in capitals into normal ones."""
    text = " ".join((text or "").split())
    if not text.isupper():
        return text[:1].upper() + text[1:]
    small = {"and", "of", "for", "in", "the", "to", "e", "di", "per", "del", "della", "a", "on"}
    keep = {"AI", "ICT", "EU", "II", "III", "IT"}
    words = [
        word
        if word.strip(",.:;()&") in keep
        else word.lower()
        if word.lower() in small
        else word.capitalize()
        for word in text.split()
    ]
    return " ".join([words[0][:1].upper() + words[0][1:], *words[1:]])


def class_code(degree_class):
    code = degree_class["codice"].strip()
    return "LM-53" if code == "LM-53." else code


def subject_for(name, code, by_class):
    for pattern, codes, subject in NAME_RULES:
        if (codes is None or code in codes) and re.search(pattern, name, re.IGNORECASE):
            return subject
    return by_class.get(code)


def course_url(row, school):
    """Return (url, kind). An address with no path is a department's home page, not a course."""
    url = (row["url"] or "").strip()
    try:
        parts = urlsplit(url)
    except ValueError:
        parts = urlsplit("")
    if parts.scheme in {"http", "https"} and parts.hostname and " " not in url:
        if parts.path.strip("/") or parts.query:
            return url, "course"
        return url, "school"
    return school["admissions_page"] or f"https://{school['domain']}/", "school"


def make_courses(rows, schools, subjects, known_windows):
    by_name = {school["universitaly_name"]: school for school in schools}
    by_class = {code: subject["name"] for subject in subjects for code in subject["classes"]}
    unknown_schools = sorted({row["nomeStruttura"] for row in rows} - by_name.keys())
    if unknown_schools:
        sys.exit(f"Add these to italy_schools.json: {unknown_schools}")

    courses, unknown_classes = {}, set()
    for row in rows:
        school = by_name[row["nomeStruttura"]]
        name = tidy_name(row["nomeCorsoEn"] or row["nomeCorso"])
        code = class_code(row["classe"])
        subject = subject_for(name, code, by_class)
        if subject is None:
            unknown_classes.add(code)
            continue
        # Some courses belong to two degree classes. The second one gives a second subject.
        second = row["classeInterclasse"]
        second = by_class.get(class_code(second)) if second else None
        url, url_kind = course_url(row, school)
        original = tidy_name(row["nomeCorso"])
        course = {
            "school": school["name"],
            "city": school["city"],
            "name": name,
            "original_name": original if original.lower() != name.lower() else None,
            "subject": subject,
            "other_subject": second if second != subject else None,
            "class": code,
            "language": LANGUAGES.get(row["lingua"]),
            "url": url,
            "url_kind": url_kind,
            "source_year": row["anno"]["descrizione"],
            "windows": known_windows.get((school["name"], name.lower()), []),
        }
        # The same course taught at two campuses is one course to an applicant.
        courses.setdefault((school["name"], name.lower(), code, course["language"]), course)
    if unknown_classes:
        sys.exit(f"Add these degree classes to subjects.json: {sorted(unknown_classes)}")
    return sorted(courses.values(), key=lambda c: (c["school"], c["name"].lower(), c["class"]))


def update_call_pages(call_pages, schools, courses):
    """Give every school a general page covering all its subjects. Other pages stay as they are."""
    offered = defaultdict(set)
    for course in courses:
        offered[course["school"]].update(filter(None, [course["subject"], course["other_subject"]]))
    listed = {school["name"]: school for school in call_pages["schools"]}
    for school in schools:
        url = school["admissions_page"]
        if not url or not offered[school["name"]]:
            continue
        if school["name"] not in listed:
            listed[school["name"]] = {
                "name": school["name"],
                "country": "IT",
                "domain": school["domain"],
                "pages": [],
            }
            call_pages["schools"].append(listed[school["name"]])
        if school.get("blocked"):
            # The site refuses programs. We show its link to people but don't watch it.
            listed[school["name"]]["blocked_pages"] = [url]
        pages = listed[school["name"]]["pages"]
        # Drop the page we added earlier if the school now uses another one.
        pages[:] = [
            p
            for p in pages
            if p["page_type"] != "admissions" or (p["url"] == url and not school.get("blocked"))
        ]
        if school.get("blocked"):
            continue
        page = next((p for p in pages if p["url"] == url), None)
        if page is None:
            page = {
                "url": url,
                "page_type": "admissions",
                "covers": [],
                "language": school["page_language"],
                "intake_shown": school["intake_shown"],
                "windows_for_non_eu_abroad": [],
                "documents": [],
                "note": "Official page found by search. Its dates have not been read yet.",
            }
            pages.append(page)
        page["covers"] = sorted(offered[school["name"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--from-file", type=Path, help="use saved Universitaly rows, no download")
    args = parser.parse_args()

    if args.from_file:
        rows = json.loads(args.from_file.read_text(encoding="utf-8"))
    else:
        print("Downloading from Universitaly, about a minute...")
        rows = download()

    schools, subjects = read("italy_schools.json")["schools"], read("subjects.json")["subjects"]
    try:
        old_courses = read("italy_courses.json")["courses"]  # keeps dates added by hand
    except FileNotFoundError:
        old_courses = []
    windows = {(c["school"], c["name"].lower()): c["windows"] for c in old_courses}

    courses = make_courses(rows, schools, subjects, windows)
    write("italy_courses.json", {"checked_on": date.today().isoformat(), "courses": courses})
    call_pages = read("italy_call_pages.json")
    update_call_pages(call_pages, schools, courses)
    write("italy_call_pages.json", call_pages)

    print(f"{len(courses)} courses at {len({c['school'] for c in courses})} universities")
    for subject, count in Counter(c["subject"] for c in courses).most_common():
        print(f"{count:>5}  {subject}")


if __name__ == "__main__":
    main()
