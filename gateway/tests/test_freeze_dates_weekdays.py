"""LIVE-P508 동결 일정 문서의 요일과 M9 결정 시각을 검증한다."""

import re
from datetime import date
from pathlib import Path

_HANDOFF = Path(__file__).resolve().parents[2] / "handoff"
_TIMELINE = _HANDOFF / "freeze-timeline-1204-1209.md"
_DECISIONS = _HANDOFF / "decision-packet-1206-1207.md"
_CHECKLIST = _HANDOFF / "freeze-checklist-1209.md"
_WEEKDAYS = "월화수목금토일"
_SPACE = r"[^\S\n]"
_DATE = (
    r"(?<![\d/-])(?:(?P<year>\d{4})[-/])?"
    rf"(?P<month>\d{{1,2}})(?:[-/]|월{_SPACE}*)"
    r"(?P<day>\d{1,2})일?(?![\d/-])"
)
_WEEKDAY = (
    rf"(?:\({_SPACE}*(?P<short>[{_WEEKDAYS}])(?:요일)?{_SPACE}*\)"
    rf"|(?P<long>[{_WEEKDAYS}])요일)"
)
_DATE_WEEKDAY = re.compile(rf"{_DATE}{_SPACE}*{_WEEKDAY}")
_DATE_MIDNIGHT = re.compile(
    rf"{_DATE}(?:{_SPACE}*{_WEEKDAY})?{_SPACE}+(?P<clock>24:00|00:00)(?![\d:])"
    rf"(?:{_SPACE}*\(?(?P<zone>[A-Z]{{2,}}(?![\w/])|[A-Za-z_]+/[A-Za-z_]+|[+-]\d{{2}}:?\d{{2}}))?"
)
_MIN_WEEKDAY_PAIRS = 8
_MIN_DEADLINES = {_TIMELINE: 20, _DECISIONS: 4, _CHECKLIST: 3}


def _documents():
    return (*_MIN_DEADLINES, *sorted((_HANDOFF / "memory-split").glob("freeze-checklist-1209*.md")))


def _calendar_date(match):
    return date(int(match["year"] or 2026), int(match["month"]), int(match["day"]))


def _matches(path, pattern):
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        location = f"handoff/{path.relative_to(_HANDOFF)}:{line_number}"
        for match in pattern.finditer(line):
            yield location, match


def test_live_p508_freeze_weekdays():
    issues = []
    count = 0
    for path in _documents():
        for location, match in _matches(path, _DATE_WEEKDAY):
            count += 1
            try:
                calendar_date = _calendar_date(match)
            except ValueError as exc:
                issues.append(f"{location} {match[0]!r} 날짜 오류 ({exc})")
                continue
            expected = _WEEKDAYS[calendar_date.weekday()]
            if (match["short"] or match["long"]) != expected:
                issues.append(f"{location} {match[0]!r}의 요일은 {expected}요일이다")

    if count < _MIN_WEEKDAY_PAIRS:
        issues.append(f"날짜·요일 쌍 {count}개를 찾았다. 최소 {_MIN_WEEKDAY_PAIRS}개가 필요하다")
    assert not issues, "\n".join(issues)


def test_live_p508_decision_deadline():
    issues = []
    for path in _documents():
        matches = list(_matches(path, _DATE_MIDNIGHT))
        minimum = _MIN_DEADLINES.get(path, 0)
        if len(matches) < minimum:
            issues.append(f"handoff/{path.name}에서 결정 시각을 {minimum}개 이상 확인해야 한다")
        for location, match in matches:
            if (
                int(match["year"] or 2026),
                int(match["month"]),
                int(match["day"]),
                match["clock"],
                match["zone"],
            ) not in {
                (2026, 12, 7, "24:00", None),
                (2026, 12, 7, "24:00", "KST"),
                (2026, 12, 7, "24:00", "Asia/Seoul"),
            }:
                issues.append(f"{location} {match[0]!r}의 결정 시각은 12/7 24:00 KST여야 한다")

    assert not issues, "\n".join(issues)
