"""Read opening dates and deadlines from the text of an admission page.

A wrong deadline can cost somebody an application, so this only reports a date when the page
says what it is for, in English or Italian. Everything else is left for the reader to check.
"""

import re
from dataclasses import dataclass, replace
from datetime import date, timedelta
from functools import lru_cache
from typing import Optional, Tuple

MONTHS = {
    name: number
    for number, names in enumerate(
        (
            "january jan gennaio gen",
            "february feb febbraio",
            "march mar marzo",
            "april apr aprile",
            "may maggio mag",
            "june jun giugno giu",
            "july jul luglio lug",
            "august aug agosto ago",
            "september sept sep settembre set",
            "october oct ottobre ott",
            "november nov novembre",
            "december dec dicembre dic",
        ),
        start=1,
    )
    for name in names.split()
}
MONTH = "(?:" + "|".join(sorted(MONTHS, key=len, reverse=True)) + r")\b\.?"
DAY = r"(?<![\d/.-])\d{1,2}(?:st|nd|rd|th|°|º)?"
FULL = (
    rf"{DAY}\s+(?:of\s+)?{MONTH},?\s+\d{{4}}\b|\b{MONTH}\s+{DAY},?\s+\d{{4}}\b"
    r"|\b\d{4}-\d{2}-\d{2}\b|(?<![\d/.-])\d{1,2}[/.]\d{1,2}[/.]\d{4}\b"
)
UNTIL = r"\s*(?:to|until|till|through|al|fino al|-|–|—)\s*(?:the\s+)?"
DATES = re.compile(rf"(?:(?P<start>{FULL}|{DAY}(?:\s+{MONTH})?){UNTIL})?(?P<end>{FULL})", re.I)
NO_YEAR = re.compile(rf"{DAY}\s+{MONTH}|\b{MONTH}\s+{DAY}(?!\d)", re.I)


def _words(*patterns):
    return re.compile(r"\b(?:" + "|".join(patterns) + ")", re.I)


