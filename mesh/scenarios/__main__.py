"""녹화에 사용할 메시 시나리오 목록을 출력한다."""

import argparse
import json


SCENARIOS = {
    "a2_decision": "주인별 회의 수락과 거절을 게시한다.",
    "a4_protect": "공용 기록을 보호하고 철회한다.",
    "b1_handoff": "교대와 휴가에 따른 업무 인계를 기록한다.",
    "b2_deal": "희망 가격을 개인 노드에 두고 거래 제안의 수락과 거절을 게시한다.",
    "b4_care": "돌봄 방문 일정과 수령 여부를 게시한다.",
    "b5_notice": "팀 상태를 게시하고 허용 목록의 대화방에 모의 발송한다.",
    "m10_message": "비서 사이에 서명된 메시지를 보내고 수신을 확인한다.",
    "m9_plaza": "광장에 프로필을 게시하고 전원 서명으로 모임을 제안한다.",
}


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m mesh.scenarios")
    parser.add_argument("--list", action="store_true", required=True, help="시나리오 목록을 출력한다")
    parser.add_argument("--json", action="store_true", help="목록을 JSON으로 출력한다")
    args = parser.parse_args()

    if args.json:
        rows = [
            {"name": name, "description": description}
            for name, description in sorted(SCENARIOS.items())
        ]
        print(json.dumps(rows, ensure_ascii=False))
    else:
        for name, description in sorted(SCENARIOS.items()):
            print(f"{name}\t{description}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
