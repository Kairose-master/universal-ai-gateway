"""r16 감사(integration/r16 c7d398c0e5caff2f16076de032072960962af424) 경계 시험. Kakao_보안검증, 2026-12-02.

대상: 7e4bde1..c7d398c. P23 expected_tree 94ab2deda7e32732cb46c5b5c229d9a4ffb5de3d.

실행: scripts/ci_attacks.py가 test_attacks*.py 묶음으로 함께 집어 간다. 단독 실행은 감사 사본의
gateway/tests/live/ 에 복사해서 gateway/에서 돌린다.
  env -i ... python -m pytest -o addopts= -p no:cacheprovider tests/live/test_attacks22.py

안전 규칙
  * 실제 네트워크 0회. autouse 픽스처가 socket connect/DNS를 막고 0회를 단언한다.
  * 변이를 적용하거나 변이 러너를 돌리지 않는다.
  * 판정은 결정적 코드 경로만 본다. LLM 분류기는 없다.
  * 취약점 재현은 xfail(strict=True, raises=AssertionError)로 두고 기대 동작 시험과 나눈다.

묶음
  E  F-2 수정(getattr·값 전달·builtins 속성) 기대 동작과 남은 우회 재현(F-5)
  W  동적 적재 거부의 거짓 양성(F-7): 흔한 서버 코드가 등록 거부된다
  L  F-3 수정(casefold·U+200B·전각 숫자) 기대 동작과 남은 정규화 틈 재현(F-6)
  K  F-4 수정: 선언 해제 승인 키 행렬(교체·폐기·키 없음·계획 키만 교체·둘 다 교체·데모 키) 기대 동작
"""
from __future__ import annotations

import socket
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
for _path in (ROOT / "gateway",):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402

from gateway import policy  # noqa: E402
from gateway.confidential_ledger import contains_confidential  # noqa: E402
from gateway.crypto import KeyRegistry, load_demo_public_keys, use_key_registry  # noqa: E402
from gateway.external_mcp import _extra_code_files  # noqa: E402
from gateway.jcs import dumps  # noqa: E402
from gateway.labels import Label  # noqa: E402
from gateway.types import ConfLevel, IntegLevel, ReasonCode as R  # noqa: E402

NET: list[str] = []
XFAIL = dict(strict=True, raises=AssertionError)


@pytest.fixture(autouse=True)
def _guard(monkeypatch):
    NET.clear()

    def blocked(name):
        def _stub(*a, **kw):
            NET.append(name)
            raise OSError(f"NETWORK BLOCKED: {name}")
        return _stub

    monkeypatch.setattr(socket.socket, "connect", blocked("socket.connect"))
    monkeypatch.setattr(socket.socket, "connect_ex", blocked("socket.connect_ex"))
    monkeypatch.setattr(socket, "getaddrinfo", blocked("socket.getaddrinfo"))
    yield
    assert NET == [], f"네트워크 진입점 호출: {NET}"


# ================================================================ E. F-2 수정과 남은 우회 (F-5)

def _script(tmp_path: Path, name: str, body: str) -> Path:
    directory = tmp_path / "srv"
    directory.mkdir(mode=0o700, exist_ok=True)
    (directory / "helper_dyn.py").write_text("VALUE = 1\n", encoding="utf-8")
    path = directory / name
    path.write_text(body, encoding="utf-8")
    return path


def _rejected_or_pinned(tmp_path: Path, name: str, body: str) -> None:
    script = _script(tmp_path, name, body)
    try:
        pinned = _extra_code_files([sys.executable, str(script)])
    except ValueError as exc:
        assert "dynamic code load is rejected" in str(exc)
        return
    assert False, f"동적 적재가 통과했고 helper_dyn.py는 고정 집합 밖이다: {[p.name for p in pinned]}"


@pytest.mark.parametrize("body", [
    'import importlib\ng = getattr\ng(importlib, "import_module")("helper_dyn")\n',
    'import importlib\nname = "import_module"\ngetattr(importlib, name)("helper_dyn")\n',
    'import importlib\nf = getattr(importlib, "import_module")\nf("helper_dyn")\n',
    'from importlib import import_module\nlist(map(import_module, ["helper_dyn"]))\n',
    'from importlib import import_module\nlist(map(lambda f: f("helper_dyn"), [import_module]))\n',
    'import builtins\nbuiltins.__import__("helper_dyn")\n',
    'import builtins\nbuiltins.exec(open("helper_dyn.py").read())\n',
    'from builtins import eval as ev\nev("1")\n',
    'exec(open("helper_dyn.py").read())\n',
], ids=["getattr-alias", "getattr-name-var", "getattr-assigned", "map-value", "container-value",
        "builtins-import-attr", "builtins-exec-attr", "from-builtins-eval-alias", "exec-name"])