OPENS = _words(
    r"open(?:s|ing)?\b", r"from\b", r"start(?:s|ing)?\b", r"apertura\b", r"apr(?:e|ono)\b",
    r"dal\b", r"dall'", r"a partire\b", r"inizio\b",
)  # fmt: skip
CLOSES = _words(
    r"deadlines?\b", r"clos(?:e|es|ing)\b", r"until\b", r"till\b", r"by\b", r"no later than\b",
    r"before\b", r"end date\b", r"expir", r"scaden", r"scade\b", r"entro\b", r"fino al\b",
    r"chiu(?:sura|de|dono)\b", r"termine\b",
)  # fmt: skip
APPLYING = _words(
    r"appl(?:y|ying|ied|ication)", r"calls?\b", r"admission", r"intakes?\b", r"rounds?\b",
    r"candidat", r"domand", r"band[oi]\b", r"ammission",
)  # fmt: skip
# Studies and money that have their own deadlines. A heading with one covers the lines under it.
OTHER_CALLS = (
    r"scholarship", r"grants?\b", r"bors[ae]\b", r"bachelor", r"undergraduate", r"first[- ]cycle",
    r"triennal", r"ph\.?d", r"doctora", r"dottorat", r"single[- ]cycle", r"ciclo unico",
    r"(?:summer|winter) school", r"erasmus", r"exchange", r"master universitari", r"speciali[sz]",
    r"fees?\b", r"tuition", r"tass[ae]\b",
)  # fmt: skip
OTHER_HEADING = _words(*OTHER_CALLS)
# Dates about something other than applying to a master's, or that the page itself isn't sure of.
OTHER = _words(
    *OTHER_CALLS,
    r"results?\b", r"rankings?\b", r"graduatori", r"esit[oi]\b", 
    r"contribut", r"pay(?:ment|ing)?s?\b",
    r"pagament", r"(?:pre-?)?enrol", r"matriculat", r"immatricol", r"(?:pre)?iscri", r"universitaly",
    r"interviews?\b", r"colloqui", r"tests?\b", r"exams?\b", r"esam[ei]\b", r"prov[ae]\b",
    r"lectures?\b", r"lessons?\b", r"lezion", r"classes\b", r"semest", r"academic year (?:starts|begins)",
    r"documents?\b", r"documentazion", r"upload", r"regist(?:er|ration)",
    r"transfer", r"trasferiment", r"housing", r"accommodation", r"alloggi", r"open days?\b",
    r"webinar", r"events?\b", r"accept", r"confirm", r"withdraw", r"rinunc", r"updat", r"publish",
    r"pubblica", r"aggiorna", r"posted\b", r"issued\b", r"expected\b", r"around\b", r"approximat",
    r"indicativ", r"previst", r"tentative", r"provisional", r"extended from\b", r"postponed\b",
    r"previous", r"not\b", r"non (?=prima|oltre)", r"was\b", r"were\b", r"last year",
)  # fmt: skip
OTHER_AFTER = re.compile(r"^[\s,(]*(?:(?:for|to|per)\b|:)(?P<what>.{0,60})", re.I)
AUDIENCE = _words(
    r"(?:non|extra)?[- ]?(?:EU|UE)\b", r"visas?\b", r"visto\b", r"europe", r"resid", r"abroad\b",
    r"foreign", r"international (?:student|applicant|candidate)", r"stranier", r"estero\b",
    r"italian (?:citizen|degree|qualif|student)", r"citizen", r"cittadin", r"nationalit",
)  # fmt: skip
LIMITED = re.compile(
    r"\b(?:only|exclusively|reserved|solo|esclusivamente|riservat\w+)\b.{0,40}\b(?:EU|UE|citizens?|students?|"
    r"candidates?|applicants?|cittadini|studenti|candidati)\b",
    re.I,
)
INTAKE = re.compile(r"\b(20\d\d)\s*[/–-]\s*(?:20)?\d\d\b(?!-)")
SAYS_OPEN = re.compile(
    r"\b(?:applications?|calls?(?!\s+cent)|admissions?)\b[^.;:]{0,150}?\b(?:is|are|now)\s+(?:now\s+)?open\b"
    r"(?!\s*(?:days?|only|exclusively|to)\b)|^application open\b"
    r"|\b(?:candidature|bando|domande)\b[^.;:]{0,80}?\b(?:è|sono)\s+apert[aeio]\b(?!\s+(?:solo|a|ai|agli|alle)\b)",
    re.I,
)
TABLE_OPEN = re.compile(r"application open\b", re.I)
UNSURE_OPEN = _words(
    r"not\b", r"non\b", r"no longer\b", r"soon\b", r"will\b", r"when\b", r"once\b", r"if\b",
    r"until\b", r"whether\b", r"quando\b", r"se\b",
)  # fmt: skip
NAMES_A_COURSE = _words(r"(?:master(?:'s)?|msc|degree|laurea magistrale) (?:degree )?in\b")
SENTENCE_END = re.compile(r"(?<=[.;!?])\s+(?=[A-ZÀ-Ý])")
FILLER = re.compile(
    r"\b(?:mon|tues|wednes|thurs|fri|satur|sun)day\b|\b(?:at|h|hours|ore|cet|cest|am|pm)\b"
    r"|\b\d{1,2}[:.]\d{2}\b|[\W_]",
    re.I,
)
CONTEXT = 3  # lines above a date that can say what it is for
NEWS = re.compile(r"[!?]|\bsoon\b|\bnow open\b", re.I)  # a title, with the day it was posted
MAX_LABEL = 60  # characters
BARE = re.compile(r"\W*(?:until|till|by|from|before|entro|dal|dall'|fino al|al)\W*", re.I)
OLD = timedelta(days=180)  # an opening date with no deadline is from an earlier year by then


