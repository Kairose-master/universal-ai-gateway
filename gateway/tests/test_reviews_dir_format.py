"""S1-P19, S2-P15, S3-P16, SEC-S16-P02, LIVE-P13.

contract.md 7절의 결정성(S1-P19, S2-P15, S3-P16)과 security/properties.md의
SEC-S16-P02, 기존 시험 LIVE-P13은 측정한 커밋을 머리말에 고정할 때 다시 확인한다.
gateway/docs/reviews 각 문서의 첫 20줄은 대상 커밋 SHA 또는 기준 표기를 적는다.
그 줄의 git 객체 식별자는 git cat-file -e로 인용이 지정한 저장소에서 확인한다.
"""

import os
import re
import subprocess
from pathlib import Path

import pytest

from ._history import skip_if_history_absent

ROOT = Path(__file__).resolve().parents[2]
REVIEWS = ROOT / "gateway/docs/reviews"
HEADER_LINES = 20
# 원본 저장소 사본은 제출 저장소 루트의 부모 디렉터리에 둔다.
# KAKAO_SHARED_CHECKOUTS가 있으면 그 경로를 쓴다.
SHARED_CHECKOUTS = Path(os.environ.get("KAKAO_SHARED_CHECKOUTS") or ROOT.parent)
# 이 저장소의 git 객체 식별자는 SHA-1이다. 자리는 7자 이상 40자 이하다.
# 64자 내용 해시는 기준 표기로 두고 cat-file 조회에서 뺀다.
GIT_SHA = re.compile(r"(?<![0-9a-fA-F])([0-9a-fA-F]{7,40})(?![0-9a-fA-F])")
SOURCE_PREFIX = "원본 저장소 SHA"
SOURCE_CITATION = re.compile(
    rf"{SOURCE_PREFIX} \((?P<repository>[^,()]+), (?P<kind>commit|tree)\): "
    r"(?P<sha>[0-9a-fA-F]{7,40})(?![0-9a-fA-F])"
)
SOURCE_REPOSITORY = re.compile(r"gateway|[a-zA-Z0-9][a-zA-Z0-9_-]*-readonly")
# q385에서 조사한 로컬 사본 전체에서 조회에 실패한 머리말 SHA만 xfail로 둔다.
KNOWN_MISSING = {
    ("gateway/docs/reviews/code-review-2.md", 4, "e81b7e2e888ec4824e12ce8298618e46862a8021"),
    ("gateway/docs/reviews/code-review-2.md", 9, "e81b7e2e888ec4824e12ce8298618e46862a8021"),
    ("gateway/docs/reviews/code-review-2.md", 11, "c572c4657539373565932422432df97fe6352d72"),
    ("gateway/docs/reviews/code-review-2.md", 13, "e81b7e2"),
    ("gateway/docs/reviews/code-review-2.md", 13, "e81b7e2e"),
    ("gateway/docs/reviews/review-1.md", 3, "287e765"),
    ("gateway/docs/reviews/review-1.md", 8, "287e765"),
    ("gateway/docs/reviews/review-1.md", 14, "287e765"),
    ("gateway/docs/reviews/review-2.md", 4, "2b0a460"),
    ("gateway/docs/reviews/review-2.md", 4, "0982fb5"),
    ("gateway/docs/reviews/review-2.md", 4, "90749e7"),
    ("gateway/docs/reviews/review-2.md", 4, "a277d50"),
    ("gateway/docs/reviews/review-2.md", 4, "d4a9a7e"),
    ("gateway/docs/reviews/review-2.md", 4, "85c3fd6"),
    ("gateway/docs/reviews/review-2.md", 4, "324c17e"),
    ("gateway/docs/reviews/review-2.md", 4, "8809a95"),
    ("gateway/docs/reviews/review-2.md", 4, "1a5c7db"),
    ("gateway/docs/reviews/review-2.md", 4, "79f17ae"),
    ("gateway/docs/reviews/review-2.md", 4, "2260a85"),
    ("gateway/docs/reviews/review-2.md", 4, "1d666c5"),
    ("gateway/docs/reviews/review-2.md", 5, "8d37a97"),
    ("gateway/docs/reviews/review-2.md", 5, "b1aeaa2"),
    ("gateway/docs/reviews/review-2.md", 5, "3eb0777"),
    ("gateway/docs/reviews/review-2.md", 5, "7651dff"),
    ("gateway/docs/reviews/review-2.md", 10, "2b0a460"),
    ("gateway/docs/reviews/review-3.md", 4, "e81b7e2"),
    ("gateway/docs/reviews/review-3.md", 7, "e81b7e2"),
    ("gateway/docs/reviews/review-3.md", 8, "c572c46"),
    ("gateway/docs/reviews/review-3.md", 12, "c572c46"),
}


