"""Show the opening dates and deadlines Japply can read on every page right now.

Pages whose dates were read by a person are compared with what that person found.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from japply.calls import read_calls  # noqa: E402
from japply.config import settings  # noqa: E402
from japply.courses import courses_at, today_in_italy  # noqa: E402
from japply.fetcher import READABLE, fetch_all, load_targets  # noqa: E402

MAX_CALLS = 3  # per page on the screen; the file has them all


def known_deadlines():
    """Map each page to the deadlines a person read on it or on its PDFs."""
    known = {}
    for school in json.loads(settings.school_list.read_text(encoding="utf-8"))["schools"]:
        for page in school["pages"]:
            dates = {w["closes"] for w in page["windows_for_non_eu_abroad"] if w["closes"]}
            for url in [page["url"], *page["documents"]]:
                known[url] = dates
    return known


def main():
    today, known = today_in_italy(), known_deadlines()
    targets = load_targets(settings.school_list)
    print(f"Reading {len(targets)} pages, please wait...\n")
    report, dated = [], 0
    readable = [row for row in fetch_all(targets) if row["result"] in READABLE]
    for row in readable:
        reading = read_calls(row["text"], tuple(courses_at(row["school"])))
        calls = [call for call in reading.calls if not call.is_past(today)]
        dated += bool(calls)
        expected = {day for day in known[row["url"]] if day >= str(today)}
        found = {str(call.closes) for call in calls if call.closes}
        report.append(f"{row['school']}: {row['url']}")
        for call in calls:
            name = f"{call.course}: " if call.course else ""
            report.append(f"  {name}{call.summary(today)}\n    {call.quote}")
        if calls or expected:
            print(row["school"][:45])
            for call in calls[:MAX_CALLS]:
                print(f"  {(call.course or '-')[:30]}: {call.summary(today)}")
            if len(calls) > MAX_CALLS:
                print(f"  ...and {len(calls) - MAX_CALLS} more")
        if expected - found:
            line = f"  NOT READ: deadline {', '.join(sorted(expected - found))}"
            report.append(line)
            print(line)

    path = settings.output_dir / "dates.txt"
    path.parent.mkdir(exist_ok=True)
    path.write_text("\n".join(report), encoding="utf-8")
    print(f"\n{dated} of {len(readable)} readable pages state a date or an open call.")
    print(f"With the wording from each page: {path}")


if __name__ == "__main__":
    main()
