"""Local, inspectable English action extraction."""

import calendar
import re
from datetime import date, timedelta

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

NAME = r"[A-Z][\w'-]*(?: [A-Z][\w'-]*)?"
ASSIGN = re.compile(
    rf"^({NAME})\s+(?i:will|must|should|needs? to|to|has to|is going to|agreed to|can you|is responsible for)\s+(.+)"
)
REQUEST = re.compile(
    r"^(?:please|kindly|could you|can you|remember to|don't forget to|we need to|i need to|action item:)\s+",
    re.I,
)
VERB = re.compile(
    r"^(send|call|book|draft|confirm|prepare|review|pay|fix|update|schedule|check|email|buy|submit|finish|follow up|share|contact|arrange|collect|write|test|deploy|create|order|complete|ask|remind|organise|plan|upload|chase|meet|renew|forward|publish|investigate|deliver|run|resolve|design|bring|pick up|sign|audit|discuss|organize|set up)\b",
    re.I,
)
NEG = re.compile(
    r"\b(won't|will not|do not|don't(?! forget)|no need|already|cancelled|no longer|should not|must not|not going to)\b",
    re.I,
)
HIGH = re.compile(r"\b(urgent|asap|critical|high priority)\b", re.I)


def deadline(text, base):
    match = re.search(r"\b\d{4}-\d\d-\d\d\b", text)
    if match:
        return date.fromisoformat(match[0])
    match = re.search(
        r"\b(\d{1,2})(?:st|nd|rd|th)? ([a-z]+)(?:,? (\d{4}))?\b", text.lower()
    )
    if match:
        day, month, year = match.groups()
        for i, full in enumerate(calendar.month_name):
            if i and month in (full.lower(), full[:3].lower()):
                value = date(int(year or base.year), i, int(day))
                return (
                    value.replace(year=base.year + 1)
                    if not year and value < base
                    else value
                )
    if re.search(r"\btomorrow\b", text, re.I):
        return base + timedelta(days=1)
    if re.search(r"\b(today|tonight)\b", text, re.I):
        return base
    for i, name in enumerate(calendar.day_name):
        if re.search(rf"\b{name}\b", text, re.I):
            return base + timedelta(days=(i - base.weekday()) % 7)


def features(s):
    return [
        bool(ASSIGN.match(s)),
        bool(REQUEST.match(s)),
        bool(VERB.match(s)),
        bool(re.search(r"\b(by|before|due|tomorrow)\b", s, re.I)),
        bool(re.search(r"\b(was|were|done|finished|yesterday|completed)\b", s, re.I)),
    ]


positive = [
    "Mo will attend",
    "I must leave",
    "Lee to present by noon",
    "We should talk",
    "Please help",
    "Can you reply tomorrow",
    "Kindly respond",
    "Remember to pack",
    "Call Jo",
    "Submit forms before noon",
    "Pay rent",
    "Review results",
]
negative = [
    "The client is happy",
    "Nothing else",
    "Lunch tomorrow",
    "It was done",
    "We met yesterday",
    "Sales rose by ten",
    "It is due",
    "All good",
    "We finished before noon",
    "No changes",
]
model = LogisticRegression(C=12).fit(
    [features(s) for s in positive + negative],
    [1] * len(positive) + [0] * len(negative),
)


def summarise(lines):
    try:
        vectors = TfidfVectorizer(stop_words="english").fit_transform(lines)
        relevance = (vectors @ vectors.mean(axis=0).T).A1
        relevance[0] += 0.2
        chosen = sorted(relevance.argsort()[-(2 if len(lines) > 3 else 1) :])
        return ". ".join(lines[i] for i in chosen)[:240]
    except ValueError:
        return lines[0][:240]


def analyse(raw, base):
    lines = [
        s.strip(" •-\t")
        for s in re.split(
            r"[;\n]+|[.!?]+(?:\s+|$)|,? and (?=[A-Z]\w+ (?:will|must|to) )", raw
        )
        if s.strip(" •-\t")
    ]
    if not lines or len(lines) > 300:
        raise ValueError("Use 1–300 sentences.")
    tasks = []
    for source in lines:
        s = re.sub(
            r"^(urgent|high priority|todo|action)[: ,]+", "", source, flags=re.I
        ).replace("’", "'")
        s = re.sub(r"^(\w+)'ll\b", r"\1 will", s)
        direct = re.match(rf"^({NAME})[:,]\s*(.+)", s)
        owner = ""
        if direct:
            owner, s = direct.groups()
        approval = re.fullmatch(rf"(.+?) (?:still )?needs approval from ({NAME})", s)
        if approval:
            owner = approval[2]
            s = "Please approve " + approval[1]
        s = re.sub(r"^would you mind\s+", "Please ", s, flags=re.I)
        if (
            re.search(
                r"^(Review|Update|Test|Email|Call) \w+ (were|was|are|is)\b", s, re.I
            )
            or re.search(r"\bwill (?:be|not)\b", s, re.I)
            or NEG.search(s)
            or not model.predict([features(s)])[0]
        ):
            continue
        assigned = ASSIGN.match(s)
        if assigned:
            owner, s = assigned.groups()
        if owner in ("We", "Team", "Someone", "They"):
            owner = ""
        title = REQUEST.sub("", s)
        if not title.strip():
            continue
        try:
            due = deadline(s, base)
        except (ValueError, OverflowError):
            due = None
        tasks.append(
            dict(
                title=title,
                owner=owner,
                due=due.isoformat() if due else "",
                priority="High" if HIGH.search(source) else "Normal",
                source=source,
                done=False,
            )
        )
    return dict(summary=summarise(lines), tasks=tasks)
