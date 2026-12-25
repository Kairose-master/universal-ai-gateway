"""Check that the Cedar fixture suite rejects policy mutations."""

import json
from functools import partial

from _runner import run
import cedarpy
from tests.test_cedar_properties import load_policy_set, runtime_policy, suite_failures


def check_mutation(text):
    assert suite_failures(text), "The Cedar mutation escaped the fixture suite"


def scenarios():
    original = runtime_policy()
    assert not suite_failures(original), "The baseline must pass before evaluating mutations"
    _, names, policies = load_policy_set(original)
    yield "Cedar empty policy set", partial(check_mutation, "")
    for removed in policies:
        kept = {pid: policy for pid, policy in policies.items() if pid != removed}
        policy_set = {"staticPolicies": kept, "templates": {}, "templateLinks": []}
        text = cedarpy.policies_from_json_str(json.dumps(policy_set))
        yield f"Cedar removal of {names[removed]}", partial(check_mutation, text)
    yield "Cedar permit-all replacement", partial(check_mutation, "permit(principal, action, resource);")


if __name__ == "__main__":
    raise SystemExit(run(list(scenarios())))