def _header(path):
    return path.read_text(encoding="utf-8").splitlines()[:HEADER_LINES]


def _anchored(lines):
    text = "\n".join(lines)
    return "기준" in text or GIT_SHA.search(text) is not None


def _line_mentions(line):
    citations = list(SOURCE_CITATION.finditer(line))
    plain_line = SOURCE_CITATION.sub(" ", line)
    mentions = dict.fromkeys((match.group(1).lower(), None, None) for match in GIT_SHA.finditer(plain_line))
    for citation in citations:
        mentions[(citation["sha"].lower(), citation["repository"], citation["kind"])] = None
    return mentions


def _mentions(path):
    for number, line in enumerate(_header(path), 1):
        for sha, repository, kind in _line_mentions(line):
            yield number, sha, repository, kind


def _git(repository, *args):
    return subprocess.run(
        ["git", "-C", str(repository), *args],
        check=False,
        capture_output=True,
        text=True,
        timeout=10,
        env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": ""},
    )


class SourceCheckoutMissing(AssertionError):
    """인용한 원본 저장소 사본 디렉터리가 이 환경에 없다.

    AssertionError를 상속하므로 기본은 실패다. 머리말 SHA 조회 시험 두 곳만 이 예외를 skip으로 바꾼다.
    """


def _source_checkout(name):
    assert SOURCE_REPOSITORY.fullmatch(name), f"허용 범위 밖의 원본 저장소 이름: {name}"
    checkout = SHARED_CHECKOUTS / name
    # 디렉터리가 아예 없을 때만 구분한다. 끊긴 심볼릭 링크와 .git 없는 디렉터리는 아래 검사에서 실패한다.
    if not checkout.exists() and not checkout.is_symlink():
        raise SourceCheckoutMissing(f"원본 저장소 사본 없음으로 조회 실패: {checkout}")
    assert checkout.resolve(strict=True) == checkout, f"원본 저장소 경로 별칭: {checkout}"
    metadata = checkout / ".git"
    assert metadata.exists(), f"원본 저장소 .git 경로 누락: {checkout}"
    assert metadata.resolve() == metadata, f"원본 저장소 .git 경로 별칭: {metadata}"
    common_dir = _git(checkout, "rev-parse", "--path-format=absolute", "--git-common-dir")
    assert common_dir.returncode == 0, f"원본 저장소 .git 확인 실패: {checkout}"
    git_dir = Path(common_dir.stdout.strip()).resolve(strict=True)
    assert git_dir.is_relative_to(SHARED_CHECKOUTS) and git_dir != SHARED_CHECKOUTS, (
        f"원본 저장소 .git 경로가 허용 범위를 벗어났다: {git_dir}"
    )
    return checkout


def _object_exists(sha, repository=None, kind=None):
    try:
        checkout = ROOT if repository is None else _source_checkout(repository)
        if _git(checkout, "cat-file", "-e", sha).returncode != 0:
            return False
        if kind is None:
            return True
        object_type = _git(checkout, "cat-file", "-t", sha)
        return object_type.returncode == 0 and object_type.stdout.strip() == kind
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        raise AssertionError(f"{repository or ROOT}에서 {sha} 조회 실패: {exc}") from exc


def _assert_cited_object(sha, repository, kind):
    assert _object_exists(sha, repository, kind), f"{repository or ROOT}에서 {sha} 확인 실패"


def _assert_cited_object_or_skip(sha, repository, kind):
    try:
        _assert_cited_object(sha, repository, kind)
    except SourceCheckoutMissing:
        pytest.skip(f"원본 저장소 사본 {repository} 가 이 환경에 없어 머리말 SHA {sha}를 확인하지 않는다")


def _review_files():
    return sorted(REVIEWS.glob("*.md"))


def _sha_cases():
    for path in _review_files():
        relative = path.relative_to(ROOT).as_posix()
        for number, sha, repository, kind in _mentions(path):
            marks = ()
            if repository is None and (relative, number, sha) in KNOWN_MISSING:
                marks = pytest.mark.xfail(
                    strict=True,
                    raises=AssertionError,
                    reason=(
                        f"{relative}:{number}의 {sha}를 git cat-file -e가 확인하지 못한다. "
                        f"수정 위치는 {relative}:{number}이다."
                    ),
                )
            yield pytest.param(
                relative,
                number,
                sha,
                repository,
                kind,
                id=f"{relative}:{number}:{sha}" + (f":{repository}:{kind}" if repository else ""),
                marks=marks,
            )