@dataclass(frozen=True)
class Call:
    opens: Optional[date]
    closes: Optional[date]
    lines: Tuple[int, ...]  # where the page says so
    quote: str
    course: Optional[str] = None  # only when the page names one we know
    says_open: bool = False
    depends: bool = False  # the date may be for some applicants only
    limited: bool = False  # the page says it is only for some applicants
    intake: Optional[int] = None  # the year the studies start, when the page says it
    certain: bool = False  # the words next to the date are about applying

    def is_past(self, today):
        if self.intake and today > date(self.intake, 10, 31):
            return True
        if self.closes:
            return self.closes < today
        return bool(self.opens and today - self.opens > OLD)

    def summary(self, today):
        """Such as "is open, closes 31 March 2027"."""
        closes = f"closes {_show(self.closes)}" if self.closes else ""
        if self.opens and self.opens > today:
            start = f"opens {_show(self.opens)}"
        elif self.says_open or (self.opens and self.closes):
            start = "is open"
        else:
            start = f"opened {_show(self.opens)}" if self.opens else ""
        return ", ".join(filter(None, [start, closes]))


@dataclass(frozen=True)
class Reading:
    calls: Tuple[Call, ...]
    complete: bool  # False when the page has more dates about applying that we couldn't read


def _show(day):
    return f"{day.day} {day:%B %Y}"


def _parse(text):
    """Return a date, or None if it doesn't exist or could be read two ways."""
    numbers = [int(number) for number in re.findall(r"\d+", text)]
    month = next((MONTHS[w] for w in re.findall(r"[a-z]+", text.lower()) if w in MONTHS), None)
    if month:
        day, year = numbers
    elif re.match(r"\d{4}-", text):
        year, month, day = numbers
    else:
        day, month, year = numbers
        if month <= 12 and day <= 12 and day != month:
            return None  # 03/04/2027 could be March or April
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _parse_start(text, end):
    """The first date of a range such as "12 to 20 January 2027"."""
    if re.search(r"\d{4}", text):
        return _parse(text)
    day = int(re.match(r"\d+", text).group())
    month = next((MONTHS[w] for w in re.findall(r"[a-z]+", text.lower()) if w in MONTHS), end.month)
    try:
        return date(end.year - (month > end.month), month, day)
    except ValueError:
        return None


def _kind(before):
    """Whether the words before a date make it an opening date or a deadline."""
    last = {
        name: max((m.start() for m in pattern.finditer(before)), default=-1)
        for name, pattern in (("opens", OPENS), ("closes", CLOSES))
    }
    if max(last.values()) < 0:
        return None
    return max(last, key=last.get)


def _read_sentence(sentence, above):
    """Return ([(opens, closes)], unclear) for the dates in one sentence."""
    found, unclear, end_of_last = [], False, 0
    dates = list(DATES.finditer(sentence))
    about_applying = APPLYING.search(sentence) or any(APPLYING.search(line) for line in above)
    if len(dates) > 1 and re.fullmatch(
        r"[\s\d:]*", sentence[dates[0].end() : dates[1].start()]
    ):
        return [], True  # a table row, where only the column titles say what each date is
    if BARE.fullmatch(DATES.sub("", sentence)):
        return [], True  # such as "until 15 June 2027", with nothing on what ends then
    if NO_YEAR.search(DATES.sub(" ", sentence)):
        return [], bool(about_applying and not OTHER.search(sentence))
    for index, match in enumerate(dates):
        before = sentence[end_of_last : match.start()]
        next_start = dates[index + 1].start() if index + 1 < len(dates) else len(sentence)
        after = OTHER_AFTER.match(sentence[match.end() : next_start])
        end_of_last = match.end()
        if OTHER.search(before) or (after and OTHER.search(after["what"])):
            continue
        end = _parse(match["end"])
        start = match["start"] and end and _parse_start(match["start"], end)
        kind = _kind(before)
        if not about_applying and not kind:
            continue
        heading = OTHER_HEADING if APPLYING.search(sentence) else OTHER
        if not about_applying or not end or any(heading.search(line) for line in above):
            unclear = True
        elif match["start"]:
            if start and start < end:
                found.append((start, end))
            else:
                unclear = True
        elif kind:
            found.append((end, None) if kind == "opens" else (None, end))
        else:
            unclear = True
    return found, unclear


def _only_date(line):
    return bool(DATES.search(line)) and not FILLER.sub("", DATES.sub("", line))


