import { test, expect, type Page } from "@playwright/test";

const password = process.env.SEED_ACCOUNT_PASSWORD;

async function follow(page: Page, link: string, account: string) {
  await page.goto(link);
  await page.getByLabel("Work email").fill(account + "@example.com");
  await page.getByLabel("Password", { exact: true }).fill(password!);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page.getByRole("button", { name: "Sign out" })).toBeVisible();
}

test("REQ-RULE-10.5 SCR-27 preserves a staff link through login and protects the catalogue", async ({
  page,
}) => {
  test.skip(
    !password || process.env.SHIFTFLOW_DEMO !== "1",
    "Synthetic local accounts only",
  );
  await follow(page, "/staff/job-roles", "manager.a");
  await expect(page).toHaveURL(/\/staff\/job-roles$/);
  const table = page.getByRole("table", { name: "Job Roles" });
  await expect(table.getByText("Barista", { exact: true })).toBeVisible();
  await expect(
    table.getByRole("columnheader", { name: "Actions" }),
  ).toHaveCount(0);
  await expect(table.getByRole("button")).toHaveCount(0);
  await expect(page.getByLabel("Job Role name")).toHaveCount(0);
  await page.goto("/staff/schedules/not-a-week");
  await expect(page.getByText("Invalid schedule link.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Add shift" })).toHaveCount(0);
  await page.goto("/employee/handoffs/open");
  await expect(page).toHaveURL(/\/staff\/schedules$/);
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(
    page.getByRole("button", { name: "Sign in", exact: true }),
  ).toBeVisible();
  await follow(page, "/staff/job-roles", "employee.01");
  await expect(page).toHaveURL(/\/employee\/schedule$/);
  await expect(table).toHaveCount(0);
  await expect(page.getByRole("link", { name: "Job roles" })).toHaveCount(0);
});

test("REQ-RULE-10 SCR-27 HR creates, renames and toggles a synthetic role", async ({
  page,
}) => {
  test.skip(
    !password || process.env.SHIFTFLOW_KEYBOARD_DEMO !== "1",
    "Use a disposable demo only. Creates one inactive synthetic role.",
  );
  await follow(page, "/staff/job-roles", "hr.admin");
  const field = page.getByLabel("Job Role name");
  const create = page.getByRole("button", { name: "Create Job Role" });
  await field.fill("bARista");
  await create.click();
  await expect(page.getByRole("alert")).toHaveText(
    "A Job Role with this name already exists.",
  );
  await expect(field).toBeFocused();
  const name = "Demo role " + Date.now();
  await field.fill(name);
  await create.click();
  await expect(page.getByText("Job Role created.")).toBeVisible();
  const row = page.getByRole("row").filter({ hasText: name });
  await row.getByRole("button", { name: "Rename" }).click();
  await row.getByLabel("Job Role name").fill(name + " updated");
  await row.getByRole("button", { name: "Save" }).click();
  await expect(row).toContainText("Job Role renamed.");
  await expect(row).toContainText(name + " updated");
  for (const action of ["Deactivate", "Reactivate", "Deactivate"]) {
    await row.getByRole("button", { name: action, exact: true }).click();
    await expect(row.getByRole("status")).toHaveText(
      "Job Role " + action.toLowerCase() + "d.",
    );
  }
  await page.reload();
  await expect(row.getByText("Inactive", { exact: true })).toBeVisible();
});
