#!/usr/bin/env python3
"""하네스 감사 내보내기 JSON을 열람용 HTML로 변환한다."""

import argparse
import json
import sys
from html import escape
from pathlib import Path

COLUMNS = {
    "n": int,
    "node": str,
    "seq": int,
    "actor": str,
    "op": str,
    "decision": str,
    "reason": str,
    "hash8": str,
    "peer8": (str, type(None)),
}


def field(mapping, name, expected):
    if not isinstance(mapping, dict) or name not in mapping:
        raise ValueError(f"{name} 필드가 없다.")
    value = mapping[name]
    types = expected if isinstance(expected, tuple) else (expected,)
    if type(value) not in types:
        raise ValueError(f"{name} 필드의 형식이 올바르지 않다.")
    return value


def cell(value):
    return escape("—" if value is None else str(value))


def render(export):
    field(export, "seed", int)
    field(export, "state", dict)
    audit = field(export, "audit", dict)
    rows = field(audit, "rows", list)
    summary = field(audit, "summary", dict)
    verdict = "ok" if field(summary, "ok", bool) else "fail"
    links = field(summary, "links", int)
    count = field(summary, "rows", int)
    nodes = field(summary, "nodes", dict)

    if any(not isinstance(root, str) for root in nodes.values()):
        raise ValueError("노드별 감사 루트의 형식이 올바르지 않다.")
    roots = "\n".join(
        f"<li>{cell(name)} <code>{cell(root[:16])}</code></li>"
        for name, root in sorted(nodes.items())
    )
    node_block = f"<ul>\n{roots}\n</ul>" if roots else "<p>노드 루트가 없다.</p>"
    headings = "".join(f'<th scope="col">{cell(name)}</th>' for name in COLUMNS)
    body = "\n".join(
        "<tr>" + "".join(
            f"<td>{cell(field(row, name, expected))}</td>"
            for name, expected in COLUMNS.items()
        ) + "</tr>"
        for row in rows
    ) or f'<tr><td colspan="{len(COLUMNS)}">기록이 없다.</td></tr>'

    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>하네스 감사 보고서</title>
<style>
body {{ font: 1rem/1.5 system-ui, sans-serif; margin: 2rem; color: #182230; }}
dt {{ font-weight: bold; }}
dd {{ margin: 0 0 .5rem; }}
.table-wrap {{ overflow-x: auto; }}
table {{ border-collapse: collapse; width: 100%; }}
caption {{ text-align: left; font-weight: bold; }}
th, td {{ border-bottom: 1px solid #c7ced8; padding: .4rem .6rem; text-align: left; }}
th {{ background: #e9eef5; }}
</style>
</head>
<body>
<h1>하네스 감사 보고서</h1>
<dl>
<dt>체인 검증</dt><dd>{cell(verdict)}</dd>
<dt>교차 연결</dt><dd>{cell(links)}</dd>
<dt>행 수</dt><dd>{cell(count)}</dd>
</dl>
<h2>노드별 감사 루트</h2>
{node_block}
<div class="table-wrap" tabindex="0" role="region" aria-label="감사 기록 표">
<table>
<caption>감사 기록</caption>
<thead><tr>{headings}</tr></thead>
<tbody>
{body}
</tbody>
</table>
</div>
</body>
</html>
"""


def reject_constant(_value):
    raise ValueError("JSON에 허용되지 않는 숫자 상수가 있다.")


def error(reason, action):
    print(reason, action, sep="\n", file=sys.stderr)
    return 2


class ReportArgumentParser(argparse.ArgumentParser):
    def format_help(self):
        return super().format_help().replace("usage:", "Usage:", 1)


def main():
    parser = ReportArgumentParser(usage="%(prog)s --in EXPORT.json --out REPORT.html")
    parser.add_argument("--in", dest="source", required=True, type=Path, metavar="EXPORT.json")
    parser.add_argument("--out", required=True, type=Path, metavar="REPORT.html")
    args = parser.parse_args()
    input_action = "/plaza/api/export에서 받은 UTF-8 JSON 파일을 지정한다."
    try:
        payload = json.loads(args.source.read_text(encoding="utf-8"), parse_constant=reject_constant)
        data = render(payload).encode("utf-8")
    except OSError:
        return error("입력 파일을 읽을 수 없다.", input_action)
    except UnicodeError:
        return error("입력에 잘못된 유니코드가 있다.", input_action)
    except json.JSONDecodeError as exc:
        return error(f"JSON {exc.lineno}행 {exc.colno}열의 구문이 올바르지 않다.", input_action)
    except RecursionError:
        return error("JSON의 중첩이 너무 깊다.", input_action)
    except ValueError as exc:
        return error(str(exc), input_action)

    try:
        with args.out.open("xb") as output:
            output.write(data)
    except FileExistsError:
        return error("출력 파일이 이미 있다.", "새 출력 파일을 지정한다.")
    except OSError:
        return error("출력 파일을 쓸 수 없다.", "쓰기가 가능한 경로를 지정한다.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
