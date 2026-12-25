"""C-1 이전에 쓰이던 데모 토큰·공개키 차단 목록.

저장소에는 원문 값 대신 SHA-256(UTF-8) 헥스만 둔다.
개인키는 여기에 두지 않는다.
"""

from __future__ import annotations

import hashlib

# sha256(token.encode("utf-8")).hexdigest()
RETIRED_TOKEN_HASHES = frozenset({
    "17f362af9242718616f8f71c4697ad256a2917cce3441722fbbfc7d88892d2b4",
    "72465895e628d4f0244cea710bdcbb66f9aa26f636c86a986d3df32e2b8ad992",
    "fe34f7eadc6ebc7522f5ef56e472bbafdf43a0ab7927cd144ca8e24d8a758650",
    "d38a720f2a474dc20e161ec74a75dfc27d125ff39cd9463bf97f6a7379feefee",
    "1b17b2cce7c6c99c15ac55aaf11a67d08aefe5768b9f5f5ad8a6cd9675c994d6",
    "f20f3725854912ac9ab736dc992aa0f76fc9ac64723ec35174e0cf7e37f880b1",
    "26203124a7ec8ed6e3c4435ecb8a512f9cb134d4d925a864710eb1c7dbdf25a8",
    "2c62bd35bb998540b19dbf581792a309b8541e9dec2fb6949a9e13156688d6c7",
    "9c714ba92229a765e98475d2e1ea437feb290b59beb801863db9993d6c9a88e4",
})

# sha256(public_key_hex.lower().encode("utf-8")).hexdigest()
RETIRED_PUBLIC_KEY_HASHES = frozenset({
    "a969a7e595b35d0241c643af5af212944d019f39bbdce40347882e7ac0dad1fc",
    "bc721e77a14b7b54392bcc6ef2f4cd4a8bcf903ecbe1414d7ccb17204414ee24",
    "e1e2d5abcd2cfdc8823e29c4b05f4f1c4bec098a5da054d930daecd71787997f",
    "4a184f87453d23b130cce4dec55603d7f973ae1d0ace69b25dc39198c852e189",
    "bc799875d8070b20cb55e4ceb7a6361e0692530e86f45f3d1baa8f136baa7ec3",
})


def _sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def is_retired_token(token: str) -> bool:
    return _sha256_text(token) in RETIRED_TOKEN_HASHES


def is_retired_public_key(public_key_hex: str) -> bool:
    return _sha256_text(public_key_hex.strip().lower()) in RETIRED_PUBLIC_KEY_HASHES
