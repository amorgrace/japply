"""What each email says and how it looks.

Every email has a plain text version and an HTML one in the website's colours. The picture is
attached to the email, so it shows without the website being reachable.
"""

import logging
from dataclasses import dataclass, field, replace
from datetime import date
from html import escape
from pathlib import Path
from textwrap import shorten
from typing import List, Optional

from japply.calls import new_calls, read_calls
from japply.config import settings
from japply.courses import courses_at, today_in_italy
from japply.db import Change, Page

log = logging.getLogger("uvicorn.error")

PICTURES = Path(__file__).resolve().parent / "pictures"
MAX_COURSES = 10  # per section in the welcome email
MAX_LINES = 40  # per page, in the plain text
MAX_LINES_SHOWN = 12  # per page, in the designed version, which links to the rest
MAX_CALLS = 8  # per page
MAX_SUBJECTS = 3  # named per page, because some pages cover every subject
CHECK_DATES = "Always confirm dates on the official page before you apply."
LIMITED = "Only some applicants can use this one, so read the page's words."
UNDATED = "It gives no date, so check that this is the call for your year."
DEPENDS = "This may depend on your citizenship or where you live."
MORE_DATES = "The page has other dates that Japply couldn't read."
WHEN = {
    "open": "open now",
    "upcoming": "not open yet",
    "unknown": "check the site for dates",
    "closed": "closed",
}
TAUGHT_IN = {"en": "in English", "it": "in Italian", "mixed": "partly in English"}

# Mail apps ignore most stylesheets, so every element carries its own style.
FONT = "font-family:'Avenir Next','Segoe UI',Helvetica,Arial,sans-serif;"
TEXT = f"margin:0 0 20px;{FONT}font-size:17px;line-height:1.5;color:#33261a;"
SMALL = f"margin:0;{FONT}font-size:14px;line-height:1.5;color:#6b563b;"
TITLE = (
    f"margin:0 0 14px;{FONT}font-size:32px;line-height:1.12;font-weight:700;"
    "letter-spacing:-0.02em;color:#33261a;"
)
SUBTITLE = f"margin:0 0 4px;{FONT}font-size:20px;line-height:1.3;font-weight:700;color:#33261a;"
# Keeps the first words of the email out of the inbox preview.
PADDING = "&#847;&zwnj;&nbsp;" * 60
LINK = "color:#8a5628;text-decoration:underline;"


@dataclass
class Email:
    subject: str
    title: str
    preview: str  # shown after the subject in an inbox
    picture: Path
    text: List[str] = field(default_factory=list)
    blocks: List[str] = field(default_factory=list)  # HTML

    def as_text(self, unsubscribe: Optional[str] = None) -> str:
        footer = ["", "--", f"Stop these emails and delete your details: {unsubscribe}"]
        return "\n".join([*self.text, *(footer if unsubscribe else [])])

    def as_html(self, unsubscribe: Optional[str] = None) -> str:
        """The picture is `cid:picture`, which the mailer attaches."""
        footer = ""
        if unsubscribe:
            footer = (
                f'<p style="{SMALL}">You get this because this address was entered on Japply. '
                f'<a href="{escape(unsubscribe)}" style="color:#6b563b;">'
                "Stop these emails and delete my details</a></p>"
            )
        return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light only">
