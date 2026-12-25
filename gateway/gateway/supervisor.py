"""계획마다 게이트웨이를 새로 연다.

재시작 뒤 대기 승인과 capability는 폐기하고 저널에 revoked_on_restart로 기록한다.
승인 레코드와 봉투는 run_id에 묶이며 Machine, 변수, taint는 영속하지 않는다.
새 런에 제출한 이전 런의 승인은 run_id가 불일치하므로 실행 전에 거부한다.
한 SQLite 파일에는 감독자 하나만 연다.
"""

from __future__ import annotations

import os
import threading
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from .approval import ApprovalLimits, Capability, CapabilityStore, PendingAction, PendingStore
from .external_mcp import ExternalTool
from .live import LiveGateway
from .persist import IdempotencyStore

__all__ = ["JournaledPendingStore", "JournaledCapabilityStore", "RunSupervisor"]


class JournaledPendingStore(PendingStore):
    def __init__(self, store: IdempotencyStore, run_id: str, *, limits: ApprovalLimits) -> None:
        super().__init__(limits=limits)
        self._store = store
        self._run_id = run_id

    def add(self, item: PendingAction) -> PendingAction:
        if self.get(item.action_hash) is None:
            self._store.journal_entry(self._run_id, "pending", item.action_hash, item.transition_id)
        return super().add(item)

    def pop(self, action_hash_: str) -> PendingAction | None:
        if self.get(action_hash_) is not None:
            self._store.resolve_entry(self._run_id, "pending", action_hash_)
        return super().pop(action_hash_)


class JournaledCapabilityStore(CapabilityStore):
    def __init__(self, store: IdempotencyStore, run_id: str) -> None:
        super().__init__()
        self._store = store
        self._run_id = run_id

    def issue(self, cap: Capability) -> Capability:
        self._store.journal_entry(self._run_id, "capability", cap.transition_id, cap.transition_id)
        return super().issue(cap)

    def restore(self, transition_id: str, cap: Capability | None) -> None:
        if cap is None:
            self._store.resolve_entry(self._run_id, "capability", transition_id)
        super().restore(transition_id, cap)


class RunSupervisor:
    def __init__(
        self, scenario_id: str = "LIVE", *, sqlite_path: str | Path | None = None,
        gateway_factory: Callable[[], LiveGateway] | None = None, **gateway_kwargs: Any,
    ) -> None:
        if sqlite_path is None:
            sqlite_path = os.environ.get("GATEWAY_SQLITE_PATH")
        if sqlite_path is None or not str(sqlite_path).strip() or str(sqlite_path) == ":memory:":
            raise RuntimeError("GATEWAY_SQLITE_PATH must name a SQLite file")
        self._factory = gateway_factory if gateway_factory is not None else lambda: LiveGateway(
            scenario_id, demo_mode=False, sqlite_path=sqlite_path, **gateway_kwargs,
        )
        store = IdempotencyStore(sqlite_path)
        try:
            store.ensure_run_journal()
            self.restart_denials = store.interrupt_open_runs()
        finally:
            store.close()
        self._current: LiveGateway | None = None
        self._lock = threading.RLock()

    def start_run(self) -> LiveGateway:
        with self._lock:
            self.close()
            gw = self._factory()
            approvals = gw.approvals
            assert not approvals.pending and not approvals.capabilities.all()
            store = approvals.idempotency
            store.ensure_run_journal()
            store.open_run(gw.run_id, gw.scenario_id)
            approvals.pending = JournaledPendingStore(store, gw.run_id, limits=approvals.pending.limits)
            approvals.capabilities = JournaledCapabilityStore(store, gw.run_id)
            self._current = gw
            return gw

    @property
    def current(self) -> LiveGateway:
        with self._lock:
            return self._current if self._current is not None else self.start_run()

    def gateway_for(self, tool_name: str | None) -> LiveGateway:
        with self._lock:
            gw = self.current
            if tool_name == "gw.plan.prepare" and (gw.ir is not None or gw.machine is not None):
                return self.start_run()
            return gw

    def close(self) -> None:
        with self._lock:
            if self._current is not None:
                gw = self._current
                gw.approvals.idempotency.close_run(gw.run_id)
                self._current = None

    def authenticate(self, token: str | None) -> str:
        return self.current.authenticate(token)

    @property
    def external_tools(self) -> Mapping[str, ExternalTool]:
        return self.current.external_tools
