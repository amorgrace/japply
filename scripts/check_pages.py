"""Fetch every page in the school list and report which ones can be read."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LIST = ROOT / "data" / "italy_call_pages.json"
OUTPUT_DIR = ROOT / "output"

TIMEOUT = (10, 30)  # seconds to connect, seconds to wait for data
MIN_TEXT = 500  # a real admission page has far more visible text than this
BLOCK_STATUSES = {401, 403, 429}
BLOCK_PHRASES = (
    "access denied",
    "are you a robot",
    "attention required",
    "captcha",
    "checking your browser",
    "just a moment",
    "request unsuccessful",
    "verify you are human",
)
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/pdf;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-GB,en;q=0.9,it;q=0.6",
}


def load_targets(path):
    """Return one entry per page, plus one per PDF linked from a page."""
    targets = []
    for school in json.loads(path.read_text(encoding="utf-8"))["schools"]:
        for page in school["pages"]:
            base = {"school": school["name"], "covers": page["covers"]}
            targets.append(
                {**base, "kind": "page", "url": page["url"], "intake": page["intake_shown"]}
            )
            for url in page["documents"]:
                targets.append({**base, "kind": "pdf", "url": url, "intake": None})
    return targets


def visible_text(content):
    soup = BeautifulSoup(content, "html.parser")
    for tag in soup(["script", "style", "noscript", "template"]):
        tag.decompose()
    return " ".join(soup.get_text(" ").split())


def judge_page(status, text, intake):
    """Return (result, detail) for an HTML page."""
    lowered = text.lower()
    phrase = next((p for p in BLOCK_PHRASES if p in lowered), None)
    # Bot checks are short pages. A long page may mention a captcha innocently.
    if status in BLOCK_STATUSES or (phrase and len(text) < 2000):
        return "BLOCKED", phrase or f"HTTP {status}"
    if status != 200:
        return "ERROR", f"HTTP {status}"
    if len(text) < MIN_TEXT:
        return "EMPTY", "almost no text"
    year = re.match(r"\d{4}", intake or "")
    if year and year.group() not in text:
        return "NO DATES", f"{year.group()} not in text"
    return "OK", ""


def judge_pdf(status, content):
    if status in BLOCK_STATUSES:
        return "BLOCKED", f"HTTP {status}"
    if status != 200:
        return "ERROR", f"HTTP {status}"
    if b"%PDF-" not in content[:1024]:
        return "ERROR", "not a PDF"
    return "OK", ""


def check(target):
    row = {**target, "status": None, "size": 0, "final_url": None, "text": ""}
    try:
        response = requests.get(target["url"], headers=HEADERS, timeout=TIMEOUT)
    except requests.exceptions.SSLError as error:
        return {**row, "result": "ERROR", "detail": "certificate problem", "error": str(error)}
    except requests.exceptions.Timeout as error:
        return {**row, "result": "ERROR", "detail": "timeout", "error": str(error)}
    except requests.exceptions.RequestException as error:
        return {**row, "result": "ERROR", "detail": type(error).__name__, "error": str(error)}

    row.update(status=response.status_code, final_url=response.url)
    if target["kind"] == "pdf":
        row["size"] = len(response.content)
        row["result"], row["detail"] = judge_pdf(response.status_code, response.content)
    else:
        row["text"] = visible_text(response.content)
        row["size"] = len(row["text"])
        row["result"], row["detail"] = judge_page(
            response.status_code, row["text"], target["intake"]
        )
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", type=Path, default=DEFAULT_LIST, help="school list to check")
    args = parser.parse_args()

    targets = load_targets(args.list)
    print(f"Checking {len(targets)} links, please wait...\n")
    with ThreadPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(check, targets))

    print(f"{'RESULT':<9} {'HTTP':<5} {'SIZE':>8}  {'TYPE':<5} SCHOOL")
    for row in rows:
        detail = f"  [{row['detail']}]" if row["detail"] else ""
        print(
            f"{row['result']:<9} {row['status'] or '-':<5} {row['size']:>8}  "
            f"{row['kind']:<5} {row['school']} ({', '.join(row['covers'])}){detail}"
        )

    failed = [row for row in rows if row["result"] != "OK"]
    if failed:
        print("\nLinks to look at:")
        for row in failed:
            print(f"- {row['result']}: {row['url']}")

    counts = Counter(row["result"] for row in rows)
    print("\n" + ", ".join(f"{name}: {count}" for name, count in counts.most_common()))

    OUTPUT_DIR.mkdir(exist_ok=True)
    report = OUTPUT_DIR / "check_pages.json"
    report.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Full results: {report}")


if __name__ == "__main__":
    sys.exit(main())
