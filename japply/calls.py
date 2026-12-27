"""Read opening dates and deadlines from the text of an admission page.

A wrong deadline can cost somebody an application, so this only reports a date when the page
says what it is for, in English or Italian. Everything else is left for the reader to check.
"""

import re
from dataclasses import dataclass, replace
from datetime import date, timedelta
from functools import lru_cache
from itertools import takewhile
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
    r"webinar", r"events?\b", r"accept(?:ance|ing)?\b", r"accepted (?:candidate|applicant|student)", r"confirm", r"withdraw", r"rinunc", r"updat", r"publish",
    r"pubblica", r"aggiorna", r"posted\b", r"issued\b", r"expected\b", r"around\b", r"approximat",
    r"indicativ", r"previst", r"tentative", r"provisional", r"extended from\b", r"postponed\b",
    r"previous", r"not\b", r"non (?=prima|oltre)", r"was\b", r"were\b", r"last year",
)  # fmt: skip
# "Holding a bachelor's degree" is what an applicant needs, not what the call is for.
NEEDS = re.compile(
    r"\b(?:hold\w*|with|ha(?:ve|s|ving)|obtained|possess\w*)\s+(?:an?\s+|their\s+)?(?:[\w-]+\s+){0,2}"
    r"bachelor\S*(?:\s+degrees?)?",
    re.I,
)
MASTERS = _words(
    r"master['’]?s?\b", r"msc\b", r"second[- ]cycle", r"postgraduate", r"laure[ae] magistral",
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
# "European" on its own is often part of a course name, such as European Studies.
EU = re.compile(
    r"\b(?:EU|UE|EEA)\b|\beuropeans\b"
    r"|\beurope\w+\s+(?:citizen|student|candidat|applicant|national|cittadin)",
    re.I,
)
NOT_EU = re.compile(
    r"\b(?:non|extra|not)\b[- ]?(?:the )?(?:EU|UE|EEA|europe)|\b(?:nonEU|extraUE)", re.I
)
URL = re.compile(r"https?://\S+")
INTAKE = re.compile(r"\b(20\d\d)\s*[/–-]\s*(?:20)?(\d\d)\b(?!-)")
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
COLUMN_OPENS = re.compile(r"\b(?:opening|opens?|start|apertura)\b", re.I)
COLUMN_CLOSES = re.compile(r"\b(?:deadline|closing|closes|scadenza|chiusura)\b", re.I)
NAMES_A_COURSE = _words(r"(?:master(?:'s)?|msc|degree|laurea magistrale) (?:degree )?in\b")
SENTENCE_END = re.compile(r"(?<=[.;!?])\s+(?=[A-ZÀ-Ý])")
FILLER = re.compile(
    r"\b(?:mon|tues|wednes|thurs|fri|satur|sun)day\b|\b\d{1,2}\s*(?:am|pm)\b"
    r"|\b(?:at|on|the|h|hours|ore|cet|cest|am|pm)\b"
    r"|\b\d{1,2}[:.]\d{2}\b|[\W_]",
    re.I,
)
CONTEXT = 3  # lines above a date that can say what it is for
NEWS = re.compile(r"[!?]|\bsoon\b|\bnow open\b", re.I)  # a title, with the day it was posted
READ_MORE = re.compile(r"\W*(?:read|show|learn|see|find out) (?:more|all)\b|\W*leggi", re.I)
FEW_WORDS = 3
MAX_HEADING = 150  # characters
LAST_FOR_VISAS = re.compile(
    r"\b(?:last|final|ultim[ao])\b[^.;)]{0,40}\b(?:non|extra)[- ]?(?:EU|UE)\b", re.I
)
MAX_LABEL = 60  # characters
CARRIES_ON = re.compile(r"\b(?:is|by|until|on|to|from|è|il|entro|al|dal)\W*$", re.I)
MAX_WRAPPED = 4  # lines of one sentence, because PDFs break sentences across lines
MAX_SENTENCE = 500  # characters
BARE = re.compile(r"\W*(?:until|till|by|from|before|entro|dal|dall'|fino al|al)\W*", re.I)
OLD = timedelta(days=180)  # an opening date with no deadline is from an earlier year by then


@dataclass(frozen=True)
class Call:
    opens: Optional[date]
    closes: Optional[date]
    lines: Tuple[int, ...]  # where the page says so
    quote: str
    heading: str = ""  # the line above, when the quote doesn't say what the date is for
    course: Optional[str] = None  # only when the page names one we know
    says_open: bool = False
    applicants: str = ""  # who the deadline is for, when a table says it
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
        if closes and self.applicants:
            closes += f" for {self.applicants}"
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


def _month(text, default=None):
    return next((MONTHS[w] for w in re.findall(r"[a-z]+", text.lower()) if w in MONTHS), default)


def _parse(text, day_first):
    """Return a date, or None if it doesn't exist or could be read two ways."""
    numbers = [int(number) for number in re.findall(r"\d+", text)]
    month = _month(text)
    if month:
        day, year = numbers
    elif re.match(r"\d{4}-", text):
        year, month, day = numbers
    else:
        day, month, year = numbers
        if not day_first and month <= 12 and day <= 12 and day != month:
            return None  # 03/04/2027 could be March or April
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _parse_start(text, end, day_first):
    """The first date of a range such as "12 to 20 January 2027"."""
    if re.search(r"\d{4}", text):
        return _parse(text, day_first)
    day = int(re.match(r"\d+", text).group())
    month = _month(text, end.month)
    try:
        return date(end.year - (month > end.month), month, day)
    except ValueError:
        return None


def _writes_day_first(text):
    """Whether dates such as 15/01/2027 on the page show that its days come before its months."""
    pairs = [
        (int(first), int(second))
        for first, second in re.findall(r"(?<![\d/.])(\d{1,2})[/.](\d{1,2})[/.]\d{4}\b", text)
    ]
    return any(first > 12 for first, _ in pairs) and all(second <= 12 for _, second in pairs)


def _kind(before):
    """Whether the words before a date make it an opening date or a deadline."""
    last = {
        name: max((m.start() for m in pattern.finditer(before)), default=-1)
        for name, pattern in (("opens", OPENS), ("closes", CLOSES))
    }
    if max(last.values()) < 0:
        return None
    return max(last, key=last.get)


def _read_row(sentence, header, day_first):
    """Return (opens, closes, applicants) for a table row whose column titles say what is what."""
    columns = sorted(
        [(match.start(), "opens") for match in COLUMN_OPENS.finditer(header)]
        + [(match.start(), "closes") for match in COLUMN_CLOSES.finditer(header)]
    )
    dates = [_parse(match["end"], day_first) for match in DATES.finditer(sentence)]
    kinds = [kind for _, kind in columns]
    if len(dates) != len(columns) or None in dates or kinds[0] != "opens" or kinds.count("opens") > 1:
        return None
    deadlines = [
        (day, header[start:end])
        for day, (start, _), end in zip(
            dates, columns, [start for start, _ in columns[1:]] + [len(header)]
        )
    ][1:]
    if len(deadlines) == 1:
        [(closes, _)], applicants = deadlines, ""
    else:
        for_abroad = [day for day, title in deadlines if NOT_EU.search(title)]
        if len(for_abroad) != 1:
            return None
        closes, applicants = for_abroad[0], "non-EU students"
    return (dates[0], closes, applicants) if dates[0] < closes else None


def _is_row(sentence):
    dates = list(DATES.finditer(sentence))
    return (
        len(dates) > 1
        and not any(match["start"] for match in dates)
        and bool(re.fullmatch(r"[\s\d:]*", sentence[dates[0].end() : dates[1].start()]))
    )


def _read_sentence(sentence, above, day_first):
    """Return ([(opens, closes)], unclear) for the dates in one sentence."""
    found, unclear, end_of_last = [], False, 0
    dates = list(DATES.finditer(sentence))
    sentence_applies = APPLYING.search(sentence)
    about_applying = (
        sentence_applies
        or any(APPLYING.search(line) for line in above)
        or (re.search(r"deadline", sentence, re.I) and any(NAMES_A_COURSE.search(x) for x in above))
    )
    if _is_row(sentence):
        return [], True  # only the column titles say what each date is
    if BARE.fullmatch(DATES.sub("", sentence)):
        return [], True  # such as "until 15 June 2027", with nothing on what ends then
    if NO_YEAR.search(DATES.sub(" ", sentence)):
        return [], bool(about_applying and not OTHER.search(sentence))
    for index, match in enumerate(dates):
        before = NEEDS.sub("", sentence[end_of_last : match.start()])
        next_start = dates[index + 1].start() if index + 1 < len(dates) else len(sentence)
        after = OTHER_AFTER.match(sentence[match.end() : next_start])
        end_of_last = match.end()
        if OTHER.search(before) or (after and OTHER.search(after["what"])):
            continue
        end = _parse(match["end"], day_first)
        start = match["start"] and end and _parse_start(match["start"], end, day_first)
        kind = _kind(before)
        if not about_applying and not kind:
            continue
        heading = OTHER_HEADING if sentence_applies else OTHER
        fits_heading = sentence_applies and MASTERS.search(sentence)
        misfit = not fits_heading and any(heading.search(line) for line in above)
        if not about_applying or not end or misfit:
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


def _units(lines):
    """Join the lines of a wrapped sentence. Return [(line numbers, text)]."""
    units = []
    for index, line in enumerate(lines):
        alone = line.startswith("http") or BARE.fullmatch(DATES.sub("", line))
        if units and re.match(r"[a-zà-ÿ]", line) and not alone:
            numbers, text = units[-1]
            fits = len(numbers) < MAX_WRAPPED and len(text) + len(line) < MAX_SENTENCE
            if fits and not re.search(r"[.;:!?]$", text) and not URL.search(text):
                units[-1] = ((*numbers, index), f"{text} {line}")
                continue
        if units and line.startswith("(") and _is_row(units[-1][1]):
            numbers, text = units[-1]  # a note that belongs to the table row before it
            units[-1] = ((*numbers, index), f"{text} {line}")
            continue
        units.append(((index,), line))
    return units


def _is_label(text):
    """Whether a line can say what the date alone on the next line is for."""
    if DATES.search(text) or NEWS.search(text):
        return False
    return len(text) <= MAX_LABEL or bool(CARRIES_ON.search(text))


def _is_limited(text):
    return bool(LIMITED.search(text) or (EU.search(text) and not NOT_EU.search(text)))


def _intake(text):
    years = INTAKE.findall(URL.sub(" ", DATES.sub(" ", text)))
    return max((int(y) for y, following in years if int(y) % 100 + 1 == int(following)), default=None)


def _heading(above):
    """The closest line above a date that is a text of its own, not a date or page code."""
    for line in above:
        if READ_MORE.match(line):
            continue
        if not DATES.search(line) and re.match(r"[^\w.#{]*\w", line) and re.search(r"[^\W\d_]{2}", line):
            return line
    return ""


def _is_for_eu(above):
    """Whether the lines above a date, up to the date before it, are a heading for EU students."""
    section = list(takewhile(lambda line: not DATES.search(line), above))
    heading = _heading(section)
    if any(NOT_EU.search(line) for line in section) and not LIMITED.search(heading):
        return False  # they mention both groups, so the date may be for either
    is_sentence = len(heading) > MAX_HEADING or heading.endswith((".", "!", "?"))
    return _is_limited(heading) and not is_sentence


def _says_little(sentence):
    """Whether the words around a date leave open what it is for, such as "Application period"."""
    words = re.findall(r"[^\W\d_]{3,}", FILLER.sub(" ", DATES.sub(" ", URL.sub(" ", sentence))))
    return len(words) <= FEW_WORDS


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
    names = [(name, _name_pattern(name)) for name in dict.fromkeys(course_names)]
    depends_everywhere = bool(re.search(r"\b(?:citizenship|nationality|cittadinanza)\b", text, re.I))
    day_first = _writes_day_first(text)
    units = _units(text.splitlines())
    calls, complete, header, visas_over = [], True, "", False

    for index, (used, line) in enumerate(units):
        first = index
        if not DATES.search(line) and COLUMN_OPENS.search(line) and COLUMN_CLOSES.search(line):
            header, visas_over = line, False
        if _only_date(line):
            numbers, label = units[index - 1] if index else ((), "")
            if not label or not _is_label(label):
                complete = complete and not label
                continue
            joint = " " if CARRIES_ON.search(label) else ": "
            line, used, first = f"{label.rstrip(' :')}{joint}{line}", (*numbers, *used), index - 1
        above = [text for _, text in units[max(0, first - CONTEXT) : first][::-1]]
        near = [line, *above]
        for sentence in SENTENCE_END.split(line):
            says_open = bool(
                SAYS_OPEN.search(sentence)
                and not UNSURE_OPEN.search(sentence)
                and not re.search(r"bachelor|undergraduate|ph\.?d|scholarship", sentence, re.I)
            )
            row = header and _is_row(sentence) and _read_row(sentence, header, day_first)
            applicants = row[2] if row else ""
            found, unclear = ([row[:2]], False) if row else _read_sentence(sentence, above, day_first)
            complete = complete and not unclear
            if says_open and not found and (not unclear or TABLE_OPEN.match(sentence)):
                found = [(None, None)]
            course = _find_course(line, above, names) if found else None
            certain = bool(APPLYING.search(sentence))
            heading = header if row else _heading(above)
            # A line that names non-EU students itself doesn't follow an "EU students" heading.
            limited = _is_limited(URL.sub(" ", line)) or bool(row and visas_over)
            if not row and not NOT_EU.search(line):
                limited = limited or _is_for_eu(above)
            calls += [
                Call(
                    opens=opens,
                    closes=closes,
                    lines=used,
                    quote=sentence,
                    heading=heading if not course and (not certain or _says_little(sentence)) else "",
                    course=course,
                    says_open=says_open,
                    applicants=applicants,
                    depends=depends_everywhere or any(AUDIENCE.search(part) for part in near),
                    limited=limited,
                    intake=_intake(line),
                    certain=certain,
                )
                for opens, closes in found
            ]
            visas_over = visas_over or bool(row and LAST_FOR_VISAS.search(sentence))
    return Reading(tuple(_pair(calls)), complete)


def new_calls(reading, text, added):
    """The calls whose wording is among the lines just added to the page."""
    lines, added = text.splitlines(), set(added)
    return [call for call in reading.calls if any(lines[i] in added for i in call.lines)]
