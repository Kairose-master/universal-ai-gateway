"""서명된 Intent의 검증. 서명은 scripts/resign_fixtures.py가 만든다."""

from dataclasses import dataclass

from .crypto import hash_json, public_key_hex, verify
from .jcs import dumps


@dataclass(frozen=True)
class Intent:
    intent_id: str
    owner_id: str
    ir_hash: str
    transition_id: str
    tool: str
    args_hash: str
    signature_hex: str = ""

    def payload(self) -> dict[str, str]:
        return {
            "intent_id": self.intent_id, "owner_id": self.owner_id,
            "ir_hash": self.ir_hash, "transition_id": self.transition_id,
            "tool": self.tool, "args_hash": self.args_hash,
        }

    def verify(self, authenticated_owner: str) -> bool:
        try:
            public = public_key_hex(authenticated_owner)
        except KeyError:
            return False
        return self.owner_id == authenticated_owner and verify(
            public, dumps(self.payload()), self.signature_hex
        )

    @property
    def idempotency_key(self) -> str:
        return hash_json({
            "intent_id": self.intent_id, "actor": self.owner_id,
            "tool": self.tool, "params_hash": self.args_hash,
        })


def intent_from_record(record: dict) -> Intent:
    return Intent(
        record["intent_id"], record["owner_id"], record["ir_hash"],
        record["transition_id"], record["tool"], record["args_hash"],
        record["signature_hex"],
    )
