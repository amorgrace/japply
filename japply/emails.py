"""What each email says and how it looks.

Every email has a plain text version and an HTML one in the website's colours. The picture is
attached to the email, so it shows without the website being reachable.
"""

from dataclasses import dataclass, field
from html import escape
from pathlib import Path
from textwrap import shorten
from typing import List, Optional

from japply.config import settings
from japply.db import Change, Page

PICTURES = Path(__file__).resolve().parent / "pictures"
MAX_COURSES = 10  # per section in the welcome email
MAX_LINES = 40  # per page, in the plain text
MAX_LINES_SHOWN = 12  # per page, in the designed version, which links to the rest
MAX_SUBJECTS = 3  # named per page, because some pages cover every subject
CHECK_DATES = "Always confirm dates on the official page before you apply."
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
LINK = "color:#33261a;text-decoration:underline;"
EDGE = "1px solid #cfb78c"  # so the white part shows on white
FLAG = ("#008c45", "#fffdf7", "#cd212a")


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
<tr><td>{_ribbon(8)}</td></tr>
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


def _ribbon(height, width="100%", edge="0"):
    """The Italian flag as a strip. Mail apps drop gradients, so it is three table cells."""
    cells = "".join(
        f'<td width="33%" height="{height}" bgcolor="{colour}" style="background-color:{colour};'
        f'font-size:0;line-height:0;height:{height}px;">&nbsp;</td>'
        for colour in FLAG
    )
    return (
        f'<table role="presentation" width="{width}" cellpadding="0" cellspacing="0" border="0" style="border:{edge};">'
        f"<tr>{cells}</tr></table>"
    )


def _small_flag():
    """A flag that sits in a line of text, before a link."""
    cells = "".join(
        f'<span style="background-color:{colour};font-size:11px;line-height:1;">&nbsp;&nbsp;</span>'
        for colour in FLAG
    )
    return f'<span aria-hidden="true" style="border:{EDGE};white-space:nowrap;font-size:11px;line-height:1;">{cells}</span>&nbsp; '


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
            f'<p style="{TEXT}margin-bottom:18px;">{_small_flag()}<a href="{escape(match.url)}" '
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


def _html_lines(title, lines, colour, strip=""):
    if not lines:
        return ""
    style = f"margin:0 0 6px;{FONT}font-size:16px;line-height:1.45;color:{colour};"
    shown = [_paragraph(shorten(line, 300, placeholder="..."), style) for line in lines[:MAX_LINES_SHOWN]]
    if len(lines) > MAX_LINES_SHOWN:
        shown.append(_paragraph(f"...and {len(lines) - MAX_LINES_SHOWN} more lines", SMALL))
    return (
        _paragraph(title, f"{SMALL}font-weight:700;padding:12px 0 6px;")
        + f'{strip}<div style="margin:0 0 14px;padding:10px 0 2px;">'
        + "".join(shown)
        + "</div>"
    )


def page_changes(changes, broken=()):
    """`changes` maps each change to the subjects to name for it. `broken` pages can't be read."""
    schools = list(dict.fromkeys(change.page.school for change in changes))
    if schools:
        subject = f"Admission page changed at {', '.join(schools[:3])}"
        if len(schools) > 3:
            subject += f" and {len(schools) - 3} more"
        title = f"{schools[0]} changed its admission page"
        if len(schools) > 1:
            title = f"{len(schools)} universities changed their admission pages"
    else:
        subject = "Some admission pages can't be read"
        title = subject
    email = Email(subject, title, "See what is new on the page.", PICTURES / "rome.png")

    for change, subjects in changes.items():
        page, named = change.page, _name(sorted(subjects))
        email.text += [f"{page.school} ({named})", f"Official link: {page.url}", ""]
        email.text += _text_lines("New on the page:", change.added)
        email.text += _text_lines("Removed from the page:", change.removed)
        email.blocks.append(
            _section(
                f'<h2 style="{SUBTITLE}">{escape(page.school)}</h2>'
                + _paragraph(named, SMALL)
                + _html_lines("New on the page", change.added, "#33261a", _ribbon(5, 96, EDGE))
                + _html_lines("Removed from the page", change.removed, "#6b563b")
                + _button("Open the official page", page.url)
            )
        )
    if broken:
        warning = "Japply can't read these pages now, so check them yourself:"
        email.text += [warning, *(f"  {p.school}: {p.url} ({p.detail})" for p in broken), ""]
        rows = "".join(
            f'<p style="{TEXT}">{_small_flag()}<a href="{escape(p.url)}" style="{LINK}">{escape(p.school)}</a>'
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
    page = Page(school="University of Amor", url=settings.website_url, covers=["Physics"])
    change = Change(
        page=page,
        added=[
            "Applications for the MSc in Physics 2027/28 are now open",
            "Who can apply: EU and non-EU students with a bachelor's degree in Physics or similar",
            "Opens 20 January 2027, closes 31 March 2027 at 13:00 (Italian time)",
            "Taught in English, 2 years, 40 places",
            "Application fee: 30 euros",
            "You need: transcript, degree certificate, passport, CV and English B2",
        ],
        removed=["Applications for 2027/28 are not open yet"],
    )
    email = page_changes({change: page.covers})
    note = "This is only a preview. University of Amor and its dates are made up."
    email.subject = f"Preview: {email.subject}"
    email.text = [note, "", *email.text]
    email.blocks.insert(0, _paragraph(note))
    return email
