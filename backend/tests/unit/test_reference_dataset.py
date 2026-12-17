from pathlib import Path

import httpx
import pytest

from seeds.reference_dataset import build, email
from tests.perf.support import brute_force, check_findings, measure


def test_nfr_perf_01_1_reference_dataset_has_30_employees_and_200_assigned_slots() -> None:
    """NFR-PERF-01.1"""
    for k in ("clean", "violations"):
        rows = build(k)
        assert len(rows) == len({r.id for r in rows}) == 200
        assert len({r.user for r in rows}) == 30
        assert rows == build(k)


def test_nfr_perf_01_1_clean_variant_has_no_violation_by_independent_brute_force_check() -> None:
    """NFR-PERF-01.1"""
    assert not brute_force(build("clean"))


def test_nfr_perf_01_3_violation_variant_has_all_four_rule_codes() -> None:
    """NFR-PERF-01.3"""
    findings = brute_force(build("violations"))
    assert len(findings) == 4
    assert {v[0] for v in findings} == {
        "R1_ROLE_MATCH",
        "R2_NO_OVERLAP",
        "R3_MIN_REST",
        "R4_WEEKLY_CAP",
    }


def test_nfr_priv_04_1_reference_dataset_emails_use_example_com() -> None:
    """NFR-PRIV-04.1"""
    assert all(email(i).endswith("@example.com") for i in range(30))


def test_nfr_priv_04_2_generator_is_not_called_by_the_entrypoint() -> None:
    """NFR-PRIV-04.2"""
    assert (
        "reference_dataset" not in (Path(__file__).parents[2] / "docker/entrypoint.sh").read_text()
    )


def run_stub(delays: list[float]) -> list[float]:
    ticks = iter([v for i, d in enumerate(delays) for v in (i * 4.0, i * 4.0 + d)])
    return measure(
        lambda: httpx.Response(200, json=[]),
        lambda r: check_findings(r.json(), set()),
        lambda: next(ticks),
    )


def test_support_perf_harness_discards_five_and_checks_twenty_five_measurements() -> None:
    """NFR-PERF-01.1"""
    assert run_stub([3.0] * 5 + [2.0] * 25) == [2.0] * 25


def test_nfr_perf_01_1_harness_fails_when_one_measurement_exceeds_two_seconds() -> None:
    """NFR-PERF-01.1"""
    with pytest.raises(AssertionError):
        run_stub([0.125] * 29 + [2.001])


def test_nfr_perf_01_3_harness_fails_when_the_result_has_fewer_violations_than_the_dataset_holds() -> (
    None
):
    """NFR-PERF-01.3"""
    with pytest.raises(AssertionError):
        check_findings([], brute_force(build("violations")))
