"""NFR-PERF-01. Opt in with scripts/verify-perf.sh on loopback only."""

import os

import httpx
import pytest

from seeds.reference_dataset import build, load

from .support import brute_force, check_findings, measure

pytestmark = pytest.mark.perf


@pytest.mark.parametrize(
    ("variant", "action"),
    [("clean", "validation"), ("violations", "validation"), ("violations", "publish")],
)
def test_nfr_perf_01_reference_requests(variant: str, action: str) -> None:
    """NFR-PERF-01.1, NFR-PERF-01.2, NFR-PERF-01.3, REQ-SCHED-10.2"""
    if os.environ.get("SHIFTFLOW_PERF") != "1":
        pytest.skip("Use scripts/verify-perf.sh")
    week = load(variant)
    path = f"/weekly-schedules/{week}"
    expected = brute_force(build(variant))
    with httpx.Client(
        base_url="http://127.0.0.1:18083/api/v1", timeout=8, trust_env=False
    ) as client:
        signed = client.post(
            "/auth/login",
            json={
                "email": "manager.a@example.com",
                "password": os.environ["SEED_ACCOUNT_PASSWORD"],
            },
        )
        signed.raise_for_status()
        client.headers["X-CSRF-Token"] = client.cookies["shiftflow_csrf"]
        publish = action == "publish"

        def send() -> httpx.Response:
            return (
                client.post(path + "/publish", json={})
                if publish
                else client.get(path + "/validation")
            )

        def verify(r: httpx.Response) -> None:
            assert r.status_code == (422 if publish else 200)
            body = r.json()
            if publish:
                assert body["detail"]["code"] == "RULE_VIOLATION"
            check_findings(
                body["detail"]["violations"] if publish else body["validation_findings"], expected
            )

        times = measure(send, verify)
        assert client.get(path).json()["status"] == "OPEN_FOR_AVAILABILITY"
        print(
            f"{variant}/{action} findings={len(expected)} milliseconds="
            + ",".join(f"{s * 1000:.2f}" for s in times)
        )
