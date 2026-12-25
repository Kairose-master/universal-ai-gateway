"""LIVE 메일 커넥터 설정과 제공자 연결 지점."""

from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass, field
from threading import Lock

from .connectors import EFFECT_EXECUTED, EFFECT_REPLAY, MockMessenger, OutcomeUnknown

_LOGGER = logging.getLogger(__name__)
_CREDENTIAL_ENV = "GATEWAY_MAIL_API_KEY"
_MAILBOX = re.compile(r"[A-Za-z0-9_+%-]+(?:\.[A-Za-z0-9_+%-]+)*@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")


@dataclass
class MailConnector(MockMessenger):
    recipients: frozenset[str] = frozenset()
    live_send: bool = False
    _outcomes: dict[str, str] = field(default_factory=dict, init=False, repr=False)
    _send_lock: Lock = field(default_factory=Lock, init=False, repr=False, compare=False)

    @property
    def send_mode(self) -> str:
        return "live" if self.live_send else "dry-run"

    @classmethod
    def from_env(cls) -> MailConnector | None:
        if os.environ.get("GATEWAY_SEND_CONNECTOR") != "mail":
            return None
        recipients = frozenset(part.strip() for part in os.environ.get("GATEWAY_MAIL_RECIPIENTS", "").split(","))
        return cls(
            recipients=frozenset(address for address in recipients if _MAILBOX.fullmatch(address)),
            live_send=os.environ.get("GATEWAY_MAIL_LIVE_SEND") == "1",
        )

    def allows(self, recipient: object) -> bool:
        return isinstance(recipient, str) and recipient in self.recipients

    def execute(self, key: str, payload: dict, *, action_hash: str | None = None) -> dict:
        recipient = payload.get("recipient")
        if not self.allows(recipient):
            raise RuntimeError("mail recipient blocked")
        if not self.live_send:
            return {"effect": "dry_run", "connector": "mail", "count": 0, "kind": self.kind}
        if not action_hash:
            raise RuntimeError("mail action hash required")
        with self._send_lock:
            outcome = self._outcomes.get(action_hash)
            if outcome == "outcome_unknown":
                raise OutcomeUnknown("MAIL_OUTCOME_UNKNOWN") from None
            if outcome == EFFECT_EXECUTED:
                return {"effect": EFFECT_REPLAY, "connector": "mail", "count": 1, "kind": self.kind}
            try:
                self._deliver(recipient, idempotency_key=key, credential_env=_CREDENTIAL_ENV)
            except (TimeoutError, ConnectionError) as exc:
                self._outcomes[action_hash] = "outcome_unknown"
                _LOGGER.warning("MAIL_OUTCOME_UNKNOWN %s", type(exc).__name__)
                error = OutcomeUnknown("MAIL_OUTCOME_UNKNOWN")
            except Exception as exc:
                _LOGGER.warning("MAIL_TRANSPORT_FAILED %s", type(exc).__name__)
                error = RuntimeError("MAIL_TRANSPORT_FAILED")
            else:
                self._outcomes[action_hash] = EFFECT_EXECUTED
                self.count += 1
                return {"effect": EFFECT_EXECUTED, "connector": "mail", "count": 1, "kind": self.kind}
            raise error from None

    def _deliver(self, recipient: str, *, idempotency_key: str, credential_env: str) -> None:
        """제공자 연결 전에는 실행을 중단한다."""
        raise RuntimeError("mail transport unavailable")
