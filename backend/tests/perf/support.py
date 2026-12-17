from collections.abc import Callable
from datetime import timedelta
from itertools import combinations
from time import perf_counter
from typing import Any
from uuid import UUID

import httpx

from seeds.reference_dataset import Sample

type Finding = tuple[str, str, tuple[str, ...], float | None, float | None]


def brute_force(rows: list[Sample]) -> set[Finding]:
    """Independent check for a single reference week and default policy."""
    out = set[Finding]()
    for user in {r.user for r in rows}:
        spans = sorted([r for r in rows if r.user == user], key=lambda s: (s.start, s.end, s.id))

        def add(
            code: str,
            group: list[Sample],
            actual: float | None = None,
            limit: float | None = None,
            uid: UUID = user,
        ) -> None:
            out.add((code, str(uid), tuple(str(r.id) for r in group), actual, limit))

        for r in spans:
            if r.role != "Barista":
                add("R1_ROLE_MATCH", [r])
        for a, b in combinations(spans, 2):
            if b.start < a.end:
                add("R2_NO_OVERLAP", [a, b])
                continue
            following = min(
                (r for r in spans if r.start >= a.end), key=lambda r: (r.start, r.end, r.id)
            )
            previous = max(
                (r for r in spans if r.end <= b.start), key=lambda r: (r.end, r.start, r.id)
            )
            if (a == previous or b == following) and b.start - a.end < timedelta(hours=8):
                add("R3_MIN_REST", [a, b], (b.start - a.end).total_seconds() / 3600, 8)
        hours = sum((r.end - r.start).total_seconds() for r in spans) / 3600
        if hours > 42:
            add("R4_WEEKLY_CAP", spans, hours, 42)
    return out


def check_findings(rows: list[dict[str, Any]], expected: set[Finding]) -> None:
    actual = {
        (
            r["rule_code"],
            r["employee_id"],
            tuple(r["shift_slot_ids"]),
            r.get("measured_hours"),
            r.get("limit_hours"),
        )
        for r in rows
    }
    assert len(rows) == len(expected) and actual == expected, (actual, expected)


def measure(
    request: Callable[[], httpx.Response],
    validate: Callable[[httpx.Response], None],
    clock: Callable[[], float] = perf_counter,
) -> list[float]:
    times = []
    for i in range(30):
        started = clock()
        response = request()
        response.read()
        elapsed = clock() - started
        validate(response)
        if i >= 5:
            times.append(elapsed)
    assert len(times) == 25 and max(times) <= 2.0, times
    return times
