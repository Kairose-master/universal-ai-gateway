"""x402 화면에 쓸 재현 가능한 모의 거래 JSON을 만든다."""

import argparse
import json
from pathlib import Path

PROFILE_COUNTS = {"empty": 0, "heavy": 100, "missing": 8, "normal": 10}
SEED = 722


def build_feed(profile):
    transactions = []
    total = 0
    state = SEED
    for number in range(1, PROFILE_COUNTS[profile] + 1):
        state = (1664525 * state + 1013904223) % (2**32)
        amount = 1000 + state % 9000
        status = 503 if number % 5 == 0 else 200
        stages = {
            "request": {"code": "GET", "amount": 0},
            "challenge": {"code": 402, "amount": amount},
        }
        if profile != "missing" or number % 4 != 0:
            stages["proof"] = {"code": "PAYMENT-SIGNATURE", "amount": amount}
        if profile != "missing" or number % 2 != 0:
            stages["retry"] = {"code": status, "amount": amount}
            if status == 200:
                total += amount
        transactions.append({
            "id": f"{profile}-{number:03d}",
            "amount": amount,
            "unit": "KRW",
            "stages": stages,
        })

    return {
        "scenario": "B3",
        "pass": True,
        "plan": {"currency": "KRW", "payee": "mock-merchant-01", "total": total},
        "payment_amount": total,
        "steps": [
            {"step_id": "b3.submit"},
            *(
                {"step_id": f"b3.confirm_{lane}", "decision": "allow"}
                for lane in ("A", "B", "C")
            ),
            {"step_id": "b3.release"},
            {"step_id": "b3.payment"},
        ],
        "x402": {
            "network": "mock:test",
            "payment_required": 1,
            "headers_built": 1,
            "status": 200,
            "payment_response": True,
            "verify": 1,
            "settle": 1,
            "transactions": transactions,
        },
    }


def main():
    profiles = sorted(PROFILE_COUNTS)
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawTextHelpFormatter,
        epilog="Usage\n  %(prog)s --profile NAME --out FILE\n  %(prog)s --list",
    )
    parser.add_argument("--list", action="store_true", help="프로필 이름을 정렬해 출력한다.")
    parser.add_argument("--profile", metavar="NAME")
    parser.add_argument("--out", metavar="FILE", type=Path)
    args = parser.parse_args()
    if args.profile is not None and args.profile not in PROFILE_COUNTS:
        parser.error(f"알 수 없는 프로필 {args.profile!r}. 사용 가능한 프로필은 {', '.join(profiles)}이다.")
    if args.list:
        print("\n".join(profiles))
        return
    if args.profile is None or args.out is None:
        parser.error("--profile과 --out을 함께 지정한다.")

    payload = json.dumps(build_feed(args.profile), indent=2) + "\n"
    args.out.write_bytes(payload.encode("utf-8"))


if __name__ == "__main__":
    main()
