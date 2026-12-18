import { test, expect, type Page } from "@playwright/test";
import { dateLabel } from "../src/lib/dates";
import { demoWeek } from "./demo-week";
const password = process.env.SEED_ACCOUNT_PASSWORD;
const preview = process.env.SHIFTFLOW_PREVIEW;
async function snap(page: Page, name: string) {
  if (preview)
    await page.screenshot({
      path: preview + "/" + name + ".png",
      fullPage: true,
    });
}
async function login(p: Page, prefix: string) {
  await p.goto("/login");
  await p.getByLabel("Work email").fill(prefix + "@example.com");
  await p.getByLabel("Password", { exact: true }).fill(password!);
  await p.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(p.getByRole("button", { name: "Sign out" })).toBeVisible();
}
function click(p: Page, name: string) {
  return p.getByRole("button", { name, exact: true }).click();
}
test("REQ-AUTH-13 public privacy notice and narrow screens", async ({
  page,
}) => {
  await page.goto("/login");
  await expect(page.getByLabel("Work email")).toBeVisible();
  await snap(page, "login");
  await page.setViewportSize({ width: 390, height: 844 });
  await snap(page, "mobile-login");
  await page.getByRole("link", { name: "Privacy notice" }).click();
  await expect(page.getByRole("heading", { level: 2 })).toHaveCount(7);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
});
test("REQ-SCHED-04 REQ-HANDOFF-01 REQ-REPORT-07 manager to two employees to approval", async ({
  browser,
}) => {
  test.skip(
    !password || process.env.SHIFTFLOW_DEMO !== "1",
    "Opt into creating a synthetic week on localhost",
  );
  const [manager, a, b, hr] = await Promise.all(
    Array.from({ length: 4 }, () =>
      browser.newPage({ viewport: { width: 1350, height: 840 } }),
    ),
  );
  const errors: string[] = [];
  for (const p of [manager, a, b, hr]) {
    p.on("pageerror", (e) => errors.push(e.message));
    p.on("response", (r) => {
      if (r.status() >= 400 && !r.url().endsWith("/auth/me"))
        errors.push(r.status() + " " + r.url());
    });
  }
  await login(manager, "manager.a");
  await expect(
    manager.getByRole("button", { name: /Create schedule|New week/ }).first(),
  ).toBeVisible();
  if (await manager.getByRole("button", { name: "New week" }).isVisible())
    await click(manager, "New week");
  const start = manager.getByLabel("Week start (Sunday)");
  const day = demoWeek(
    await start.inputValue(),
    await manager
      .getByLabel("Selected week")
      .locator("option")
      .allTextContents(),
  );
  await start.fill(day);
  const weekLabel = "Week of " + dateLabel(day);
  await click(manager, "Create schedule");
  await expect(
    manager.getByLabel("Selected week").locator("option:checked"),
  ).toHaveText(weekLabel);
  await expect(manager).toHaveURL(/\/staff\/schedules\/[a-f0-9-]+$/);
  const scheduleURL = manager.url();
  await manager.reload();
  await click(manager, "Add shift");
  await manager
    .getByRole("combobox", { name: "Job role", exact: true })
    .selectOption({ label: "Barista" });
  await click(manager, "Save shift");
  await click(manager, "Open availability window");
  await expect(
    manager.getByRole("button", { name: "Publish schedule" }),
  ).toBeVisible();
  await login(a, "employee.01");
  async function pick(p: Page) {
    const select = p.getByLabel("Selected week");
    await select.selectOption({ label: weekLabel });
  }
  await pick(a);
  await a.getByRole("link", { name: "Submit availability" }).click();
  await expect(a).toHaveURL(/\/employee\/availability\/[a-f0-9-]+$/);
  const radio = a.getByRole("radio", { name: "Available", exact: true });
  await a.getByRole("radio", { name: "Unavailable", exact: true }).check();
  await expect(a.getByText("Saved", { exact: true })).toBeVisible();
  await radio.check();
  await expect(radio).toBeChecked();
  await expect(a.getByText("Saved", { exact: true })).toBeVisible();
  await a.reload();
  await expect(radio).toBeChecked();
  await click(manager, "Week calendar");
  await manager.getByRole("link", { name: "Responses" }).click();
  await expect(manager).toHaveURL(
    /\/staff\/schedules\/[^/]+\/slots\/[^/]+\/availability\?view=calendar$/,
  );
  const responsesURL = manager.url();
  await manager.reload();
  const roster = manager.getByRole("table", { name: /Availability for/ });
  await expect(
    roster.getByRole("row", { name: /Brannok Ilves Available/ }),
  ).toBeVisible();
  await expect(
    roster.getByRole("row", { name: /Quillon Dray No answer/ }),
  ).toBeVisible();
  await expect(roster.getByText(/Perrin Ashgrove/)).toHaveCount(0);
  await manager.getByRole("link", { name: "Back to schedule" }).click();
  await expect(manager).toHaveURL(scheduleURL + "?view=calendar");
  await click(manager, "Table");
  await manager.getByLabel(/^Assign /).selectOption({ label: "Brannok Ilves" });
  await expect(manager.getByText(/0 unassigned/)).toBeVisible();
  await click(manager, "Publish schedule");
  await expect(manager.getByText("Published", { exact: true })).toBeVisible();
  await snap(manager, "schedule");
  await a.getByRole("link", { name: "Back to my schedule" }).click();
  await pick(a);
  await click(a, "Offer shift");
  await expect(a.getByRole("button", { name: "Offered" })).toBeVisible();
  await login(b, "employee.02");
  await b.getByRole("link", { name: "Handoffs" }).click();
  await b.getByRole("link", { name: "Open offers" }).click();
  await expect(b).toHaveURL(/\/employee\/handoffs\/open$/);
  await b.reload();
  const offers = b.getByRole("table", { name: "Open shift offers" });
  const row = offers
    .getByRole("row")
    .filter({ hasText: dateLabel(day, true) })
    .first();
  await expect(row).toBeVisible();
  await expect(offers).not.toContainText("Brannok Ilves");
  await row.getByRole("button", { name: /Claim Barista/ }).click();
  await expect(b.getByText(/You claimed this shift/)).toBeVisible();
  await expect(row).toHaveCount(0);
  await b.getByRole("link", { name: "My offers and claims" }).click();
  await expect(b.getByText("Claimed", { exact: true }).first()).toBeVisible();
  await manager.getByRole("link", { name: "Handoffs" }).click();
  await manager
    .locator(".line")
    .filter({ hasText: dateLabel(day, true) })
    .filter({ hasText: "Approve" })
    .first()
    .getByRole("button", { name: "Approve", exact: true })
    .click();
  await expect(
    manager.getByRole("button", { name: "Approve", exact: true }),
  ).toHaveCount(0);
  await manager.getByRole("link", { name: "Audit log" }).click();
  await expect(
    manager.locator("summary").filter({ hasText: "Handoff approved" }).first(),
  ).toBeVisible();
  await b.getByRole("link", { name: "My hours" }).click();
  await pick(b);
  await expect(b.getByText("8.00", { exact: true })).toBeVisible();
  await a.reload();
  await pick(a);
  await expect(a.getByText("You have no shifts in this week.")).toBeVisible();
  await login(hr, "hr.admin");
  await expect(hr.getByRole("button", { name: "Save policy" })).toBeVisible();
  await hr.getByRole("link", { name: "Schedules" }).click();
  await hr.getByRole("link", { name: weekLabel, exact: true }).click();
  await expect(hr).toHaveURL(scheduleURL);
  await expect(hr.getByText("Quillon Dray", { exact: true })).toBeVisible();
  await expect(hr.getByRole("button", { name: "New week" })).toHaveCount(0);
  await hr.setViewportSize({ width: 390, height: 844 });
  await snap(hr, "mobile-schedule");
  expect(
    await hr.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  await hr.goto(responsesURL);
  await expect(
    hr.getByRole("table", { name: /Availability for/ }),
  ).toBeVisible();
  await expect(hr.getByLabel(/^Assign /)).toHaveCount(0);
  await a.goto(responsesURL);
  await expect(a).toHaveURL(/\/employee\/schedule$/);
  await expect(a.getByRole("table", { name: /Availability for/ })).toHaveCount(
    0,
  );
  await click(manager, "Sign out");
  await expect(manager.getByRole("button", { name: "Sign in" })).toBeVisible();
  expect(errors).toEqual([]);
  await Promise.all([manager, a, b, hr].map((p) => p.close()));
});
