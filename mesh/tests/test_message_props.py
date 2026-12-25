"""실제 HTTP로 메시지 계약을 검증한다."""

from helpers import intent_request, write_schedule

from mesh.common import chain_hash, content_hash, sign, text_hash, verify


def signed_request(net, machine, intent_id, tool, args, *, signer=None):
    intent = {"intent_id": intent_id, "owner_id": f"owner-{machine}", "tool": tool,
              "args_hash": content_hash(args), "run_id": net.topo["run_id"]}
    key = net.secrets[f"machine-{signer or machine}"]["assistant"]["intent_key"]
    return {"intent": intent, "intent_sig": sign(key, intent), "args": args}


def send_request(net, intent_id, *, text="메시지 본문", to="assistant-B",
                 tool="mesh.message.send", signer=None):
    return signed_request(net, "A", intent_id, tool, {"to": to, "thread": "notes", "text": text},
                          signer=signer)


def message_call(net, op, body, actor, expected=(200, "ok")):
    status, response = net.req("gateway", f"/v1/message/{op}", body, actor)
    assert (status, response["reason_code"]) == expected
    return response


def test_live_p750_send_checks(net):
    """LIVE-P750: 거부된 send는 배달하지 않고 감사에 본문 해시를 남긴다."""
    msg_id = "p750"
    tampered = send_request(net, msg_id)
    tampered["args"]["text"] = "바뀐 본문"
    for body, actor, reason in (
        (send_request(net, msg_id, signer="B"), "assistant-A", "bad_signature"),
        (send_request(net, msg_id), "assistant-B", "actor_mismatch"),
        (send_request(net, msg_id, tool="mesh.message.ack"), "assistant-A", "intent_mismatch"),
        (tampered, "assistant-A", "args_hash_mismatch"),
        (send_request(net, msg_id, to="viewer"), "assistant-A", "bad_recipient"),
        (send_request(net, msg_id, to="assistant-A"), "assistant-A", "bad_recipient"),
    ):
        message_call(net, "send", body, actor, (403, reason))
        record = net.audit("gateway")[-1]
        assert record["content_hash"] == text_hash(body["args"]["text"])
        assert body["args"]["text"] not in str(record)

    message_call(net, "send", {}, "viewer", (403, "not_assistant"))
    for text in ("", "가" * 2001):
        message_call(net, "send", send_request(net, msg_id, text=text), "assistant-A", (400, "bad_request"))
    assert message_call(net, "inbox", {}, "assistant-B")["messages"] == []
    message_call(net, "send", send_request(net, msg_id, text="가" * 2000), "assistant-A")


def test_live_p751_send_replay_survives_restart(net):
    """LIVE-P751: 재시작 뒤에도 같은 요청은 한 번만 배달하고 사용한 ID는 재사용할 수 없다."""
    original = send_request(net, "p751")
    first = message_call(net, "send", original, "assistant-A")
    assert first["seq"] == 0
    status, _ = net.req("gateway", "/v1/memory/write",
                        intent_request(net, "A", "shared-id", "shared-note", "공용 메모"), "assistant-A")
    assert status == 200

    for restart in (False, True):
        if restart:
            net.stop("gateway")
            net.start("gateway")
        duplicate = message_call(net, "send", original, "assistant-A", (200, "duplicate"))
        for field in ("msg_id", "seq", "label"):
            assert duplicate[field] == first[field]
        message_call(net, "send", send_request(net, "p751", text="다른 본문"),
                     "assistant-A", (409, "replay"))
        message_call(net, "send", send_request(net, "shared-id"), "assistant-A", (409, "replay"))
        inbox = message_call(net, "inbox", {}, "assistant-B")
        assert [message["msg_id"] for message in inbox["messages"]] == ["p751"]


def test_live_p752_l3_blocks_send(net):
    """LIVE-P752: 개인 노드 읽기로 L3가 된 주인은 메시지를 보낼 수 없다."""
    write_schedule(net)
    status, response = net.req("private-A", "/v1/private/read", {"keys": ["tue-1000"]}, "assistant-A")
    assert status == 200 and response["taint"]["owner-A"]["conf"] == "L3_PRIVATE"
    message_call(net, "send", send_request(net, "p752"), "assistant-A", (403, "no_write_down"))
    assert net.audit("gateway")[-1]["label"]["conf"] == "L3_PRIVATE"
    assert message_call(net, "inbox", {}, "assistant-B")["messages"] == []


