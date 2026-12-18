import { afterEach, expect, it, vi } from "vitest";
import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import { QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { cache } from "../src/api/client";
import { Availability, Responses } from "../src/pages/Availability";
import { OpenOffers } from "../src/pages/Operations";
import { JobRoles } from "../src/pages/JobRoles";
import { SchedulePage } from "../src/pages/Schedule";
import type { ReactElement } from "react";

const week = "11111111-1111-4111-a111-111111111111";
const id = "22222222-2222-4222-a222-222222222222";
const role = { id: "r", name: "Barista", is_active: true };
const zone = "Asia/Jerusalem";
const slot = {
  id,
  start_date: "2027-01-03",
  start_time: "2027-01-03T06:00Z",
  end_time: "2027-01-03T14:00Z",
  required_job_role: role,
  is_holiday_shift: true,
};
const staff = {
  id: "m",
  full_name: "Manager",
  system_role: "SHIFT_MANAGER",
} as const;
const response = (data: unknown, status = 200) =>
  Response.json(data, { status });
const conflict = (message: string) => response({ detail: { message } }, 409);

function open(
  element: ReactElement,
  handler: (url: string, options: RequestInit) => Response,
) {
  const fetch = vi.fn(handler);
  vi.stubGlobal("fetch", fetch);
  render(
    <QueryClientProvider client={cache}>
      <MemoryRouter initialEntries={["/" + week + "/" + id]}>
        <Routes>
          <Route path="/:scheduleId/:slotId" element={element} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
  return fetch;
}
afterEach(() => {
  cleanup();
  cache.clear();
  vi.unstubAllGlobals();
});

it("REQ-SCHED-17.1, 17.6 the slot roster is read-only and includes deactivated and missing answers", async () => {
  const employees = ["AVAILABLE", "UNAVAILABLE", null].map((mark, i) => ({
    employee_id: String(i),
    full_name: "Employee " + i,
    is_active: i !== 1,
    mark,
  }));
  open(<Responses />, (url) =>
    url.endsWith("/availability-submissions")
      ? response({ items: employees })
      : response({ shift_slots: [slot], business_timezone: zone }),
  );
  const table = await screen.findByRole("table", {
    name: /Availability for.*Barista/,
  });
  for (const name of [
    /Employee 0 Available/,
    /Employee 1 · Deactivated Unavailable/,
    /Employee 2 No answer/,
  ]) {
    expect(within(table).getByRole("row", { name })).toBeTruthy();
  }
  expect(screen.queryAllByRole("button")).toHaveLength(0);
  expect(screen.getByRole("link").getAttribute("href")).toBe(
    "/staff/schedules/" + week,
  );
});

it("REQ-SCHED-17.4 a draft roster explains the closed window", async () => {
  open(<Responses />, (url) =>
    url.endsWith("/availability-submissions")
      ? conflict("Conflict")
      : response({ shift_slots: [slot] }),
  );
  expect(await screen.findByText("Availability is not open yet")).toBeTruthy();
  expect(screen.queryByRole("table")).toBeNull();
});

it("REQ-SCHED-17 an unrelated slot link never fetches a roster", async () => {
  const fetch = open(<Responses />, () => response({ shift_slots: [] }));
  expect(await screen.findByText(/Shift not found/)).toBeTruthy();
  expect(fetch).toHaveBeenCalledTimes(1);
});

it("REQ-SCHED-07.9, 08.4 preselect my mark, send the change and refetch after closure", async () => {
  const fetch = open(<Availability />, (_, opts) =>
    opts.method === "PUT"
      ? conflict("Conflict")
      : response({
          business_timezone: zone,
          items: [{ ...slot, my_mark: "UNAVAILABLE" }],
        }),
  );
  const group = await screen.findByRole("group", { name: /Barista.*Holiday/ });
  expect(
    within(group).getByRole("radio", { name: "Unavailable", checked: true }),
  ).toBeTruthy();
  fireEvent.click(within(group).getByRole("radio", { name: "Available" }));
  expect(
    await screen.findByText("The availability window is closed."),
  ).toBeTruthy();
  expect(screen.queryByRole("radio")).toBeNull();
  await waitFor(() => expect(fetch).toHaveBeenCalledTimes(3));
  expect(fetch.mock.calls[1][0]).toMatch(
    "/weekly-schedules/" + week + "/shift-slots/" + id + "/availability",
  );
  expect(fetch.mock.calls[1][1]).toMatchObject({
    method: "PUT",
    body: JSON.stringify({ mark: "AVAILABLE" }),
  });
});

it("REQ-HANDOFF-04.7, 05.2 open offers hide the owner and refresh on a competing claim", async () => {
  let claimed = false;
  open(<OpenOffers />, (url) => {
    if (url.endsWith("/claim")) {
      claimed = true;
      return conflict("Already claimed.");
    }
    if (url.endsWith("/open"))
      return response({
        items: claimed
          ? []
          : [
              {
                id: "o",
                shift_slot: slot,
                offering_employee: { full_name: "Hidden name" },
              },
            ],
      });
    return response({ business_timezone: zone });
  });
  const button = await screen.findByRole("button", {
    name: /Claim Barista.*08:00/,
  });
  expect(document.body.textContent).not.toContain("Hidden name");
  expect(button.getAttribute("aria-label")).not.toContain("Hidden name");
  fireEvent.click(button);
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(await screen.findByText(/No open offers/)).toBeTruthy();
});

it("REQ-RULE-11.2 HR sees the count on the blocked role and it stays active", async () => {
  const message = "Job Role is required by 2 future Shift Slots.";
  open(<JobRoles actor={{ ...staff, system_role: "HR_ADMIN" }} />, (url) =>
    url.endsWith("/deactivate")
      ? conflict(message)
      : response({ items: [role] }),
  );
  const row = await screen.findByRole("row", { name: /Barista Active/ });
  fireEvent.click(within(row).getByRole("button", { name: "Deactivate" }));
  expect((await within(row).findByRole("alert")).textContent).toBe(message);
  expect(within(row).getByText("Active")).toBeTruthy();
});

it("REQ-SCHED-14 a staff link opens its week even outside the first page", async () => {
  open(<SchedulePage actor={staff} />, (url) => {
    if (url.endsWith("/weekly-schedules"))
      return response({
        items: [{ id: "other", week_start_date: "2028-01-02" }],
        page: 1,
        total: 51,
        page_size: 50,
      });
    if (url.endsWith("/" + week))
      return response({
        id: week,
        week_start_date: "2027-01-03",
        status: "DRAFT",
        shift_slots: [],
        business_timezone: zone,
      });
    return response({ items: [] });
  });
  const picker = await screen.findByRole("combobox", { name: "Selected week" });
  await waitFor(() => expect((picker as HTMLSelectElement).value).toBe(week));
  expect(
    (
      (await screen.findByRole("button", {
        name: "Open availability window",
      })) as HTMLButtonElement
    ).disabled,
  ).toBe(true);
});
