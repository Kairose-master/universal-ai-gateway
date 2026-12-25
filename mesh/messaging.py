"""메시지 요청 모양과 항목을 다루는 순수 함수."""

from __future__ import annotations

from typing import Any

from .common import KEY_RE

MESSAGE_SEND_TOOL = "mesh.message.send"
MESSAGE_ACK_TOOL = "mesh.message.ack"
MAX_MESSAGE_LENGTH = 2000
INTENT_FIELDS = {"intent_id", "owner_id", "tool", "args_hash", "run_id"}
INBOX_FIELDS = ("msg_id", "seq", "from", "thread", "text", "label", "acked", "intent", "intent_sig", "args")
OUTBOX_FIELDS = ("msg_id", "seq", "to", "thread", "acked", "ack_record_hash", "send_record_hash")


def _is_string(value: Any) -> bool:
    return isinstance(value, str) and not any(0xD800 <= ord(char) <= 0xDFFF for char in value)


def valid_message_intent(body: dict[str, Any]) -> bool:
    if set(body) != {"intent", "intent_sig", "args"}:
        return False
    intent = body["intent"]
    return (isinstance(intent, dict) and set(intent) == INTENT_FIELDS
            and all(_is_string(value) for value in intent.values())
            and isinstance(body["intent_sig"], str))


def valid_send_args(args: Any) -> bool:
    return (isinstance(args, dict) and set(args) == {"to", "text", "thread"}
            and _is_string(args["to"]) and _is_string(args["text"])
            and 1 <= len(args["text"]) <= MAX_MESSAGE_LENGTH
            and isinstance(args["thread"], str) and KEY_RE.fullmatch(args["thread"]) is not None)


def valid_ack_args(args: Any) -> bool:
    return isinstance(args, dict) and set(args) == {"msg_id"} and _is_string(args["msg_id"])


def valid_inbox_body(body: dict[str, Any]) -> bool:
    return not body or (set(body) == {"after_seq"} and type(body["after_seq"]) is int
                        and body["after_seq"] >= -1)


def new_message(body: dict[str, Any], actor: str, seq: int, label: dict[str, str],
                record_hash: str) -> dict[str, Any]:
    intent, args = body["intent"], body["args"]
    return {
        "msg_id": intent["intent_id"], "seq": seq, "from": actor,
        "to": args["to"], "thread": args["thread"], "text": args["text"],
        "label": label, "acked": False, "intent": intent, "intent_sig": body["intent_sig"],
        "args": args, "ack_record_hash": None, "send_record_hash": record_hash,
    }


if __name__ == "__main__":
    import argparse

    argparse.ArgumentParser(prog="mesh.messaging", description="비서 간 메시지 요청 검사 모듈. 직접 실행하는 동작은 없다.").parse_args()