@pytest.mark.parametrize("relative", [path.relative_to(ROOT).as_posix() for path in _review_files()])
def test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_header_anchor(relative):
    """S1-P19, S2-P15, S3-P16, SEC-S16-P02, LIVE-P13: 첫 20줄에 대상 커밋 SHA 또는 기준 표기가 있다."""
    header = _header(ROOT / relative)
    assert _anchored(header), f"{relative} 첫 {HEADER_LINES}줄에 대상 커밋 SHA 또는 기준 표기가 필요하다"

    for number, line in enumerate(header, 1):
        assert line.count(SOURCE_PREFIX) == len(SOURCE_CITATION.findall(line)), (
            f"{relative}:{number} 원본 저장소 SHA 표기 형식 오류"
        )


@pytest.mark.parametrize(("relative", "number", "sha", "repository", "kind"), list(_sha_cases()))
def test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_review_sha_resolves(relative, number, sha, repository, kind):
    """S1-P19, S2-P15, S3-P16, SEC-S16-P02, LIVE-P13: 머리말 SHA는 git cat-file -e로 저장소에 있다."""
    line = (ROOT / relative).read_text(encoding="utf-8").splitlines()[number - 1]
    assert (sha, repository, kind) in _line_mentions(line), f"{relative}:{number}에 {sha}가 필요하다"
    if repository is None and (relative, number, sha) not in KNOWN_MISSING:
        skip_if_history_absent(sha)
    _assert_cited_object_or_skip(sha, repository, kind)


def test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_known_missing_shas_stay_cited():
    """S1-P19, S2-P15, S3-P16, SEC-S16-P02, LIVE-P13: xfail로 둔 SHA는 해당 머리말 줄에 남아 있다."""
    cited = {
        (path.relative_to(ROOT).as_posix(), number, sha)
        for path in _review_files()
        for number, sha, repository, _ in _mentions(path)
        if repository is None
    }
    assert KNOWN_MISSING <= cited


@pytest.mark.parametrize(("kind", "sha"), [("commit", "228d54e"), ("tree", "34b16e5")])
def test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_source_sha_resolves(kind, sha):
    line = f"원본 저장소 SHA (gateway, {kind}): {sha}"
    citation, = _line_mentions(line)
    assert citation == (sha, "gateway", kind)
    _assert_cited_object_or_skip(*citation)


@pytest.mark.parametrize(
    "repository",
    ["q416-missing-readonly", "../gateway", "./gateway", "/srv/checkouts/gateway", "/tmp/q416/.git"],
)
def test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_source_sha_invalid_path_fails(repository):
    line = f"원본 저장소 SHA ({repository}, commit): 228d54e"
    citation, = _line_mentions(line)
    with pytest.raises(AssertionError, match="원본 저장소 이름|조회 실패"):
        _assert_cited_object(*citation)


@pytest.mark.parametrize("failure", ["missing_git", "alias", "permission_error", "missing_object", "wrong_kind"])
def test_s1_p19_s2_p15_s3_p16_sec_s16_p02_live_p13_source_sha_unavailable_fails(failure, tmp_path, monkeypatch):
    monkeypatch.setitem(globals(), "SHARED_CHECKOUTS", tmp_path)
    checkout = tmp_path / "gateway"
    checkout.mkdir()
    metadata = checkout / ".git"
    if failure == "alias":
        metadata.symlink_to(ROOT / ".git", target_is_directory=True)
    elif failure != "missing_git":
        metadata.mkdir()

    def git(repository, *args):
        assert repository == checkout
        if failure == "permission_error":
            raise PermissionError(checkout)
        if args[0] == "rev-parse":
            return subprocess.CompletedProcess(args, 0, stdout=str(metadata))
        if args[:2] == ("cat-file", "-e"):
            return subprocess.CompletedProcess(args, int(failure == "missing_object"))
        assert args[:2] == ("cat-file", "-t")
        return subprocess.CompletedProcess(args, 0, stdout="tree\n")

    expected = {
        "missing_git": r"원본 저장소 \.git 경로 누락",
        "alias": r"원본 저장소 \.git 경로 별칭",
        "permission_error": "조회 실패",
        "missing_object": "확인 실패",
        "wrong_kind": "확인 실패",
    }
    monkeypatch.setitem(globals(), "_git", git)
    citation, = _line_mentions("원본 저장소 SHA (gateway, commit): 228d54e")
    with pytest.raises(AssertionError, match=expected[failure]):
        _assert_cited_object(*citation)
