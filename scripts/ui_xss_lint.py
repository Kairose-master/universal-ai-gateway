#!/usr/bin/env python3
"""화면의 문자열 삽입 구문을 찾아 파일별 허용 목록과 대조한다."""

import argparse
import bisect
import json
import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SURFACES = (
    "web/chat/static", "web/harness/static", "web/mesh/static",
    "web/x402view", "web/status",
)
PATTERNS = (
    "innerHTML", "outerHTML", "insertAdjacentHTML", "document.write",
    "setAttribute(on…)", "setAttribute(동적 이름)", "href", "src", "eval",
    "new Function", "setTimeout(문자열)",
)
TOKENS = re.compile(
    r"(?P<comment>//[^\n]*|/\*[\s\S]*?(?:\*/|\Z))"
    r"""|(?P<string>"(?:\\[\s\S]|[^"\\])*"|'(?:\\[\s\S]|[^'\\])*'|`(?:\\[\s\S]|[^`\\])*`)"""
    r"|(?P<word>[\w$]+)|(?P<operator>\?\.|\+\+|--|\+=|=>|===|==|[?&|]{2}=|[^\s])"
)
ASSIGN = {"=", "+=", "??=", "||=", "&&="}
URL_ATTRS = {"href", "src"}

REGEX_LITERAL = re.compile(r"/(?:\\[^\n]|\[(?:\\[^\n]|[^\]\\\n])*\]|[^/\[\\\n])+/[a-z]*")
REGEX_PREFIX = {"", "(", "[", "{", ",", ";", ":", "=", "=>", "?", "!", "&&", "||", "return"}


def js_tokens(source):
    previous = ""
    position = 0
    while match := TOKENS.search(source, position):
        position = match.end()
        if match.lastgroup == "comment":
            continue
        if match[0] == "/" and previous in REGEX_PREFIX:
            literal = REGEX_LITERAL.match(source, match.start())
            if literal:
                match = literal
                position = match.end()
        previous = match[0]
        yield match


def unquote(token):
    if token and token[0] in "\"'`" and token[-1] == token[0]:
        return token[1:-1]
    return None


def js_findings(source, start_line=1):
    """구문 시작 줄을 유지하며 주석과 문자열 내부의 API 이름을 건너뛴다."""
    tokens = list(js_tokens(source))
    values = [match[0] for match in tokens]
    lines = source.splitlines()
    newlines = [match.start() for match in re.finditer("\n", source)]

    def at(index):
        return values[index] if 0 <= index < len(values) else ""

    for index, token in enumerate(tokens):
        name = token[0]
        start = index
        following = index + 1
        if at(index - 1) == "[" and at(following) == "]":
            name = unquote(name)
            start -= 1
            following += 1
        if at(following) == "?.":
            following += 1
        after = at(following)
        before = at(start - 1)
        member = at(index - 1) in {".", "?."} or (
            start < index and bool(re.fullmatch(r"[\w$]+|[)\]]|\?\.", before))
        )
        pattern = None
        if member and name in {"innerHTML", "outerHTML", *URL_ATTRS} and after in ASSIGN:
            pattern = name
        elif member and name == "insertAdjacentHTML" and after == "(":
            pattern = name
        elif name in {"write", "writeln"} and after == "(" and member:
            receiver = start - 2 if start == index or before == "?." else start - 1
            if at(receiver) == "document":
                pattern = "document.write"
        elif member and name == "setAttribute" and after == "(":
            attribute = unquote(at(following + 1))
            if attribute is None or "${" in attribute or at(following + 2) != ",":
                pattern = "setAttribute(동적 이름)"
            elif attribute.lower().startswith("on"):
                pattern = "setAttribute(on…)"
            elif attribute.lower() in URL_ATTRS:
                pattern = attribute.lower()
        elif name == "eval" and after == "(":
            pattern = name
        elif name == "Function" and before == "new" and after == "(":
            pattern = "new Function"
        elif name == "setTimeout" and after == "(":
            first_arg = following + 1
            while at(first_arg) == "(":
                first_arg += 1
            if unquote(at(first_arg)) is not None or (
                at(first_arg) == "String" and at(first_arg + 1) == "("
            ):
                pattern = "setTimeout(문자열)"

        if pattern:
            offset = bisect.bisect_left(newlines, token.start())
            end = bisect.bisect_left(newlines, tokens[following].start())
            code = "\n".join(lines[offset:end + 1]).strip()
            yield start_line + offset, pattern, code


