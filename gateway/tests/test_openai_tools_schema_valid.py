"""SEC-CONTRACT-P02·CHK-ARGS: OpenAI 함수 정의와 인자 스키마의 형식을 확인한다."""

import json
from collections import Counter
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

TOOLS_JSON = Path(__file__).resolve().parents[1] / "adapters/openai_tools.json"


@pytest.fixture(scope="module")
def openai_functions():
    return [entry["function"] for entry in json.loads(TOOLS_JSON.read_text(encoding="utf-8"))]


def test_sec_contract_p02_openai_function_names_are_unique(openai_functions):
    """SEC-CONTRACT-P02: OpenAI 함수 이름은 목록에서 한 번씩 등장한다."""
    counts = Counter(function["name"] for function in openai_functions)
    duplicates = sorted(name for name, count in counts.items() if count > 1)
    assert not duplicates, f"중복 함수 이름: {duplicates}"


def test_chk_args_openai_parameters_are_object_schemas(openai_functions):
    """CHK-ARGS: OpenAI 함수의 parameters는 유효한 객체 스키마다."""
    for function in openai_functions:
        parameters = function["parameters"]
        assert isinstance(parameters, dict), function["name"]
        assert parameters.get("type") == "object", function["name"]
        try:
            Draft202012Validator.check_schema(parameters)
        except SchemaError as error:
            pytest.fail(f"{function['name']}: {error.message}")


def test_chk_args_openai_required_names_are_declared_properties(openai_functions):
    """CHK-ARGS: OpenAI 함수의 required 항목은 모두 properties에 선언된다."""
    for function in openai_functions:
        parameters = function["parameters"]
        undeclared = set(parameters.get("required", [])) - parameters.get("properties", {}).keys()
        assert not undeclared, f"{function['name']}: {sorted(undeclared)}"


def test_chk_args_openai_parameters_declare_additional_properties(openai_functions):
    """CHK-ARGS: 각 OpenAI 함수는 parameters에 additionalProperties를 명시한다."""
    missing = [
        function["name"]
        for function in openai_functions
        if "additionalProperties" not in function["parameters"]
    ]
    assert not missing, f"additionalProperties 누락: {missing}"
