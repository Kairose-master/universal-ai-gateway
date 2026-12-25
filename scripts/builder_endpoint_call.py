#!/usr/bin/env python3
"""빌더 릴리즈 Endpoint에 채팅 입력을 보낸다."""

import argparse
import http.client
import json
import math
import os
import re
import sys
from contextlib import closing
from urllib.parse import urlsplit

MAX_BODY_BYTES = 1_000_000
RUN_PATH = "/agent/v1/run"
HTTP_ERRORS = {
    401: ("API 키 인증에 실패했다.", "키의 설정, 만료 및 폐기 여부를 확인한다."),
    403: ("이 Agent를 호출할 권한이 없다(scope_denied).", "키의 호출 대상에 이 Agent가 있는지 확인한다."),
    404: ("릴리즈 Endpoint를 찾을 수 없다.", "호출 주소 전체와 릴리즈의 운영 상태를 확인한다."),
    413: ("요청 본문이 서버의 크기 한도를 넘었다.", "입력 내용을 줄인다."),
    422: ("서버가 요청 본문을 처리할 수 없다.", "입력 형식과 Agent가 지원하는 입력을 확인한다."),
    500: ("모델 또는 도구 실행 중 오류가 발생했다.", "빌더의 호출 상세에서 오류를 확인한다."),
}


class ArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        # 파서의 오류에는 사용자가 입력한 값이 섞일 수 있다.
        self.exit(2, "명령줄 인자가 올바르지 않다.\n--help에서 사용법을 확인한다.\n")


def endpoint_address(url):
    if any(char.isspace() or ord(char) < 32 or ord(char) == 127 for char in url):
        raise ValueError
    endpoint = urlsplit(url)
    port = endpoint.port
    if (
        not endpoint.hostname
        or endpoint.username is not None
        or endpoint.fragment
        or endpoint.path != RUN_PATH
        or port == 0
        or not (
            endpoint.scheme == "https"
            or endpoint.scheme == "http" and endpoint.hostname == "127.0.0.1"
        )
    ):
        raise ValueError
    return endpoint


def http_error(status, retry_after):
    if status == 429:
        action = "Retry-After에 지정된 대기 시간을 확인한 뒤 수동으로 다시 호출한다."
        if re.fullmatch(r"[0-9]+", retry_after):
            action = f"Retry-After에 따라 {retry_after}초 뒤 수동으로 다시 호출한다."
        return "호출 빈도 한도를 넘었다.", action
    return HTTP_ERRORS.get(
        status,
        (f"서버가 HTTP {status} 상태로 응답했다.", "빌더에서 호출 주소와 호출 상세를 확인한다."),
    )


def main():
    key = os.environ.get("AGENTFLOW_API_KEY", "")

    def redact(text):
        return text.replace(key, "[가림]") if key else text

    def fail(code, cause, action):
        print(redact(f"{cause}\n{action}"), file=sys.stderr)
        return code

    parser = ArgumentParser(
        description=__doc__,
        usage="%(prog)s --url URL (--input TEXT | --input-file PATH) [--timeout SEC] [--json]",
        allow_abbrev=False,
    )
    parser.add_argument("--url", required=True, help="빌더에서 복사한 호출 주소 전체")
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--input", help="채팅 입력 문자열")
    inputs.add_argument("--input-file", help="채팅 입력을 읽을 UTF-8 파일")
    parser.add_argument("--timeout", type=float, default=60, help="네트워크 제한 시간(초, 기본 60)")
    parser.add_argument("--json", action="store_true", help="답변을 text 필드가 있는 JSON으로 출력")
    args = parser.parse_args()

    if not key.strip():
        return fail(2, "AGENTFLOW_API_KEY가 설정되지 않았다.", "환경 변수 AGENTFLOW_API_KEY에 API 키를 설정한다.")
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        return fail(2, "제한 시간이 올바르지 않다.", "--timeout에 양의 초 값을 입력한다.")
    try:
        endpoint = endpoint_address(args.url)
    except ValueError:
        return fail(2, "허용되지 않는 호출 주소다.", "HTTPS 호출 주소 또는 로컬 시험용 http://127.0.0.1 호출 주소를 입력한다.")

    too_large = ("요청 본문이 1 MB를 넘었다.", "입력 내용을 줄인다.")
    try:
        input_value = args.input
        if args.input_file is not None:
            with open(args.input_file, "rb") as source:
                data = source.read(MAX_BODY_BYTES + 1)
            if len(data) > MAX_BODY_BYTES:
                return fail(2, *too_large)
            input_value = data.decode("utf-8")
        body = json.dumps(
            {"input_value": input_value, "input_type": "chat", "output_type": "chat"},
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
    except (OSError, UnicodeError, ValueError):
        return fail(2, "입력을 UTF-8로 읽을 수 없다.", "입력 문자열 또는 입력 파일의 경로와 인코딩을 확인한다.")
    if len(body) > MAX_BODY_BYTES:
        return fail(2, *too_large)

    connection = http.client.HTTPSConnection if endpoint.scheme == "https" else http.client.HTTPConnection
    target = endpoint.path
    if endpoint.query:
        target += "?" + endpoint.query
    try:
        with closing(connection(endpoint.hostname, endpoint.port, timeout=args.timeout)) as client:
            client.request("POST", target, body, {"x-api-key": key, "Content-Type": "application/json"})
            with client.getresponse() as response:
                if not 200 <= response.status < 300:
                    return fail(1, *http_error(response.status, response.getheader("Retry-After", "")))
                raw = response.read()
    except (OSError, http.client.HTTPException, ValueError, OverflowError):
        return fail(1, "Endpoint 요청을 완료할 수 없다.", "호출 주소, 키 설정 및 제한 시간을 확인한다.")

    try:
        answer = json.loads(raw)["outputs"][0]["outputs"][0]["results"]["message"]["text"]
    except (ValueError, KeyError, IndexError, TypeError, RecursionError):
        answer = None
    if not isinstance(answer, str) or not answer.strip():
        return fail(1, "응답 본문이 비어 있다.", "플로우의 출력 카드 연결을 확인하고 Playground에서 같은 입력을 실행한다.")

    answer = redact(answer)
    print(json.dumps({"text": answer}, ensure_ascii=True) if args.json else answer.encode("utf-8", "replace").decode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