class HTMLFindings(HTMLParser):
    """인라인 스크립트와 HTML 속성의 위치를 유지한다."""

    def __init__(self):
        super().__init__()
        self.in_script = False
        self.findings = []

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        if tag == "script":
            kind = (attrs_dict.get("type") or "").strip().lower()
            self.in_script = kind in {
                "", "module", "text/javascript", "application/javascript",
                "text/ecmascript", "application/ecmascript",
            }
        for name, value in attrs:
            if value is None:
                continue
            pattern = None
            if name.startswith("on"):
                pattern = "setAttribute(on…)"
            elif name in URL_ATTRS and (
                re.search(r"\$\{|\{\{|<%|\{%|^javascript:", value.strip(), re.I)
            ):
                pattern = name
            if pattern:
                self.findings.append((self.getpos()[0], pattern, self.get_starttag_text()))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_script = False

    def handle_data(self, data):
        if self.in_script:
            self.findings.extend(js_findings(data, self.getpos()[0]))


def load_allowlist(path):
    entries = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(entries, list):
        raise ValueError("허용 목록은 JSON 배열이어야 한다.")
    allowed = {}
    for entry in entries:
        fields = ("file", "pattern", "code", "reason")
        if not isinstance(entry, dict) or not all(
            isinstance(entry.get(field), str) and entry[field].strip() for field in fields
        ):
            raise ValueError("허용 항목에는 파일, 패턴, 코드, 사유가 필요하다.")
        key = (entry["file"], entry["pattern"], entry["code"])
        if key in allowed or entry["pattern"] not in PATTERNS:
            raise ValueError(f"중복되거나 알 수 없는 허용 항목 {key[:2]}")
        allowed[key] = entry["reason"]
    return allowed


def scan(root, allowed):
    files = sorted(
        path for surface in SURFACES for path in (root / surface).rglob("*")
        if path.is_file() and path.suffix in {".js", ".html"}
    )
    if not files:
        raise ValueError("점검할 화면 파일을 찾지 못했다.")
    unused = dict(allowed)
    results = []
    for path in files:
        file = path.relative_to(root).as_posix()
        source = path.read_text(encoding="utf-8")
        if path.suffix == ".html":
            parser = HTMLFindings()
            parser.feed(source)
            parser.close()
            findings = parser.findings
        else:
            findings = js_findings(source)
        for line, pattern, code in findings:
            reason = unused.pop((file, pattern, code), None)
            results.append(dict(
                status="ALLOW" if reason else "FAIL", file=file, line=line,
                pattern=pattern, code=code, reason=reason or "허용 목록에 없는 구문",
            ))
    for (file, pattern, code), reason in unused.items():
        results.append(dict(
            status="WARN", file=file, line=None, pattern=pattern, code=code,
            reason=f"허용 구문이 사라졌다. 기존 사유는 {reason}",
        ))
    return sorted(results, key=lambda row: (
        row["file"], row["line"] or 0, row["pattern"], row["code"],
    ))


def cell(value):
    return str(value).replace("|", r"\|").replace("\n", " ")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--root", type=Path, default=ROOT, help="점검할 저장소 경로")
    parser.add_argument("--allow", type=Path, help="허용 목록 경로")
    parser.add_argument("--json", action="store_true", help="JSON으로 출력한다.")
    parser.add_argument("--list", action="store_true", help="검출 패턴을 출력한다.")
    args = parser.parse_args(argv)
    if args.list:
        if args.json:
            print(json.dumps(list(PATTERNS), ensure_ascii=False, indent=2))
        else:
            print("| 검출 패턴 |\n| --- |")
            for pattern in PATTERNS:
                print(f"| {pattern} |")
        return 0
    try:
        allowed = load_allowlist(args.allow or args.root / "scripts/ui_xss_allow.json")
        results = scan(args.root, allowed)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        print("| 판정 | 파일 | 줄 | 패턴 | 사유 |\n| --- | --- | --- | --- | --- |")
        for row in results:
            values = (row["status"], row["file"], row["line"] or "-", row["pattern"], row["reason"])
            print("| " + " | ".join(map(cell, values)) + " |")
    return int(any(row["status"] == "FAIL" for row in results))


if __name__ == "__main__":
    raise SystemExit(main())
