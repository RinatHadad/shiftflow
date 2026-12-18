import { test, expect, type Page, type Locator } from "@playwright/test";
import { dateLabel } from "../src/lib/dates";
import { demoWeek } from "./demo-week";

const control = "a[href],button,input,textarea,select,summary,[tabindex]";
const password = process.env.SEED_ACCOUNT_PASSWORD;
const button = (p: Page, name: string) =>
  p.getByRole("button", { name, exact: true });

async function tabTo(p: Page, target: Locator) {
  await expect(target).toBeVisible();
  await expect(target).toBeEnabled();
  const limit = (await p.locator(control).count()) * 2 + 10;
  for (let i = 0; i < limit; i++) {
    if (await target.evaluate((el) => el === document.activeElement)) return;
    await p.keyboard.press("Tab");
  }
  throw new Error("Tab did not reach " + target.toString());
}
async function activate(p: Page, target: Locator | string) {
  await tabTo(p, typeof target === "string" ? button(p, target) : target);
  await p.keyboard.press("Enter");
}
const visit = (p: Page, name: string) =>
  activate(p, p.getByRole("link", { name, exact: true }));

// Estimate contrast against the closest opaque ancestor for an offset outline.
// The manual check still needs to cover adjacent borders, gradients and clipping.
function luminance(rgb: string) {
  const [r, g, b] = (rgb.match(/\d+/g) ?? []).map((s) => {
    const v = Number(s) / 255;
    return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

// Traverse with real Tab events. Explicit focus() would hide unreachable controls.
async function inspect(p: Page) {
  const inputs = p.locator("input,select,textarea");
  for (const field of await inputs.all()) {
    const label = await field.evaluate((el: HTMLInputElement) => {
      const node = el.labels?.[0];
      if (
        !node ||
        !node.getClientRects().length ||
        getComputedStyle(node).visibility !== "visible"
      )
        return "";
      const copy = node.cloneNode(true) as HTMLElement;
      copy
        .querySelectorAll("select,input,textarea")
        .forEach((child) => child.remove());
      return copy.textContent?.trim();
    });
    expect(label, "Visible English label for " + field.toString()).toMatch(
      /[a-z]/i,
    );
  }
  const controls = p.locator(control).filter({ visible: true });
  const expected = await controls.evaluateAll((els) =>
    els
      .map((el, i) => (el.matches(":disabled") ? -1 : i))
      .filter((i) => i >= 0),
  );
  let minContrast = Infinity;
  // Each native radio group has a single Tab stop. Check the other choices
  // with arrow keys in the availability journey below.
  const arrowOnly = await controls.evaluateAll((els) =>
    els.flatMap((el, i) => {
      if (!(el instanceof HTMLInputElement) || el.type !== "radio") return [];
      const group = els.filter(
        (c) =>
          c instanceof HTMLInputElement &&
          c.type === "radio" &&
          c.name === el.name,
      );
      return el === (group.find((c) => c.matches(":checked")) ?? group[0])
        ? []
        : [i];
    }),
  );
  const remaining = new Set(expected.filter((i) => !arrowOnly.includes(i)));
  for (const i of expected)
    await expect(controls.nth(i)).toHaveAccessibleName(/\S/);
  for (let i = 0; i < expected.length * 2 + 12 && remaining.size; i++) {
    await p.keyboard.press("Tab");
    const focused = await controls.evaluateAll((els) => {
      const el = document.activeElement;
      if (!el || el === document.body) return null;
      const css = getComputedStyle(el);
      let background = "rgb(255, 255, 255)";
      for (let node = el.parentElement; node; node = node.parentElement) {
        const color = getComputedStyle(node).backgroundColor;
        if (color.startsWith("rgb(")) {
          background = color;
          break;
        }
      }
      return {
        index: els.findIndex((candidate) => candidate === el),
        element:
          el.tagName + "/" + el.getAttribute("type") + "/" + el.className,
        style: css.outlineStyle,
        width: parseFloat(css.outlineWidth),
        color: css.outlineColor,
        background,
      };
    });
    if (!focused) continue;
    expect(focused.style, JSON.stringify(focused)).not.toBe("none");
    expect(focused.width).toBeGreaterThanOrEqual(2);
    expect(focused.color).not.toBe("rgba(0, 0, 0, 0)");
    const x = luminance(focused.color),
      y = luminance(focused.background);
    const ratio = (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
    expect(ratio, JSON.stringify(focused)).toBeGreaterThanOrEqual(3);
    minContrast = Math.min(minContrast, ratio);
    remaining.delete(focused.index);
  }
  expect([...remaining], "Unreachable control indexes on " + p.url()).toEqual(
    [],
  );
  await p.keyboard.press("Shift+Tab");
  console.log(
    new URL(p.url()).pathname,
    expected.length - arrowOnly.length,
    "named Tab stops reached, minimum contrast",
    minContrast.toFixed(2),
  );
}

async function login(p: Page, account: string) {
  await p.goto("/login");
  await tabTo(p, p.getByLabel("Work email"));
  await p.keyboard.type(account + "@example.com");
  await tabTo(p, p.getByLabel("Password", { exact: true }));
  await p.keyboard.type(password!);
  await activate(p, "Sign in");
  await expect(button(p, "Sign out")).toBeVisible();
}

async function selectWeek(p: Page, week: string) {
  const select = p.getByLabel("Selected week");
  await expect(select.locator("option").filter({ hasText: week })).toHaveCount(
    1,
  );
  const index = (await select.locator("option").allTextContents()).indexOf(
    week,
  );
  await tabTo(p, select);
  await p.keyboard.press("Home");
  for (let i = 0; i < index; i++) await p.keyboard.press("ArrowDown");
  await expect(select.locator("option:checked")).toHaveText(week);
}

test("NFR-ACC-01.1 NFR-ACC-02.1 NFR-ACC-03.1 public controls, labels and focus", async ({
  page,
}) => {
  await page.goto("/login");
  await expect(page.getByLabel("Work email")).toBeVisible();
  await inspect(page);
  await visit(page, "Privacy notice");
  await expect(page.getByRole("heading", { level: 2 })).toHaveCount(7);
  await inspect(page);
  await page.goto("/missing-route");
  await expect(page.getByText("Page not found")).toBeVisible();
  await inspect(page);
});

test("NFR-ACC-01.2 keyboard-only scheduling, handoff, override, audit and HR policy", async ({
  browser,
}) => {
  test.skip(
    !password || process.env.SHIFTFLOW_KEYBOARD_DEMO !== "1",
    "Use a disposable synthetic stack only. This scenario saves a policy and restores it.",
  );
  const [m, a, b, hr] = await Promise.all(
    Array.from({ length: 4 }, () => browser.newPage({ locale: "en-US" })),
  );
  const weekPicker = m.getByLabel("Selected week");
  await login(m, "manager.a");
  await expect(
    m.getByRole("button", { name: /Create schedule|New week/ }).first(),
  ).toBeVisible();
  if (await button(m, "New week").isVisible()) await activate(m, "New week");
  const start = m.getByLabel("Week start (Sunday)");
  const day = demoWeek(
    await start.inputValue(),
    await weekPicker.locator("option").allTextContents(),
  );
  const week = "Week of " + dateLabel(day);
  await inspect(m);
  await tabTo(m, start);
  // Chrome can use the OS date order even with a browser locale. Probe the first segment.
  await m.keyboard.press("ArrowLeft");
  await m.keyboard.press("ArrowLeft");
  const [year, month, date] = day.split("-");
  const originalDate = await start.inputValue();
  await m.keyboard.press("ArrowUp");
  const probe = await start.inputValue();
  await m.keyboard.press("ArrowDown");
  const order =
    probe.slice(0, 4) !== originalDate.slice(0, 4)
      ? year + month + date
      : probe.slice(5, 7) !== originalDate.slice(5, 7)
        ? month + date + year
        : date + month + year;
  await m.keyboard.type(order);
  await expect(start).toHaveValue(day);
  await activate(m, "Create schedule");
  await expect(weekPicker.locator("option:checked")).toHaveText(week);
  await activate(m, "Add shift");
  const role = m.getByRole("combobox", { name: "Job role", exact: true });
  await expect(
    role.locator("option").filter({ hasText: "Barista" }),
  ).toHaveCount(1);
  await inspect(m);
  await tabTo(m, role);
  await m.keyboard.press("b");
  await expect(role.locator("option:checked")).toHaveText("Barista");
  await activate(m, "Save shift");
  await activate(m, "Open availability window");
  await expect(button(m, "Publish schedule")).toBeVisible();
  await login(a, "employee.01");
  await selectWeek(a, week);
  await visit(a, "Submit availability");
  const available = a.getByRole("radio", { name: "Available", exact: true });
  await expect(available).toBeVisible();
  await inspect(a);
  await tabTo(a, available);
  await a.keyboard.press("Space");
  await expect(available).toBeChecked();
  await expect(a.getByText("Saved", { exact: true })).toBeVisible();
  await a.keyboard.press("ArrowRight");
  await expect(
    a.getByRole("radio", { name: "Unavailable", exact: true }),
  ).toBeChecked();
  await expect(
    a.getByRole("radio", { name: "Unavailable", exact: true }),
  ).toBeFocused();
  await expect(a.getByText("Saved", { exact: true })).toBeVisible();
  await a.keyboard.press("ArrowLeft");
  await expect(available).toBeChecked();
  await expect(available).toBeFocused();
  await expect(a.getByText("Saved", { exact: true })).toBeVisible();
  await visit(m, "Responses");
  await expect(
    m.getByRole("row", { name: /Brannok Ilves Available/ }),
  ).toBeVisible();
  await inspect(m);
  await visit(m, "Back to schedule");
  const assign = m.getByLabel(/^Assign /);
  await tabTo(m, assign);
  await m.keyboard.press("b");
  await expect(m.getByText(/0 unassigned/)).toBeVisible();
  await activate(m, "Publish schedule");
  await expect(m.getByText("Published", { exact: true })).toBeVisible();
  await visit(a, "Handoffs");
  await expect(
    a.getByRole("heading", { name: "Handoffs", exact: true }),
  ).toBeVisible();
  await visit(a, "My schedule");
  await selectWeek(a, week);
  await activate(a, "Offer shift");
  await expect(button(a, "Offered")).toBeVisible();
  await login(b, "employee.02");
  await visit(b, "Handoffs");
  await visit(b, "Open offers");
  const row = (p: Page, name: string) =>
    p
      .locator(".line")
      .filter({ hasText: dateLabel(day, true) })
      .getByRole("button", { name, exact: true })
      .first();
  const claim = b
    .getByRole("row")
    .filter({ hasText: dateLabel(day, true) })
    .getByRole("button", { name: /Claim Barista/ })
    .first();
  await expect(claim).toBeVisible();
  await inspect(b);
  await activate(b, claim);
  await expect(b.getByText(/You claimed this shift/)).toBeVisible();
  await visit(b, "My offers and claims");
  await expect(b.getByText("Claimed", { exact: true }).first()).toBeVisible();
  await visit(m, "Handoffs");
  await expect(row(m, "Approve")).toBeVisible();
  await inspect(m);
  await activate(m, row(m, "Approve"));
  await expect(row(m, "Approve")).toHaveCount(0);
  await visit(b, "My hours");
  await selectWeek(b, week);
  await expect(b.getByText("8.00", { exact: true })).toBeVisible();
  await inspect(b);
  await visit(m, "Schedules");
  await visit(m, week);
  await expect(assign.locator("option:checked")).toHaveText("Quillon Dray");
  await tabTo(m, assign);
  await m.keyboard.press("p");
  await activate(
    m,
    m.locator("summary").filter({ hasText: "Apply emergency override" }),
  );
  await inspect(m);
  const reason = "Synthetic coverage exception for keyboard verification";
  await tabTo(m, m.getByLabel(/Operational justification/));
  await m.keyboard.type(reason);
  await tabTo(m, m.getByRole("checkbox", { name: /I confirm/ }));
  await m.keyboard.press("Space");
  await activate(m, "Confirm override");
  await expect(assign.locator("option:checked")).toHaveText(/Perrin Ashgrove/);
  await visit(m, "Audit log");
  const audit = m
    .locator("summary")
    .filter({ hasText: "Emergency override" })
    .first();
  await activate(m, audit);
  const details = audit.locator("..").locator("pre");
  await expect(details).toContainText(reason);
  await expect(details).toContainText("previous_employee_id");
  await inspect(m);
  await visit(m, "Weekly hours");
  await selectWeek(m, week);
  await expect(
    m.getByRole("row", { name: /Perrin Ashgrove Override 8\.00/ }),
  ).toBeVisible();
  await inspect(m);
  await login(hr, "hr.admin");
  const rest = hr.getByLabel(/Minimum rest/);
  await expect(rest).toBeVisible();
  await inspect(hr);
  const original = Number(await rest.inputValue());
  async function update(key: string, value: number) {
    await tabTo(hr, rest);
    await hr.keyboard.press(key);
    await expect(rest).toHaveValue(String(value));
    const saved = hr.waitForResponse(
      (r) =>
        r.request().method() === "PUT" &&
        r.url().endsWith("/scheduling-policy"),
    );
    await activate(hr, "Save policy");
    expect((await saved).ok()).toBe(true);
    await expect(hr.getByText("Policy saved.")).toBeVisible();
    await expect(rest).toHaveValue(String(value));
  }
  await update(
    original < 24 ? "ArrowUp" : "ArrowDown",
    original < 24 ? original + 1 : original - 1,
  );
  await update(original < 24 ? "ArrowDown" : "ArrowUp", original);
  await visit(hr, "Job roles");
  await expect(button(hr, "Create Job Role")).toBeVisible();
  await expect(button(hr, "Rename").first()).toBeVisible();
  await inspect(hr);
  await visit(hr, "Team");
  await expect(hr.getByRole("checkbox").first()).toBeVisible();
  await inspect(hr);
  await activate(hr, "Sign out");
  await expect(button(hr, "Sign in")).toBeVisible();
  await Promise.all([m, a, b, hr].map((p) => p.close()));
});
