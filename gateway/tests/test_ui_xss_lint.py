"""(속성 ID 없음) LIVE-P644에 연결된 화면 정적 점검 시험이다."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/ui_xss_lint.py"
SURFACE = Path("web/chat/static")


def run_lint(root, *args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root), *args],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )


def fixture(root, source, allow=(), name="screen.js"):
    path = root / SURFACE / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")
    allow_path = root / "scripts/ui_xss_allow.json"
    allow_path.parent.mkdir(exist_ok=True)
    allow_path.write_text(json.dumps(list(allow)), encoding="utf-8")
    return path


def test_live_p644_detects_patterns(tmp_path):
    source = [
        ("node.innerHTML = value;", "innerHTML"),
        ("node['outerHTML'] += value;", "outerHTML"),
        ("node.insertAdjacentHTML('beforeend', value);", "insertAdjacentHTML"),
        ("document.write(value);", "document.write"),
        ("document['writeln'](value);", "document.write"),
        ('node.setAttribute("onfocus", value);', "setAttribute(on…)"),
        ("node.setAttribute(name, value);", "setAttribute(동적 이름)"),
        ("link.href = value;", "href"),
        ('node.setAttribute("href", value);', "href"),
        ('image["src"] = value;', "src"),
        ("window.eval(value);", "eval"),
        ("new Function(value);", "new Function"),
        ('window.setTimeout("callback()", 10);', "setTimeout(문자열)"),
        ('setTimeout(`callback()`, 10);', "setTimeout(문자열)"),
        ("node?.insertAdjacentHTML?.\n('beforeend', value);", "insertAdjacentHTML"),
    ]
    fixture(tmp_path, "\n".join(code for code, _ in source))
    result = run_lint(tmp_path, "--json")
    assert result.returncode == 1, result.stderr
    assert result.stdout == run_lint(tmp_path, "--json").stdout
    expected = []
    line = 1
    for code, pattern in source:
        expected.append((line, pattern, "FAIL"))
        line += code.count("\n") + 1
    assert [(row["line"], row["pattern"], row["status"]) for row in json.loads(result.stdout)] == expected


def test_live_p644_allowlist_and_stale_entry(tmp_path):
    code = 'node.innerHTML = "<p>고정</p>";'
    entry = dict(
        file=(SURFACE / "screen.js").as_posix(), pattern="innerHTML",
        code=code, reason="고정 문구를 넣는다.",
    )
    path = fixture(tmp_path, "\n\n" + code, [entry])
    result = run_lint(tmp_path, "--json")
    assert result.returncode == 0
    assert [(row["status"], row["line"]) for row in json.loads(result.stdout)] == [("ALLOW", 3)]
    path.write_text(f"{code}\n{code}\nnode.innerHTML = value;", encoding="utf-8")
    result = run_lint(tmp_path, "--json")
    assert result.returncode == 1
    assert [row["status"] for row in json.loads(result.stdout)] == ["ALLOW", "FAIL", "FAIL"]
    path.write_text("node.textContent = value;", encoding="utf-8")
    result = run_lint(tmp_path)
    assert result.returncode == 0
    assert "| 판정 | 파일 | 줄 | 패턴 | 사유 |" in result.stdout
    assert "| WARN |" in result.stdout


def test_live_p644_ignores_comments_and_text(tmp_path):
    fixture(tmp_path, """// node.innerHTML = value;
    /* document.write(value);
    eval(value); */
    const slash = /'/g;
    const label = "node.outerHTML = value; https://example.invalid";
    node.textContent = label;
    setTimeout(callback, 10);
    setTimeout(() => show(label), 10);
    """)
    result = run_lint(tmp_path, "--json")
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == []


def test_live_p644_html_locations(tmp_path):
    fixture(tmp_path, """<!-- <script>eval(value);</script> -->
<a href="/help">도움말</a>
<img src="${image}">
<script type="application/json">{"message": "eval(value)"}</script>
<script>
  // eval(value);
  node.innerHTML = value;
</script>
<button onfocus="show()">표시</button>
""", name="screen.html")
    result = run_lint(tmp_path, "--json")
    assert result.returncode == 1
    assert [(row["line"], row["pattern"]) for row in json.loads(result.stdout)] == [
        (3, "src"), (7, "innerHTML"), (9, "setAttribute(on…)"),
    ]


def test_live_p644_list_and_usage(tmp_path):
    result = run_lint(tmp_path, "--list", "--json")
    assert result.returncode == 0
    assert len(set(json.loads(result.stdout))) == 11
    assert run_lint(tmp_path, "--unknown").returncode == 2
    assert run_lint(tmp_path, "--js").returncode == 2
