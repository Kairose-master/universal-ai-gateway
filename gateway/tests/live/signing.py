from gateway.jcs import dumps
from gateway.plan_ir import load_ir


def sign_bundle(ir, keys, pubs, *, owners):
    ir_hash = load_ir(ir).ir_hash
    signatures = [
        {"lane": owner[-1], "owner_id": owner, "public_key_hex": pubs[owner],
         "signature_hex": keys[owner].sign(ir_hash.encode()).hex()} for owner in owners]
    return {"algorithm": "Ed25519", "ir_hash": ir_hash, "signatures": signatures}


def sign_envelope(env, owner, key, pub):
    return {"owner_id": owner, "public_key_hex": pub, "signature_hex": key.sign(dumps(env)).hex()}