def _pair(calls):
    """Join an opening date with the deadline that follows it."""
    paired = []
    for call in calls:
        last = paired[-1] if paired else None
        if (
            last
            and last.opens
            and not last.closes
            and call.closes
            and not call.opens
            and call.lines[0] - last.lines[-1] <= CONTEXT
            and last.opens < call.closes
        ):
            quote = last.quote if call.quote == last.quote else f"{last.quote} / {call.quote}"
            paired[-1] = replace(
                last,
                closes=call.closes,
                lines=tuple(dict.fromkeys(last.lines + call.lines)),
                quote=quote,
                depends=last.depends or call.depends,
                limited=last.limited or call.limited,
                intake=last.intake or call.intake,
                certain=last.certain or call.certain,
            )
        else:
            paired.append(call)
    return paired


def _name_pattern(name):
    """Match a course name only where it stands alone, so "Medical Physics" isn't "Physics"."""
    before = r"(?:^|[,;:(–—|/\"“-]\s*|\b(?:in|msc|master|degree|course|of science in)\s+)"
    after = (
        r"(?=\s*(?:$|[,;:.()–—|/\"”-]|\d|\b(?:master|msc|degree|programme|program|course|call|"
        r"is|are|opens?|closes?|deadline|applications?|scadenza|for|a\.y\.)\b))"
    )
    return re.compile(before + re.escape(name) + after, re.I)


def _find_course(line, above, names):
    """The course named closest to the date. None if there is none, or more than one."""
    for candidate in [line, *above]:
        if candidate is not line and DATES.search(candidate):
            return None  # that line is about another date
        found = [name for name, pattern in names if pattern.search(candidate)]
        found = [n for n in found if not any(n != o and n.lower() in o.lower() for o in found)]
        if found:
            return found[0] if len(found) == 1 else None
        if NAMES_A_COURSE.search(candidate):
            return None  # it names a course that isn't on our list
    return None


@lru_cache(maxsize=128)  # every subscriber's email reads the same pages
def read_calls(text, course_names=()):
    """Find every opening date and deadline for applications in the text of a page."""
    lines = text.splitlines()
    names = [(name, _name_pattern(name)) for name in dict.fromkeys(course_names)]
    depends_everywhere = bool(re.search(r"\b(?:citizenship|nationality|cittadinanza)\b", text, re.I))
    calls, complete = [], True

    for index, line in enumerate(lines):
        used, first = (index,), index
        if _only_date(line):
            label = lines[index - 1] if index else ""
            if not label or len(label) > MAX_LABEL or DATES.search(label) or NEWS.search(label):
                complete = complete and not label
                continue
            line, used, first = f"{label.rstrip(' :')}: {line}", (index - 1, index), index - 1
        above = lines[max(0, first - CONTEXT) : first][::-1]
        near = [line, *above]
        for sentence in SENTENCE_END.split(line):
            says_open = bool(
                SAYS_OPEN.search(sentence)
                and not UNSURE_OPEN.search(sentence)
                and not re.search(r"bachelor|undergraduate|ph\.?d|scholarship", sentence, re.I)
            )
            found, unclear = _read_sentence(sentence, above)
            complete = complete and not unclear
            if says_open and not found and (not unclear or TABLE_OPEN.match(sentence)):
                found = [(None, None)]
            calls += [
                Call(
                    opens=opens,
                    closes=closes,
                    lines=used,
                    quote=sentence,
                    course=_find_course(line, above, names),
                    says_open=says_open,
                    depends=depends_everywhere or any(AUDIENCE.search(part) for part in near),
                    limited=bool(LIMITED.search(line)),
                    intake=max(map(int, INTAKE.findall(DATES.sub(" ", line))), default=None),
                    certain=bool(APPLYING.search(sentence)),
                )
                for opens, closes in found
            ]
    return Reading(tuple(_pair(calls)), complete)


def new_calls(reading, text, added):
    """The calls whose wording is among the lines just added to the page."""
    lines, added = text.splitlines(), set(added)
    return [call for call in reading.calls if any(lines[i] in added for i in call.lines)]