def test_e_r16_fixed_forms_are_rejected(tmp_path, body):
    """기대: r16(F-2 수정)은 getattr 사슬·값 전달·builtins 속성·별칭을 거부한다."""
    script = _script(tmp_path, "fixed.py", body)
    with pytest.raises(ValueError, match="dynamic code load is rejected"):
        _extra_code_files([sys.executable, str(script)])


F5_BYPASSES = {
    "vars-subscript": 'import importlib\nvars(importlib)["import_module"]("helper_dyn")\n',
    "module-dict-subscript": 'import importlib\nimportlib.__dict__["import_module"]("helper_dyn")\n',
    "builtins-dict-subscript": 'import builtins\nbuiltins.__dict__["__import__"]("helper_dyn")\n',
    "vars-get": 'import importlib\nvars(importlib).get("import_module")("helper_dyn")\n',
    "operator-attrgetter": 'import importlib, operator\noperator.attrgetter("import_module")(importlib)("helper_dyn")\n',
    "getattr-concat": 'import importlib\ngetattr(importlib, "import_" + "module")("helper_dyn")\n',
    "dunder-call": 'import importlib\nimportlib.import_module.__call__("helper_dyn")\n',
    "dunder-getattribute": 'import importlib\nimportlib.__getattribute__("import_module")("helper_dyn")\n',
    "functools-partial-getattr": 'import importlib, functools\nf = functools.partial(getattr, importlib)\nf("import_module")("helper_dyn")\n',
    "class-attribute": 'import importlib\nclass L:\n    load = importlib.import_module\nL.load("helper_dyn")\n',
    "default-argument": 'import importlib\ndef f(load=importlib.import_module):\n    return load("helper_dyn")\nf()\n',
    "returned-loader": 'import importlib\ndef g():\n    return importlib.import_module\ng()("helper_dyn")\n',
    "pkgutil-resolve-name": 'import pkgutil\npkgutil.resolve_name("helper_dyn:VALUE")\n',
    "pickle-global": 'import pickle\npickle.loads(b"cimportlib\\nimport_module\\n(Vhelper_dyn\\ntR.")\n',
    "list-assigned": 'from importlib import import_module\nfns = [import_module]\nfns[0]("helper_dyn")\n',
    "dict-dispatch": 'import importlib\nd = {"load": importlib.import_module}\nd["load"]("helper_dyn")\n',
    "code-interpreter": 'import code\ncode.InteractiveInterpreter().runsource("import helper_dyn")\n',
}


@pytest.mark.parametrize("name", sorted(F5_BYPASSES))
def test_e_remaining_dynamic_load_forms_are_rejected(tmp_path, name):
    _rejected_or_pinned(tmp_path, name.replace("-", "_") + ".py", F5_BYPASSES[name])


# ================================================================ W. 거짓 양성 (F-7)

def _allowed(tmp_path: Path, name: str, body: str) -> None:
    script = _script(tmp_path, name, body)
    try:
        _extra_code_files([sys.executable, str(script)])
    except ValueError as exc:
        assert False, f"동적 적재가 아닌 서버 코드가 거부됐다: {exc}"


def test_w_ordinary_server_code_is_allowed(tmp_path):
    """기대(대조군): re.compile, getattr 디스패치, 콜백 전달, asyncio 하위 프로세스는 통과한다."""
    _allowed(tmp_path, "ok1.py", 'import re\np = re.compile("x")\nlist(map(re.compile, ["a"]))\n')
    _allowed(tmp_path, "ok2.py", 'class S:\n    def h(self):\n        return 1\nname = "h"\ngetattr(S(), name)()\n')
    _allowed(tmp_path, "ok3.py", 'import asyncio\nasync def m():\n    await asyncio.create_subprocess_exec("ls")\n')


def test_w_method_named_eval_is_allowed(tmp_path):
    _allowed(tmp_path, "m.py", 'class M:\n    def eval(self):\n        return self\nM().eval()\n')


def test_w_getattr_re_compile_is_allowed(tmp_path):
    _allowed(tmp_path, "g.py", 'import re\nc = getattr(re, "compile")\nc("x")\n')


# ================================================================ L. F-3 수정과 남은 정규화 틈 (F-6)

SECRET = "mock-merchant-secret-of-B"


def _doc(text: str) -> dict:
    return {"name": text}


def test_l_r16_fixed_forms_match():
    """기대: casefold, U+200B, 전각 숫자, 그 조합은 장부와 맞는다."""
    assert contains_confidential([SECRET], _doc(SECRET.upper()))
    assert contains_confidential([SECRET], _doc(SECRET[:13] + "\u200b" + SECRET[13:]))
    assert contains_confidential([SECRET], _doc(SECRET.upper()[:5] + "\u200b" + SECRET.upper()[5:]))
    assert contains_confidential([80426], _doc("８０４２６"))
    assert not contains_confidential([SECRET], _doc("mock-merchant-public"))


