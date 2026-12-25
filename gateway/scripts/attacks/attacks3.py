"""S2 lineage isolation and official-run positive control."""

from _runner import run
from tests.test_m3_properties import (
    test_sec_m3_p01_official_s2_still_revokes_observed_lineage,
    test_sec_m3_p01_other_lane_cannot_revoke_lineage,
)


def check_isolation():
    test_sec_m3_p01_official_s2_still_revokes_observed_lineage()
    test_sec_m3_p01_other_lane_cannot_revoke_lineage()


if __name__ == "__main__":
    raise SystemExit(run([("SEC-M3-P01 B-triggered S2 revocation", check_isolation)]))
