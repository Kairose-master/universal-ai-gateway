"""Information-flow checks over gateway-owned labels."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from .types import CONF_ORDER, INTEG_ORDER, ConfLevel, IntegLevel, Provenance, ReasonCode


@dataclass(frozen=True)
class Label:
    conf: ConfLevel = ConfLevel.L1_TEAM
    integ: IntegLevel = IntegLevel.HIGH
    provenance: Provenance = Provenance.GATEWAY

    def __post_init__(self) -> None:
        object.__setattr__(self, "conf", ConfLevel(self.conf))
        object.__setattr__(self, "integ", IntegLevel(self.integ))
        object.__setattr__(self, "provenance", Provenance(self.provenance))
        if self.provenance is Provenance.EXTERNAL:
            object.__setattr__(self, "integ", IntegLevel.LOW)

    def as_dict(self) -> dict[str, str]:
        return {"conf": self.conf.value, "integ": self.integ.value}


def join_labels(labels: Iterable[Label]) -> Label:
    conf, integ = ConfLevel.L1_TEAM, IntegLevel.HIGH
    for label in labels:
        conf = max(conf, label.conf, key=CONF_ORDER.__getitem__)
        integ = min(integ, label.integ, key=INTEG_ORDER.__getitem__)
    return Label(conf, integ)


def label_args(refs: Iterable[str], store: Mapping[str, Label]) -> Label:
    """Resolve references against storage, failing closed on unknown IDs."""
    return join_labels(store[ref] for ref in refs)


def flows_to(label: Label, clearance: ConfLevel) -> bool:
    return CONF_ORDER[label.conf] <= CONF_ORDER[clearance]


def read_reason(label: Label, clearance: ConfLevel) -> ReasonCode:
    return ReasonCode.OK if flows_to(label, clearance) else ReasonCode.NO_READ_UP


class ReadUpError(PermissionError):
    """BLP no read up 위반(§14.4). `reason`은 항상 NO_READ_UP이다."""

    reason = ReasonCode.NO_READ_UP

    def __init__(self, refs: Iterable[str], clearance: ConfLevel) -> None:
        self.refs = sorted(refs)
        self.clearance = ConfLevel(clearance)
        super().__init__(f"no_read_up: {self.refs} above session level {self.clearance.value}")


def require_readable(labels: Mapping[str, Label], clearance: ConfLevel) -> None:
    """세션 등급(`clearance`)보다 높은 라벨이 하나라도 있으면 ReadUpError(전부 거부, 부분 읽기 없음)."""
    above = [ref for ref, label in labels.items() if not flows_to(label, clearance)]
    if above:
        raise ReadUpError(above, clearance)


def merge_label(read: Mapping[str, Label], clearance: ConfLevel) -> Label:
    """§14.4: 병합 결과 라벨 = 실제로 읽은 섹션 라벨의 join. 세션 등급 위 섹션은 거부한다."""
    if not read:
        raise ValueError("merge requires at least one section that was read")
    require_readable(read, clearance)
    return join_labels(read.values())


def write_reason(label: Label, destination: Label, *, in_place: bool = False) -> ReasonCode:
    if not flows_to(label, destination.conf):
        return ReasonCode.NO_WRITE_DOWN
    if in_place and INTEG_ORDER[label.integ] < INTEG_ORDER[destination.integ]:
        return ReasonCode.NO_WRITE_UP
    return ReasonCode.OK


@dataclass
class Taint:
    """One authenticated owner's taint for one run."""

    label: Label = Label()

    @property
    def conf(self) -> ConfLevel:
        return self.label.conf

    @property
    def integ(self) -> IntegLevel:
        return self.label.integ

    def observe(self, label: Label) -> Label:
        self.label = join_labels((self.label, label))
        return self.label

    def read(self, label: Label, clearance: ConfLevel) -> ReasonCode:
        reason = read_reason(label, clearance)
        if reason is ReasonCode.OK:
            self.observe(label)
        return reason

    def as_dict(self) -> dict[str, str]:
        return self.label.as_dict()


def calendar_read_reason(actor_id: str, owner_id: str, label: Label) -> ReasonCode:
    clearance = (
        ConfLevel.L3_PRIVATE if actor_id == owner_id and actor_id != "orchestrator"
        else ConfLevel.L1_TEAM
    )
    return read_reason(label, clearance)