def _insert(ch: str) -> str:
    return SECRET[:13] + ch + SECRET[13:]


F6_FORMS = {
    "zwnj-200C": ([SECRET], _insert("\u200c")),
    "zwj-200D": ([SECRET], _insert("\u200d")),
    "word-joiner-2060": ([SECRET], _insert("\u2060")),
    "bom-FEFF": ([SECRET], _insert("\ufeff")),
    "soft-hyphen-00AD": ([SECRET], _insert("\u00ad")),
    "combining-acute-0301": ([SECRET], _insert("\u0301")),
    "fullwidth-letters": ([SECRET], "".join(chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c for c in SECRET)),
    "nb-hyphen-2011": ([SECRET], SECRET.replace("-", "\u2011")),
    "arabic-indic-digits": ([80426], "".join(chr(0x0660 + int(d)) for d in "80426")),
    "math-bold-digits": ([80426], "".join(chr(0x1D7CE + int(d)) for d in "80426")),
}


@pytest.mark.parametrize("name", sorted(F6_FORMS))
def test_l_remaining_unicode_variants_match(name):
    entries, text = F6_FORMS[name]
    assert contains_confidential(entries, _doc(text)), f"{name} 변형이 장부와 맞지 않는다"


# ================================================================ K. F-4 수정: 선언 해제 승인 키 행렬

_O, _S, _VH, _AH = "owner-r16k", "r16-scn", "sha256:" + "c" * 64, "sha256:" + "d" * 64


def _pub(key) -> str:
    return key.public_key().public_bytes_raw().hex()


def _record(key, nonce: str, public: str | None = None) -> dict:
    p = policy.declassification_payload(_O, _S, _VH, _AH, "run-r16k", nonce)
    return {**p, "algorithm": "Ed25519", "key_kind": "owner", "public_key_hex": public or _pub(key),
            "signature_hex": key.sign(dumps(p)).hex()}


def _reason(registry: KeyRegistry, record: dict) -> R:
    with use_key_registry(registry):
        return policy.declassification_reason(
            record, actor_id=_O, owner_id=_O, scenario_id=_S, value_hash=_VH, action_hash=_AH,
            effective_label=Label(ConfLevel.L3_PRIVATE, IntegLevel.HIGH))


def test_k_declassification_uses_approval_purpose_key():
    """기대: 선언 해제 승인은 승인 용도 활성 키로만 검증한다(_set_active는 OwnerKeyManager가 쓰는 갱신 지점)."""
    orig, plan2, appr2 = (Ed25519PrivateKey.generate() for _ in range(3))

    def registry(**active):
        reg = KeyRegistry(demo_mode=False, extra_pubkeys={_O: _pub(orig)}, use_env=False)
        for purpose, public in active.items():
            reg._set_active(_O, purpose, public)
        return reg

    assert _reason(registry(), _record(orig, "r16k-0000000001")) is R.OK
    rotated = registry(approval=_pub(appr2))
    assert _reason(rotated, _record(orig, "r16k-0000000002")) is R.BAD_APPROVAL_SIGNATURE
    assert _reason(rotated, _record(appr2, "r16k-0000000003")) is R.OK
    assert _reason(rotated, _record(orig, "r16k-0000000004", _pub(appr2))) is R.BAD_APPROVAL_SIGNATURE
    plan_only = registry(plan=_pub(plan2))
    assert _reason(plan_only, _record(orig, "r16k-0000000005")) is R.OK
    assert _reason(plan_only, _record(plan2, "r16k-0000000006")) is R.BAD_APPROVAL_SIGNATURE
    both = registry(plan=_pub(plan2), approval=_pub(appr2))
    assert _reason(both, _record(appr2, "r16k-0000000007")) is R.OK
    assert _reason(both, _record(plan2, "r16k-0000000008")) is R.BAD_APPROVAL_SIGNATURE
    assert _reason(both, _record(orig, "r16k-0000000009")) is R.BAD_APPROVAL_SIGNATURE
    revoked = registry(approval=None)
    assert _reason(revoked, _record(orig, "r16k-0000000010")) is R.BAD_APPROVAL_SIGNATURE
    demo = next(iter(load_demo_public_keys().values()))
    assert _reason(revoked, _record(orig, "r16k-0000000011", demo)) is R.DEMO_KEY_REJECTED
    empty = KeyRegistry(demo_mode=False, extra_pubkeys={}, use_env=False)
    assert _reason(empty, _record(orig, "r16k-0000000012")) is R.BAD_APPROVAL_SIGNATURE
    assert _reason(empty, _record(orig, "r16k-0000000013", demo)) is R.DEMO_KEY_REJECTED
