import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from typing import Any
from urllib.parse import urlparse

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.db import engine
from app.models.tables import WeeklySchedule
from app.services import holidays

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        urlparse(os.getenv("DATABASE_URL", "")).path != "/shiftflow_test",
        reason="Requires dedicated shiftflow_test database",
    ),
]
API = "/api/v1"


def client_as(prefix: str) -> TestClient:
    from app.main import app

    client = TestClient(app)
    resp = client.post(
        API + "/auth/login",
        json={"email": prefix + "@example.com", "password": os.environ["SEED_ACCOUNT_PASSWORD"]},
    )
    assert resp.status_code == 200, resp.text
    client.headers["X-CSRF-Token"] = client.cookies["shiftflow_csrf"]
    return client


def test_req_sched_04_handoff(monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-AUTH-05, REQ-SCHED-04, REQ-HANDOFF-01, REQ-RULE-01, REQ-REPORT-07."""
    from app.main import app

    monkeypatch.setattr(holidays, "fetch_year", lambda year: None)
    assert TestClient(app).get(API + "/auth/me").status_code == 401
    m, a, b, d, e = map(
        client_as, ["manager.a", "employee.01", "employee.02", "employee.03", "employee.08"]
    )
    weeks = API + "/weekly-schedules"
    assert a.post(weeks, json={}).status_code == 403
    with Session(engine()) as db:
        assert not db.scalar(text("select has_table_privilege('audit_log_entries','UPDATE')"))
        dates = set(db.scalars(select(WeeklySchedule.week_start_date)))
    day = date.today() + timedelta(days=14)
    day += timedelta(days=(6 - day.weekday()) % 7)
    while day in dates:
        day += timedelta(weeks=1)
    body = {"week_start_date": day.isoformat()}
    assert m.post(weeks, json=body, headers={"X-CSRF-Token": "invalid"}).status_code == 403
    resp = m.post(weeks, json=body)
    assert resp.status_code == 201, resp.text
    week = weeks + "/" + resp.json()["id"]
    assert m.post(weeks, json=body).status_code == 409
    assert a.get(week).status_code == 403
    roles = m.get(API + "/job-roles").json()["items"]
    barista = next(r["id"] for r in roles if r["name"] == "Barista")
    slot = m.post(
        week + "/shift-slots",
        json={
            "start_time": f"{day}T08:00:00Z",
            "end_time": f"{day}T16:00:00Z",
            "required_job_role_id": barista,
        },
    )
    assert slot.status_code == 201, slot.text
    sid = slot.json()["id"]
    path = week + "/shift-slots/" + sid
    assert m.post(week + "/open-availability").status_code == 200
    assert e.get(week + "/availability").json()["items"] == []
    assert a.put(path + "/availability", json={"mark": "AVAILABLE"}).status_code == 200

    def assign(client: TestClient) -> dict[str, Any]:
        uid = client.get(API + "/auth/me").json()["id"]
        result = m.put(path + "/assignment", json={"employee_id": uid})
        assert result.status_code == 200, result.text
        return dict(result.json())

    assert assign(e)["validation_findings"][0]["rule_code"] == "R1_ROLE_MATCH"
    assert m.post(week + "/publish").status_code == 422
    assert assign(a)["validation_findings"] == []
    assert m.post(week + "/publish").status_code == 200
    assert b.get(week).json()["shift_slots"] == []
    assert "assigned_employee" not in a.get(week).json()["shift_slots"][0]
    offers = API + "/handoff-offers"
    offer = a.post(offers, json={"shift_slot_id": sid})
    assert offer.status_code == 201, offer.text
    url = offers + "/" + offer.json()["id"]
    assert a.post(offers, json={"shift_slot_id": sid}).status_code == 409
    assert e.post(url + "/claim").status_code == 403
    assert "offering_employee" not in b.get(offers + "/open").json()["items"][0]
    with ThreadPoolExecutor(2) as pool:
        responses = list(pool.map(lambda actor: actor.post(url + "/claim").status_code, [b, d]))
    assert sorted(responses) == [200, 409]
    winner = [b, d][responses.index(200)]
    assert winner.get(week).json()["shift_slots"] == []
    assert m.post(url + "/approve").status_code == 200
    assert m.post(url + "/approve").status_code == 409
    assert a.get(week).json()["shift_slots"] == []
    assert winner.get(week).json()["shift_slots"][0]["id"] == sid
    hours = API + "/hours-summaries/me?week_start=" + str(day)
    assert float(winner.get(hours).json()["row"]["total_assigned_hours"]) == 8
    assert float(a.get(hours).json()["row"]["total_assigned_hours"]) == 0
    assert a.get(API + "/audit-log-entries").status_code == 403
    entries = m.get(API + "/audit-log-entries").json()["items"]
    assert (
        sum(
            x["action"] == "HANDOFF_APPROVED" and x["entity_id"] == offer.json()["id"]
            for x in entries
        )
        == 1
    )
    assert a.post(API + "/auth/logout").status_code == 204
    assert a.get(API + "/auth/me").status_code == 401
