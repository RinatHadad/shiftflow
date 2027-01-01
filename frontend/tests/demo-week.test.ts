import { expect, it, vi } from "vitest";
import { demoWeek } from "../e2e/demo-week";
import { nextSunday, utc } from "../src/lib/dates";
const zone = "Asia/Jerusalem";

it("REQ-SCHED-05 chooses a demo beyond the lock window even on Saturday", () => {
  vi.useFakeTimers();
  try {
    vi.setSystemTime(new Date("2027-01-02T10:00:00Z"));
    const first = nextSunday([], zone);
    expect(first).toBe("2027-01-03");
    const target = demoWeek(first, []);
    expect(target).toBe("2027-01-17");
    expect(Date.parse(utc(target, "00:00", zone)) - Date.now()).toBeGreaterThan(
      168 * 3600000,
    );
  } finally {
    vi.useRealTimers();
  }
});
it("REQ-SCHED-01 skips previously scheduled demo weeks across a year boundary", () => {
  expect(
    demoWeek("2026-12-20", ["Week of 3 Jan 2027", "Week of 10 Jan 2027"]),
  ).toBe("2027-01-17");
});