<meta name="supported-color-schemes" content="light only">
<title>{escape(self.subject)}</title>
<style>
:root {{ color-scheme: light only; }}
@media (max-width: 480px) {{
  .outer {{ padding: 0 0 32px !important; }}
  .inner {{ padding: 30px 24px 12px !important; }}
  .foot {{ padding: 20px 24px 0 !important; }}
}}
</style>
</head>
<body style="margin:0;padding:0;background-color:#ecdfc6;">
<div style="display:none;max-height:0;overflow:hidden;">{escape(self.preview)}{PADDING}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#ecdfc6">
<tr><td class="outer" align="center" style="padding:24px 12px 40px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:600px;">
<tr><td style="font-size:0;line-height:0;">
<img src="cid:picture" width="600" alt="Japply by amor" style="display:block;width:100%;height:auto;border:0;{FONT}font-size:24px;line-height:1.5;font-weight:700;color:#33261a;">
</td></tr>
<tr><td class="inner" bgcolor="#fdf9f0" style="padding:38px 40px 18px;background-color:#fdf9f0;border-radius:0 0 18px 18px;">
<h1 style="{TITLE}">{escape(self.title)}</h1>
{"".join(self.blocks)}
</td></tr>
<tr><td class="foot" style="padding:22px 40px 0;">{footer}</td></tr>
</table>
</td></tr>
</table>
</body>
</html>
"""


def _paragraph(text, style=TEXT):
    return f'<p style="{style}">{escape(text)}</p>'


def _button(label, url):
    return (
        '<table role="presentation" cellpadding="0" cellspacing="0" border="0" '
        'style="margin:6px 0 26px;"><tr><td bgcolor="#33261a" '
        'style="background-color:#33261a;border-radius:29px;">'
        f'<a href="{escape(url)}" style="display:inline-block;padding:16px 30px;{FONT}'
        "font-size:17px;line-height:1.4;font-weight:700;color:#ffffff;text-decoration:none;"
        f'">{escape(label)}</a></td></tr></table>'
    )


def _section(content):
    """A part of the email with a line above it."""
    return f'<div style="margin:0 0 22px;padding:22px 0 0;border-top:1px solid #dcc7a1;">{content}</div>'


def confirmation(course, link):
    ask = f"Confirm that you want an email when Italian universities open or change {course} MSc calls."
    ignore = "If you didn't ask for this, ignore this email and we'll delete your address in a week."
    return Email(
        subject=f"Confirm your {course} alerts",
        title=f"Italy, for an MSc in {course}",
        preview="Press the button to start getting them.",
        picture=PICTURES / "alps.png",
        text=[ask, "", link, "", ignore],
        blocks=[
            _paragraph(ask),
            _button("Confirm my email", link),
            _paragraph(ignore, f"{SMALL}padding-bottom:20px;"),
        ],
    )


def already_confirmed(course):
    lines = [
        f"This address is already signed up for {course} MSc calls in Italy.",
        "There is nothing else to do. We'll email you when a call changes.",
    ]
    return Email(
        subject=f"You already get {course} alerts",
        title="You're already in",
        preview=lines[0],
        picture=PICTURES / "naples.png",
        text=lines,
        blocks=[_paragraph(line) for line in lines],
    )


def _details(match):
    when = WHEN[match.status]
    if match.status == "open" and match.closes:
        when = f"open until {match.closes:%d %B %Y}"
    elif match.status == "upcoming":
        when = f"opens {match.opens:%d %B %Y}"
    return [part for part in (TAUGHT_IN.get(match.language), when) if part]


def _add_courses(email, title, found):
    if not found:
        return
    email.text += [title, ""]
    rows = [f'<h2 style="{SUBTITLE}margin-bottom:16px;">{escape(title)}</h2>']
    for match in found[:MAX_COURSES]:
        details = _details(match)
        warning = "" if match.watched else "We don't check this university yet, so look yourself."
        email.text += [f"{match.course}, {match.school} ({'; '.join(details)})", match.url]
        email.text += [warning, ""] if warning else [""]
        about = ", ".join(details)
        note = " ".join(filter(None, [f"{about[0].upper()}{about[1:]}.", warning]))
        rows.append(
            f'<p style="{TEXT}margin-bottom:18px;"><a href="{escape(match.url)}" '
            f'style="{LINK}font-weight:700;">{escape(match.course)}</a><br>{escape(match.school)}'
            f'<br><span style="font-size:14px;color:#6b563b;">{escape(note)}</span></p>'
        )
    if len(found) > MAX_COURSES:
        more = f"...and {len(found) - MAX_COURSES} more."
        email.text += [more, ""]
        rows.append(_paragraph(more, SMALL))
    email.blocks.append(_section("".join(rows)))


def welcome(course, found):
    promise = f"We'll email you when {course} MSc calls in Italy open or change."
    email = Email(
        subject=f"You're signed up for {course} alerts",
        title="You're in",
        preview=promise,
        picture=PICTURES / "naples.png",
        text=[f"You're in. {promise}", ""],
        blocks=[_paragraph(promise)],
    )
    if not found.exact:
        missing = f"We don't have an MSc in {course} on our list yet."
        email.text += [missing, ""]
        email.blocks.append(_paragraph(missing))
    _add_courses(email, f"{course} courses", found.exact)
    _add_courses(email, "Related courses you may like", found.related)
    email.text.append(CHECK_DATES)
    email.blocks.append(_section(_paragraph(CHECK_DATES, SMALL)))
    return email


def _name(subjects):
    named = ", ".join(subjects[:MAX_SUBJECTS])
    extra = len(subjects) - MAX_SUBJECTS
    return f"{named} and {extra} more" if extra > 0 else named


def _text_lines(title, lines):
    if not lines:
        return []
    shown = [f"  {line}" for line in lines[:MAX_LINES]]
    if len(lines) > MAX_LINES:
        shown.append(f"  ...and {len(lines) - MAX_LINES} more lines")
    return [title, *shown, ""]


def _html_lines(title, lines, colour, mark):
    if not lines:
        return ""
    style = f"margin:0 0 6px;{FONT}font-size:16px;line-height:1.45;color:{colour};"
    shown = [_paragraph(shorten(line, 300, placeholder="..."), style) for line in lines[:MAX_LINES_SHOWN]]
    if len(lines) > MAX_LINES_SHOWN:
        shown.append(_paragraph(f"...and {len(lines) - MAX_LINES_SHOWN} more lines", SMALL))
    return (
        _paragraph(title, f"{SMALL}font-weight:700;padding:12px 0 6px;")
        + f'<div style="margin:0 0 14px;padding:2px 0 2px 16px;border-left:3px solid {mark};">'
        + "".join(shown)
        + "</div>"
    )


def _calls_for(change, subjects, today):
    """Return (new calls, headline, complete) for a reader who follows these subjects."""
    page = change.page
    if not page.text:
        return [], None, True
    known = courses_at(page.school)
    try:
        reading = read_calls(page.text, tuple(known))
    except Exception:  # an alert without dates is better than no alert
        log.exception("Could not read the dates on %s", page.url)
        return [], None, True

    def useful(calls):
        kept = {}
        for call in calls:
            name, about = known.get(call.course, (None, None))
            if not call.is_past(today) and (about is None or about & set(subjects)):
                # Some pages repeat the same call, for example once per tab.
                kept.setdefault((name, call.opens, call.closes, call.heading, call.quote), replace(call, course=name))
        return list(kept.values())

    new, every = useful(new_calls(reading, page.text, change.added)), useful(reading.calls)
    headline = None
    # Only one possible date on the whole page, for everybody, may stand without its wording.
    if len(new) == len(every) == 1 and reading.complete:
        [call] = new
        course = call.course or (page.covers[0] if len(page.covers) == 1 else None)
        known_year = call.opens or call.closes or call.intake
        if course and known_year and call.certain and not (call.depends or call.limited):
            headline = f"{course} call {call.summary(today)}"
    return new, headline, reading.complete


def _capital(text):
    return text[:1].upper() + text[1:]


def _add_calls(email, calls, named, complete, today):
    """Return the HTML for the dates read from a page, and add them to the plain text."""
    if not calls:
        note = f"Japply couldn't read a clear opening date or deadline for {named} in this change."
        email.text += [note, ""]
        return _paragraph(note, f"{SMALL}padding-top:14px;")
    rows = []
    for call in calls[:MAX_CALLS]:
        summary = call.summary(today)
        line = f"{call.course}: {summary}" if call.course else _capital(summary.replace("is open", "open now"))
        words = shorten(call.quote, 300, placeholder="...")
        if call.heading:
            words = f"{shorten(call.heading, 150, placeholder='...')} / {words}"
        quote = f"The page says: \u201c{words}\u201d"
        notes = [quote]
        if call.limited or call.depends:
            notes.append(LIMITED if call.limited else DEPENDS)
        if not call.opens and not call.closes and not call.intake:
            notes.append(UNDATED)
        email.text += [line, *(f"  {note}" for note in notes), ""]
        rows.append(
            _paragraph(line, f"{TEXT}margin:14px 0 4px;font-weight:700;")
            + "".join(_paragraph(note, SMALL) for note in notes)
        )
    if len(calls) > MAX_CALLS or not complete:
        email.text += [MORE_DATES, ""]
        rows.append(_paragraph(MORE_DATES, f"{SMALL}padding-top:14px;"))
    return "".join(rows)


def page_changes(changes, broken=(), today: Optional[date] = None):
    """`changes` maps each change to the subjects to name for it. `broken` pages can't be read."""
    today = today or today_in_italy()
    calls = {change: _calls_for(change, subjects, today) for change, subjects in changes.items()}
    schools = list(dict.fromkeys(change.page.school for change in changes))
    preview = "See what is new on the page."
    if schools:
        dated = list(dict.fromkeys(change.page.school for change in changes if calls[change][0]))
        start, named = ("New call details", dated) if dated else ("Admission page changed", schools)
        subject = f"{start} at {', '.join(named[:3])}"
        if len(named) > 3:
            subject += f" and {len(named) - 3} more"
        title = f"{schools[0]} changed its admission page"
        if len(schools) > 1:
            title = f"{len(schools)} universities changed their admission pages"
        headlines = [headline for _, headline, _ in calls.values()]
        if len(changes) == 1 and headlines[0]:
            title = headlines[0]
            subject = f"{schools[0]}: {title}"
            preview = "See what the official page says."
    else:
        subject = "Some admission pages can't be read"
        title = subject
    email = Email(subject, title, preview, PICTURES / "rome.png")

    for change, subjects in changes.items():
        page, named = change.page, _name(sorted(subjects))
        email.text += [f"{page.school} ({named})", f"Official link: {page.url}", ""]
        found, _, complete = calls[change]
        dates = _add_calls(email, found, named, complete, today)
        email.text += _text_lines("New on the page:", change.added)
        email.text += _text_lines("Removed from the page:", change.removed)
        email.blocks.append(
            _section(
                f'<h2 style="{SUBTITLE}">{escape(page.school)}</h2>'
                + _paragraph(named, SMALL)
                + dates
                + _html_lines("New on the page", change.added, "#33261a", "#8a5628")
                + _html_lines("Removed from the page", change.removed, "#6b563b", "#dcc7a1")
                + _button("Open the official page", page.url)
            )
        )
    if broken:
        warning = "Japply can't read these pages now, so check them yourself:"
        email.text += [warning, *(f"  {p.school}: {p.url} ({p.detail})" for p in broken), ""]
        rows = "".join(
            f'<p style="{TEXT}"><a href="{escape(p.url)}" style="{LINK}">{escape(p.school)}</a>'
            f'<br><span style="font-size:14px;color:#6b563b;">{escape(p.detail or "")}</span></p>'
            for p in broken
        )
        email.preview = email.preview if schools else warning
        email.blocks.append(_section(_paragraph(warning) + rows))
    email.text.append(CHECK_DATES)
    email.blocks.append(_section(_paragraph(CHECK_DATES, SMALL)))
    return email


def sample():
    """A call alert from a university that doesn't exist, to preview one and test the settings."""
    added = [
        "Applications for the MSc in Physics 2027/28 are open from 20 January to 31 March 2027",
        "Who can apply: anybody with a bachelor's degree in Physics or similar",
        "Taught in English, 2 years, 40 places",
        "Application fee: 30 euros",
        "You need: transcript, degree certificate, passport, CV and English B2",
    ]
    page = Page(
        school="University of Amor",
        url=settings.website_url,
        covers=["Physics"],
        text="\n".join(added),
    )
    change = Change(page=page, added=added, removed=["Applications for 2027/28 are not open yet"])
    email = page_changes({change: page.covers}, today=date(2027, 1, 20))
    note = "This is only a preview. University of Amor and its dates are made up."
    email.subject = f"Preview: {email.subject}"
    email.text = [note, "", *email.text]
    email.blocks.insert(0, _paragraph(note))
    return email