def test_live_p753_inbox_propagates_low_integrity(net):
    """LIVE-P753: 수신 비서가 서명을 검증할 수 있고 읽은 메시지의 LOW가 taint로 전파된다."""
    low = {"conf": "L1_TEAM", "integ": "LOW"}
    report = {"kind": "taint", "node": "private-A", "owner": "owner-A", "label": low,
              "node_record_hash": content_hash("p753"), "run_id": net.topo["run_id"]}
    sig = sign(net.secrets["machine-A"]["node"]["sign_key"], report)
    status, _ = net.req("gateway", "/v1/taint", {"report": report, "sig": sig}, "node-private-A")
    assert status == 200
    message_call(net, "send", send_request(net, "p753"), "assistant-A")
    assert message_call(net, "inbox", {}, "assistant-A")["messages"] == []
    message_call(net, "inbox", {}, "viewer", (403, "not_assistant"))
    message_call(net, "inbox", {"after_seq": True}, "assistant-B", (400, "bad_request"))
    skipped = message_call(net, "inbox", {"after_seq": 0}, "assistant-B")
    assert skipped["messages"] == [] and skipped["taint"]["integ"] == "HIGH"

    inbox = message_call(net, "inbox", {"after_seq": -1}, "assistant-B")
    message, = inbox["messages"]
    assert inbox["taint"] == message["label"] == low
    assert message["from"] == "assistant-A" and message["text"] == "메시지 본문"
    verified = verify(net.topo["keys"]["intent"]["owner-A"], message["intent"], message["intent_sig"])
    assert verified
    assert message["intent"]["args_hash"] == content_hash(message["args"])
    record = net.audit("gateway")[-1]
    assert record["label"] == low and record["content_hash"] == content_hash(["p753"])


def test_live_p754_ack_links_send_and_is_idempotent(net):
    """LIVE-P754: 수신 비서의 첫 ack가 send 감사에 연결되고 재요청에도 영수증이 유지된다."""
    sent = message_call(net, "send", send_request(net, "p754"), "assistant-A")

    def ack(machine, intent_id, msg_id, expected=(200, "ok")):
        body = signed_request(net, machine, intent_id, "mesh.message.ack", {"msg_id": msg_id})
        return message_call(net, "ack", body, f"assistant-{machine}", expected)

    foreign = ack("A", "foreign", "p754", (404, "unknown_message"))
    unknown = ack("A", "foreign", "missing", (404, "unknown_message"))
    assert foreign.keys() == unknown.keys() == {"decision", "reason_code", "record_hash"}
    records = net.audit("gateway")
    for field in ("key", "label", "content_hash", "peer_record_hash"):
        assert records[-2][field] is records[-1][field] is None

    ack("B", "p754", "p754", (409, "replay"))
    receipt = ack("B", "ack-id", "p754")
    assert receipt["acked"] and receipt["record_hash"] == receipt["ack_record_hash"]
    net.stop("gateway")
    net.start("gateway")
    repeat = ack("B", "ack-id", "p754", (200, "duplicate"))
    already = ack("B", "another-ack", "p754", (200, "already_acked"))
    assert repeat["ack_record_hash"] == already["ack_record_hash"] == receipt["ack_record_hash"]
    assert message_call(net, "outbox", {}, "assistant-B")["messages"] == []
    outbox = message_call(net, "outbox", {}, "assistant-A")
    assert outbox["messages"] == [{"msg_id": "p754", "seq": 0, "to": "assistant-B", "thread": "notes",
                                   "acked": True, "ack_record_hash": receipt["ack_record_hash"],
                                   "send_record_hash": sent["record_hash"]}]
    records = {chain_hash(record): record for record in net.audit("gateway")}
    ack_record = records[receipt["ack_record_hash"]]
    assert ack_record["op"] == "message.ack" and ack_record["peer_record_hash"] == sent["record_hash"]
    send_record = records[sent["record_hash"]]
    assert send_record["op"] == "message.send"
    assert ack_record["content_hash"] == send_record["content_hash"] == text_hash("메시지 본문")
    from mesh.verify_audit import verify_dir
    checked = verify_dir(net.dir)
    assert checked["ok"], checked["errors"]
