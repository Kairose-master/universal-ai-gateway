"""RFC 8785 canonicalization for the gateway's integer-only JSON profile."""

import json
from decimal import Decimal, DecimalException


def _integer(value: int) -> str:
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError("Integer exceeds binary64 range") from exc
    if number != value:
        raise ValueError("Integer is not exactly representable in binary64")
    shortest = repr(number)
    if abs(value) < 10**21:
        return format(Decimal(shortest), "f").removesuffix(".0")
    return shortest.replace(".0e", "e")


def _encode(value: object) -> str:
    if isinstance(value, str) or value is None or isinstance(value, bool):
        return json.dumps(value, ensure_ascii=False)
    if type(value) is int:
        return _integer(value)
    if isinstance(value, list):
        return "[" + ",".join(map(_encode, value)) + "]"
    if isinstance(value, dict):
        if any(not isinstance(key, str) for key in value):
            raise TypeError("JCS object keys must be strings")
        keys = sorted(value, key=lambda key: key.encode("utf-16-be"))
        return "{" + ",".join(_encode(key) + ":" + _encode(value[key]) for key in keys) + "}"
    raise TypeError(f"Unsupported JCS value: {type(value).__name__}")


def dumps(obj: object) -> bytes:
    return _encode(obj).encode("utf-8")


def loads_line(line: bytes) -> dict:
    """Read a canonical object followed by one LF."""
    def exponent_integer(token: str) -> int:
        value = Decimal(token)
        if value.adjusted() > 308 or value != value.to_integral_value():
            raise ValueError("unsupported JCS number")
        return int(value)

    try:
        value = json.loads(line.decode("utf-8"), parse_float=exponent_integer)
    except DecimalException as exc:
        raise ValueError("unsupported JCS number") from exc
    if not isinstance(value, dict) or dumps(value) + b"\n" != line:
        raise ValueError("invalid canonical JSON line")
    return value
