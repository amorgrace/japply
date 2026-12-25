"""Download admission pages and PDFs and turn them into comparable text."""

from __future__ import annotations

import io
import json
import re
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader

TIMEOUT = (10, 30)  # seconds to connect, seconds to wait for data
MIN_TEXT = 500  # a real admission page has far more visible text than this
BLOCK_STATUSES = {401, 403, 405, 429}  # Amazon's bot check answers with 405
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
BLOCK_TAGS = [
    "address", "article", "aside", "br", "dd", "div", "dl", "dt", "fieldset", "footer",
    "form", "h1", "h2", "h3", "h4", "h5", "h6", "header", "hr", "li", "main", "nav", "ol",
    "option", "p", "section", "table", "title", "tr", "ul",
]  # fmt: skip

# "NO DATES" pages are still readable. The year moves on when a new intake is announced.
READABLE = {"OK", "NO DATES"}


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


def clean_lines(text):
    lines = (" ".join(line.split()) for line in text.splitlines())
    return "\n".join(line for line in lines if line)


def page_text(content, url):
    """Visible text, one line per block, followed by the PDFs the page links to."""
    soup = BeautifulSoup(content, "html.parser")
    for tag in soup(["script", "style", "noscript", "template"]):
        tag.decompose()

    pdfs = []
    for link in soup.find_all("a", href=True):
        try:
            address = urljoin(url, link["href"])
            is_pdf = ".pdf" in urlsplit(address).path.lower()
        except ValueError:  # malformed address on the page
            continue
        if is_pdf:
            # Query strings often carry a token that changes on every visit.
            address = address.split("?")[0].split("#")[0]
            pdfs.append(f"PDF: {link.get_text(' ', strip=True)} {address}")

    # Spaces inside a source line are layout only, so flatten them before adding real breaks.
    for node in soup.find_all(string=True):
        node.replace_with(re.sub(r"\s+", " ", node))
    for tag in soup.find_all(BLOCK_TAGS):
        tag.insert_before("\n")
        tag.insert_after("\n")
    for cell in soup.find_all(["td", "th"]):
        cell.append(" ")
    return clean_lines("\n".join([soup.get_text(), *dict.fromkeys(pdfs)]))


def pdf_text(content):
    reader = PdfReader(io.BytesIO(content))
    return clean_lines("\n".join(page.extract_text() or "" for page in reader.pages))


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


def read_pdf(status, content):
    """Return (result, detail, text) for a PDF."""
    if status in BLOCK_STATUSES:
        return "BLOCKED", f"HTTP {status}", ""
    if status != 200:
        return "ERROR", f"HTTP {status}", ""
    if b"%PDF-" not in content[:1024]:
        return "ERROR", "not a PDF", ""
    try:
        text = pdf_text(content)
    except Exception as error:  # pypdf raises many types on damaged files
        return "ERROR", f"unreadable PDF: {type(error).__name__}", ""
    if not text:
        return "EMPTY", "PDF has no text, probably a scan", ""
    return "OK", "", text


def fetch(target):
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
    if "x-amzn-waf-action" in response.headers:
        return {**row, "result": "BLOCKED", "detail": "bot check"}
    if target["kind"] == "pdf":
        row["result"], row["detail"], row["text"] = read_pdf(
            response.status_code, response.content
        )
    else:
        row["text"] = page_text(response.content, response.url)
        row["result"], row["detail"] = judge_page(
            response.status_code, row["text"], target["intake"]
        )
    row["size"] = len(row["text"])
    return row


def fetch_all(targets):
    with ThreadPoolExecutor(max_workers=6) as pool:
        return list(pool.map(fetch, targets))
