import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { dateLabel, utc, addDays, localDay, timeLabel } from "../src/lib/dates";
import { csrf } from "../src/api/client";
import { Findings, SlotInfo } from "../src/components/Common";
const zone = "Asia/Jerusalem";
describe("REQ-SCHED-03 business dates", () => {
  it("converts winter and summer independently of the browser", () => {
    expect(utc("2026-12-20", "08:00", zone)).toBe("2026-12-20T06:00:00.000Z");
    expect(utc("2026-07-05", "08:00", zone)).toBe("2026-07-05T05:00:00.000Z");
    expect(addDays("2026-12-31", 1)).toBe("2027-01-01");
    expect(localDay(new Date("2026-12-31T22:15Z"), zone)).toBe("2027-01-01");
    expect(dateLabel("2027-01-03", true)).toContain("Sun");
    expect(timeLabel("2027-01-03T06:00Z", zone)).toBe("08:00");
  });
  it("rejects skipped and ambiguous local times", () => {
    expect(() => utc("2026-03-27", "02:10", zone)).toThrow(/clock change/);
    expect(() => utc("2026-10-25", "01:10", zone)).toThrow(/clock change/);
  });
  it("renders overnight shifts and a holiday flag", () => {
    render(
      <SlotInfo
        zone={zone}
        slot={{
          id: "one",
          start_date: "2027-01-03",
          start_time: "2027-01-03T18:00Z",
          end_time: "2027-01-04T01:00Z",
          required_job_role: { name: "Barista", id: "b", is_active: true },
          is_holiday_shift: true,
        }}
      />,
    );
    expect(screen.getByText(/Barista · Holiday/)).toBeDefined();
    expect(screen.getByText("20:00 – 03:00 +1d")).toBeDefined();
  });
});
it("REQ-AUTH-05 extracts only the CSRF cookie", () => {
  expect(csrf("fake_shiftflow_csrf=x; shiftflow_csrf=abc_DEF-91; end=2")).toBe(
    "abc_DEF-91",
  );
  expect(csrf("shiftflow_csrf_extra=abc")).toBe("");
});
it("REQ-RULE-06 shows the server finding even if measured and limit round to the same value", () => {
  render(
    <Findings
      people={[{ id: "e", full_name: "Test Person" }]}
      items={[
        {
          employee_id: "e",
          shift_slot_ids: ["slot"],
          rule_code: "R3_MIN_REST",
          measured_hours: 8,
          limit_hours: 8,
        },
      ]}
    />,
  );
  expect(
    screen.getByText(/Test Person · R3_MIN_REST · 8.00 h \/ 8 h/),
  ).toBeDefined();
});
