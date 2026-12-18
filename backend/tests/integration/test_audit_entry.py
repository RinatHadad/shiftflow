"""U2-U5, audit-log design §6.1. Run only against the dedicated test database."""

import json
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, text
from sqlalchemy.orm import Session

from app.core.db import engine
from app.services import workflow
from tests.integration.test_beta import API, client_as
from tests.integration.test_beta import pytestmark as db_marks

pytestmark = db_marks
ENTRY = API + "/audit-log-entries/"
METHODS = ("GET", "PUT", "PATCH", "DELETE")


def snapshot() -> list[tuple[str, str]]:
    with Session(engine()) as db:
        return [
            (str(r.id), r.data)
            for r in db.execute(
                text("SELECT id, to_jsonb(a)::text AS data FROM audit_log_entries a ORDER BY seq")
            )
        ]


@pytest.fixture(scope="module")
def existing_id() -> str:
    if not snapshot():
        with Session(engine()) as db, db.begin():
            workflow.audit(
                db,
                None,
                datetime.now(UTC),
                "SCHEDULE_LOCKED",
                "WEEKLY_SCHEDULE",
                uuid4(),
                previous_status="PUBLISHED",
                new_status="LOCKED",
            )
    return snapshot()[0][0]


def test_nfr_aud_01_3_route_inventory() -> None:
    """Match the complete platform method and path inventory in both directions."""
    from app.main import app

    design = Path(__file__).resolve().parents[3] / ".kiro/specs/platform/design.md"
    table = json.loads(design.read_text().split("```json route_table")[1].split("```")[0])
    routes = {
        f"{method.upper()} {path}": operation
        for path, operations in app.openapi()["paths"].items()
        for method, operation in operations.items()
    }
    assert routes.keys() == table.keys()
    denied = {key for key, spec in table.items() if spec["audit"] == "always_405"}
    assert denied == {method + " " + ENTRY + "{entry_id}" for method in METHODS}
    for route in denied:
        assert "405" in routes[route]["responses"]
        assert "requestBody" not in routes[route]


@pytest.mark.parametrize("method", METHODS)
def test_req_audit_05_8_session_before_csrf(method: str, existing_id: str) -> None:
    """REQ-AUDIT-05.8, 07.8. GET skips CSRF. Malformed JSON must never win."""
    from app.main import app

    with TestClient(app) as client:
        r = client.request(
            method, ENTRY + existing_id, content=b"{", headers={"Content-Type": "application/json"}
        )
        assert r.status_code == 401
        assert r.json()["detail"]["code"] == "UNAUTHENTICATED"


@pytest.mark.parametrize("user", ["employee.01", "manager.a", "hr.admin"])
def test_req_audit_05_3_to_5_and_07_7_entry_unchanged(user: str, existing_id: str) -> None:
    """NFR-AUD-03.1. No existence oracle, request body processing, settle or entry query."""
    before = snapshot()
    queries: list[str] = []

    def record(cursor: object, statement: str, *args: object) -> None:
        queries.append(statement.lower())

    with client_as(user) as client, patch.object(workflow, "settle") as settle:
        client.headers["Content-Type"] = "application/json"
        csrf = client.headers.pop("X-CSRF-Token")
        dialect = engine().dialect
        event.listen(dialect, "do_execute", record)
        try:
            for method in METHODS:
                for identifier in (existing_id, str(uuid4()), "bad-id"):
                    url = ENTRY + identifier
                    if method != "GET":
                        for headers in ({}, {"X-CSRF-Token": "wrong"}):
                            denied = client.request(method, url, headers=headers, content=b"{")
                            assert denied.status_code == 403
                            assert denied.json()["detail"]["code"] == "CSRF_FAILED"
                    r = client.request(
                        method,
                        url,
                        headers={} if method == "GET" else {"X-CSRF-Token": csrf},
                        content=b"{",
                    )
                    assert r.status_code == 405
                    assert r.json() == {
                        "detail": {"code": "METHOD_NOT_ALLOWED", "message": "Method not allowed"}
                    }
        finally:
            event.remove(dialect, "do_execute", record)
        settle.assert_not_called()
    assert queries and all("audit_log_entries" not in sql for sql in queries)
    assert snapshot() == before
