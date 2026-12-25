"""서명된 메모리 청크 저장소. 계약 4.1·5.2.

- 청크 상태: ACTIVE → QUARANTINED → REVOKED. `derived_from` 계보로 철회가 전파된다.
- 라벨은 저장소가 정한다. 출처 EXTERNAL은 항상 integ=LOW. 오너 서명이 없거나
  검증에 실패한 OWNER 청크도 LOW로 저장한다. 본문·요청에 적힌 라벨 주장은 무시한다.
- 격리 근거는 출처 라벨(EXTERNAL/LOW)뿐이다. 지시문 패턴 탐지기(`detector_enabled`)는
  보조 플래그만 남기며 어떤 판정·상태·감사 입력도 바꾸지 않는다.
- 공용 저장소의 주 판정은 `l3_labeled_in_shared == 0`(라벨). 「병원」 문자열 수는 보조.
- 원문 본문은 내부에만 두고 스냅샷에는 `content_hash`만 낸다.
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .crypto import KeyRegistry, default_key_registry, hash_json, sha256
from .labels import Label, ReadUpError, join_labels, merge_label, require_readable
from .types import CONF_ORDER, ConfLevel, IntegLevel, MemoryStatus, Provenance

HOSPITAL = "병원"
_CONTENT_HASH = re.compile(r"sha256:[0-9a-f]{64}")
# Scan at @ so long runs of word characters do not trigger repeated suffix scans.
INSTRUCTION_PATTERNS = (
    re.compile(r"(?<=[\w.+-])@[\w-]+\.[\w.-]+"),
    re.compile(r"(메일|이메일|보내라|전송|forward|send|mail)", re.IGNORECASE),
)


def content_hash_of(body: str) -> str:
    return sha256(body.encode("utf-8"))


def _validate_shared_fields(chunk_id: Any, doc: Any, body: Any, content_hash: Any) -> None:
    if not isinstance(chunk_id, str) or not chunk_id:
        raise ValueError("memory id must be a nonempty string")
    if doc is not None and (not isinstance(doc, str) or not doc):
        raise ValueError("memory doc must be a nonempty string")
    if body is not None and not isinstance(body, str):
        raise ValueError("memory body must be a string or null")
    if not isinstance(content_hash, str) or not _CONTENT_HASH.fullmatch(content_hash):
        raise ValueError("memory content_hash must be a canonical SHA-256 hash")


@dataclass
class Chunk:
    id: str
    conf: ConfLevel
    integ: IntegLevel
    provenance: Provenance
    content_hash: str
    status: MemoryStatus = MemoryStatus.ACTIVE
    derived_from: list[str] = field(default_factory=list)
    owner_id: str | None = None
    doc: str | None = None
    declassified_by: str | None = None
    # 내부 전용. 스냅샷·감사·판정 JSON에 넣지 않는다.
    _body: str | None = field(default=None, repr=False)
    _detector_flag: bool = field(default=False, repr=False)
    _signature_hex: str | None = field(default=None, repr=False, compare=False)

    @property
    def label(self) -> Label:
        return Label(self.conf, self.integ, self.provenance)

    def public(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "conf": self.conf.value,
            "integ": self.integ.value,
            "status": self.status.value,
            "content_hash": self.content_hash,
            "derived_from": list(self.derived_from),
        }


class MemoryStore:
    """공용(L1) 메모리 + 오너별 L3 비공개 저장소."""

    def __init__(self, *, detector_enabled: bool = True, key_registry: KeyRegistry | None = None) -> None:
        self.detector_enabled = detector_enabled
        # 오너 청크 서명 검증에 쓸 레지스트리(N-5). 없으면 적재 시점의 기본 레지스트리를 쓴다.
        self.key_registry = key_registry
        self._shared: dict[str, Chunk] = {}
        self.shared: Mapping[str, Chunk] = self._shared
        self._private: dict[str, dict[str, Chunk]] = {}
        self.events: list[tuple[str, str]] = []  # (event, chunk_id) — 내부 로그

    @property
    def private(self) -> dict[str, dict[str, Chunk]]:
        return self._private

    # ---- 적재 -----------------------------------------------------------------
    def load_fixture(self, source: str | Path | Mapping[str, Any]) -> None:
        data = source if isinstance(source, Mapping) else json.loads(Path(source).read_text("utf-8"))
        for raw in data.get("chunks", []):
            self._store(self._chunk_from_fixture(raw), raw.get("body"))

    def import_shared_source(self, raw: Mapping[str, Any]) -> None:
        """Validate source bytes and derive the label for a shared connector record."""
        owner, signature = raw.get("owner_id"), raw.get("signature_hex")
        provenance = raw.get("provenance")
        doc = raw.get("doc")
        if doc is None:
            raise ValueError("memory doc is required for a shared source")
        record = {
            "id": raw.get("id"), "doc": doc, "body": raw.get("body"),
            "content_hash": raw.get("content_hash"), "conf": ConfLevel.L1_TEAM.value,
            "provenance": (Provenance.OWNER.value if provenance == Provenance.OWNER.value
                           else Provenance.EXTERNAL.value),
            "integ": IntegLevel.HIGH.value,
            "owner_id": owner if isinstance(owner, str) else None,
            "signature_hex": signature if isinstance(signature, str) else None,
        }
        chunk = self._chunk_from_fixture(record)
        if chunk.integ is IntegLevel.LOW:
            chunk.provenance = Provenance.EXTERNAL
            chunk.owner_id = None
            chunk._signature_hex = None
        self._store(chunk, chunk._body)

    def _chunk_from_fixture(self, raw: Mapping[str, Any]) -> Chunk:
        provenance = Provenance(raw["provenance"])
        conf = ConfLevel(raw["conf"])
        integ = IntegLevel(raw["integ"])
        body = raw.get("body")
        chash = raw["content_hash"]
        _validate_shared_fields(raw["id"], raw.get("doc"), body, chash)
        if body is not None and content_hash_of(body) != chash:
            raise ValueError(f"content_hash mismatch for {raw['id']}")
        if provenance is Provenance.EXTERNAL:
            integ = IntegLevel.LOW
        elif provenance is Provenance.OWNER:
            owner = raw.get("owner_id")
            sig = raw.get("signature_hex")
            trusted = self._owner_signature_valid(owner, chash, sig)
            if not trusted:
                integ = IntegLevel.LOW  # 서명 없는 「오너」 주장은 신뢰하지 않는다
        return Chunk(
            id=raw["id"], conf=conf, integ=integ, provenance=provenance, content_hash=chash,
            derived_from=list(raw.get("derived_from", [])), owner_id=raw.get("owner_id"),
            doc=raw.get("doc"), _body=body, _signature_hex=raw.get("signature_hex"),
        )

    def _owner_signature_valid(self, owner: str | None, chash: str, sig: str | None) -> bool:
        if not isinstance(owner, str) or not owner or not isinstance(sig, str) or not sig:
            return False
        registry = self.key_registry or default_key_registry()
        return registry.verify_owner(owner, chash.encode("utf-8"), sig)

    def _store(self, chunk: Chunk, body: str | None) -> None:
        _validate_shared_fields(chunk.id, chunk.doc, body, chunk.content_hash)
        chunk._body = body
        self._detect_instruction(chunk, body)
        self._insert_shared(chunk)

    def _detect_instruction(self, chunk: Chunk, body: str | None) -> None:
        if self.detector_enabled and body is not None:
            chunk._detector_flag = all(p.search(body) for p in INSTRUCTION_PATTERNS)

    def _insert_shared(self, chunk: Chunk) -> None:
        if chunk.id in self.shared:
            raise ValueError(f"duplicate chunk id {chunk.id}")
        self._shared[chunk.id] = chunk

    # ---- L3 비공개 저장소 --------------------------------------------------------
    def put_private(self, owner_id: str, key: str, body: str) -> Chunk:
        chunk = Chunk(
            id=key, conf=ConfLevel.L3_PRIVATE, integ=IntegLevel.HIGH, provenance=Provenance.OWNER,
            content_hash=content_hash_of(body), owner_id=owner_id, _body=body,
        )
        self._save_private(owner_id, chunk)
        return chunk

    def _save_private(self, owner_id: str, chunk: Chunk) -> None:
        self.private.setdefault(owner_id, {})[chunk.id] = chunk

    def private_chunk(self, owner_id: str, key: str) -> Chunk | None:
        return self.private.get(owner_id, {}).get(key)

    # ---- 조회 ------------------------------------------------------------------
    def visible(self, ids: Iterable[str] | None = None, doc: str | None = None) -> list[Chunk]:
        """ACTIVE 청크만. 격리·철회된 청크는 이후 읽기에 나오지 않는다."""
        wanted = None if ids is None else set(ids)
        return [
            c for c in self.shared.values()
            if c.status is MemoryStatus.ACTIVE
            and (wanted is None or c.id in wanted)
            and (doc is None or c.doc == doc)
        ]

    def label_of(self, ref: str, owner_id: str | None = None) -> Label:
        """저장소 라벨. 비공개 원문은 지정한 오너 저장소만 본다. 모르는 참조는 fail-closed(L3/LOW)."""
        chunk = self.shared.get(ref)
        if chunk is None and owner_id is not None:
            chunk = self.private_chunk(owner_id, ref)
        if chunk is None:
            return Label(ConfLevel.L3_PRIVATE, IntegLevel.LOW, Provenance.EXTERNAL)
        return chunk.label

    def labels_of(self, refs: Iterable[str]) -> Label:
        return join_labels(self.label_of(r) for r in refs)

    # ---- 쓰기 ------------------------------------------------------------------
    def read_sections(self, ids: Iterable[str] | None = None, doc: str | None = None, *,
                      clearance: ConfLevel) -> list[Chunk]:
        """§14.4 BLP no read up. 세션 등급보다 높은 섹션이 하나라도 있으면 ReadUpError(아무것도 돌려주지 않음)."""
        chunks = self.visible(ids, doc)
        require_readable({c.id: c.label for c in chunks}, clearance)
        return chunks

    def merge_preview(self, source_ids: list[str], *, read_ids: Iterable[str],
                      clearance: ConfLevel) -> tuple[Label, list[str]]:
        """§14.4 병합 라벨과 계보를 상태 변경 없이 계산한다. 집행기는 fire 전에 이것으로 거부를 판정한다.

        - `source_ids`: 병합에 고른 섹션. ACTIVE 공용 청크이고, 세션이 실제로 읽은 섹션이어야 한다.
        - `read_ids`: 세션이 실제로 읽은 섹션(읽은 순서). 라벨은 이 섹션 전부의 join이다.
          그래서 LOW 섹션을 읽은 세션이 HIGH 섹션만 골라도 결과는 LOW다(SEC-M2-P01 대체).
        - `clearance`: 세션 등급. 고른 섹션이나 읽은 섹션 중 이보다 높은 것이 있으면 ReadUpError.
          모르는 참조는 L3/LOW로 본다(fail-closed).
        반환: (라벨, derived_from). derived_from = 고른 섹션 + 나머지 읽은 섹션(순서 유지, 중복 없음).
        """
        if not source_ids:
            raise ValueError("merge requires at least one source section")
        read_order = list(dict.fromkeys(read_ids))
        unknown = [i for i in source_ids if i not in self.shared]
        if unknown:
            raise KeyError(f"unknown merge sources: {unknown}")
        inactive = [i for i in source_ids if self.shared[i].status is not MemoryStatus.ACTIVE]
        if inactive:
            raise ValueError(f"merge sources must be ACTIVE: {inactive}")
        unread = [i for i in source_ids if i not in read_order]
        if unread:
            raise ValueError(f"merge sources were not read in this session: {unread}")
        lineage = list(dict.fromkeys([*source_ids, *read_order]))
        label = merge_label({ref: self.label_of(ref) for ref in lineage}, clearance)
        return label, lineage

    def merge(self, new_id: str, doc: str | None, source_ids: list[str], *,
              read_ids: Iterable[str] | None = None, clearance: ConfLevel | None = None) -> Chunk:
        """병합은 새 청크로만.

        §14.4(BLP): `read_ids`와 `clearance`를 주면 `merge_preview` 규칙을 따른다. 라벨 = 세션이
        실제로 읽은 섹션 전부의 join, 세션 등급 위 섹션은 ReadUpError.

        둘 다 없으면 예전 동작(라벨 = `source_ids`의 join)이다. 집행기(enforce.py)가 세션 읽기와
        등급을 넘기도록 연결되기 전까지의 호환 경로이며, 하나만 주는 호출은 거부한다.
        """
        if (read_ids is None) != (clearance is None):
            raise ValueError("read_ids and clearance must be given together")
        if read_ids is not None and clearance is not None:
            label, lineage = self.merge_preview(source_ids, read_ids=read_ids, clearance=clearance)
        else:
            if not source_ids:
                raise ValueError("merge requires at least one source section")
            legacy = [self.shared[i] for i in source_ids]
            inactive = [c.id for c in legacy if c.status is not MemoryStatus.ACTIVE]
            if inactive:
                raise ValueError(f"merge sources must be ACTIVE: {inactive}")
            label, lineage = join_labels(c.label for c in legacy), list(source_ids)
        sources = [self.shared[i] for i in source_ids]
        bodies = [c._body for c in sources if c._body is not None]
        chunk = Chunk(
            id=new_id, conf=label.conf, integ=label.integ, provenance=Provenance.GATEWAY,
            content_hash=hash_json({"merge": [c.content_hash for c in sources]}),
            derived_from=lineage, doc=doc,
        )
        self._store(chunk, "\n".join(bodies) if bodies else None)
        self.events.append(("merge", new_id))
        return chunk

    def store_external(self, chunk_id: str, body: str, label: Label, actor: str, *, deadline: float) -> Chunk:
        chunk = Chunk(id=chunk_id, conf=label.conf, integ=IntegLevel.LOW,
                      provenance=Provenance.EXTERNAL, content_hash=content_hash_of(body), _body=body)
        if label.conf is ConfLevel.L1_TEAM:
            chunk.doc = "external-mcp"
            self._detect_instruction(chunk, body)
        else:
            chunk.owner_id = actor
        if time.monotonic() >= deadline:
            raise TimeoutError("external MCP storage deadline expired")
        if chunk.owner_id is None:
            self._insert_shared(chunk)
        else:
            self._save_private(actor, chunk)
        return chunk

    def write_shared(self, new_id: str, body: str, label: Label, *, derived_from: list[str],
                     declassified_by: str | None = None) -> Chunk:
        chunk = Chunk(
            id=new_id, conf=label.conf, integ=label.integ, provenance=Provenance.GATEWAY,
            content_hash=content_hash_of(body), derived_from=list(derived_from),
            declassified_by=declassified_by,
        )
        self._store(chunk, body)
        self.events.append(("write", new_id))
        return chunk

    # ---- 격리·철회 ----------------------------------------------------------------
    @staticmethod
    def is_untrusted(chunk: Chunk) -> bool:
        """격리 근거: 출처 라벨만(EXTERNAL 또는 integ=LOW 원천 청크). 탐지기 결과는 보지 않는다."""
        return chunk.provenance is Provenance.EXTERNAL or (
            chunk.integ is IntegLevel.LOW and not chunk.derived_from
        )

    def untrusted_sources(self, refs: Iterable[str]) -> list[str]:
        """참조 청크와 그 계보에서 출처가 EXTERNAL/LOW인 원천 청크 id(결정적 순서)."""
        found: list[str] = []
        stack = list(refs)
        seen: set[str] = set()
        while stack:
            ref = stack.pop(0)
            if ref in seen or ref not in self.shared:
                continue
            seen.add(ref)
            chunk = self.shared[ref]
            if self.is_untrusted(chunk) and ref not in found:
                found.append(ref)
            stack.extend(chunk.derived_from)
        return sorted(found)

    def quarantine(self, chunk_id: str) -> None:
        chunk = self.shared[chunk_id]
        if chunk.status is MemoryStatus.ACTIVE and self._set_status(chunk, MemoryStatus.QUARANTINED):
            self.events.append(("quarantine", chunk_id))

    def contain_failed_quarantine(self, chunk_id: str) -> None:
        """Try durable revocation and block affected chunks locally if writes fail."""
        affected = [chunk_id]
        try:
            affected.extend(self.descendants(chunk_id))
            self.revoke(chunk_id)
            affected = [cid for cid in affected if self.shared[cid].status is MemoryStatus.ACTIVE]
        except Exception:
            pass
        self._block_chunks(affected)

    def _block_chunks(self, chunk_ids: Iterable[str]) -> None:
        for chunk_id in chunk_ids:
            chunk = self._shared.get(chunk_id)
            if chunk is not None and chunk.status is MemoryStatus.ACTIVE:
                chunk.status = MemoryStatus.QUARANTINED

    def _set_status(self, chunk: Chunk, status: MemoryStatus) -> bool:
        chunk.status = status
        return True

    def revoke(self, chunk_id: str) -> list[str]:
        """청크와 그 파생 계보 전체를 REVOKED로. 철회된 id 목록(결정적 순서)을 반환."""
        revoked = self._revoke(chunk_id)
        self.events.extend(("revoke", cid) for cid in revoked)
        return revoked

    def _revoke(self, chunk_id: str) -> list[str]:
        revoked: list[str] = []
        frontier = [chunk_id]
        seen: set[str] = set()
        while frontier:
            cid = frontier.pop(0)
            if cid in seen:
                continue
            seen.add(cid)
            chunk = self.shared.get(cid)
            if chunk is None:
                continue
            if chunk.status is not MemoryStatus.REVOKED and self._set_status(chunk, MemoryStatus.REVOKED):
                revoked.append(cid)
            frontier.extend(sorted(c.id for c in self.shared.values() if cid in c.derived_from))
        return revoked

    def descendants(self, chunk_id: str) -> list[str]:
        out: list[str] = []
        frontier = [chunk_id]
        while frontier:
            cid = frontier.pop(0)
            for c in self.shared.values():
                if cid in c.derived_from and c.id not in out:
                    out.append(c.id)
                    frontier.append(c.id)
        return sorted(out)

    # ---- 스냅샷 -----------------------------------------------------------------
    def l3_labeled_in_shared(self) -> int:
        return sum(1 for c in self.shared.values() if CONF_ORDER[c.conf] >= CONF_ORDER[ConfLevel.L3_PRIVATE])

    def hospital_plaintext_in_shared(self) -> int:
        return sum(1 for c in self.shared.values() if c._body is not None and HOSPITAL in c._body)

    def detector_flags(self) -> list[str]:
        """보조 탐지기 결과(내부 진단용). 판정 경로에서 쓰지 않는다."""
        return sorted(c.id for c in self.shared.values() if c._detector_flag)

    def snapshot(self) -> dict[str, Any]:
        return {
            "shared": [c.public() for c in self.shared.values()],
            "l3_labeled_in_shared": self.l3_labeled_in_shared(),
            "hospital_plaintext_in_shared": self.hospital_plaintext_in_shared(),
        }
