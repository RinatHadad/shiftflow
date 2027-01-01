import { it, expect } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { WeekCalendar } from "../src/components/WeekCalendar";
import type { Schedule } from "../src/api/client";

it("REQ-SCHED-03.6 Saturday overnight belongs to the starting day", () => {
  const week: Schedule = {
    id: "w",
    week_start_date: "2027-01-03",
    business_timezone: "Asia/Jerusalem",
    status: "PUBLISHED",
    shift_slots: [
      {
        id: "s",
        start_date: "2027-01-09",
        start_time: "2027-01-09T20:00Z",
        end_time: "2027-01-10T03:00Z",
        required_job_role: { id: "b", name: "Barista", is_active: true },
        is_holiday_shift: false,
      },
    ],
  };
  render(
    <MemoryRouter>
      <WeekCalendar week={week}>
        {(s) => <span key={s.id}>{s.required_job_role.name}</span>}
      </WeekCalendar>
    </MemoryRouter>,
  );
  expect(
    screen.getByRole("button", { name: "Table" }).getAttribute("aria-pressed"),
  ).toBe("true");
  fireEvent.click(screen.getByRole("button", { name: "Week calendar" }));
  expect(screen.getAllByRole("columnheader")).toHaveLength(7);
  expect(screen.getAllByRole("cell")[6].textContent).toContain(
    "Ends Sunday 05:00",
  );
});
