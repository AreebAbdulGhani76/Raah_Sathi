import { expect, test, type Page } from "@playwright/test";

// Made-up accounts from tests/stand_in_api.py.
const PASSWORD = "stand-in-only";

const title = (page: Page) => page.getByRole("heading", { level: 1 });

async function login(page: Page, email: string, password = PASSWORD) {
  await page.getByLabel("Email Address").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Login", exact: true }).click();
}

test("a reviewer decides on a report, and the label follows", async ({ page, request }, info) => {
  const openMenu = async () => {
    if (info.project.name === "mobile")
      await page.getByRole("button", { name: "Open menu" }).click();
  };
  // Text from a rider must never run as code on the reviewer's page.
  const text = `Band hai <img src=x onerror="document.title='hacked'"> ${crypto.randomUUID()}`;
  const sent = await request.post("/api/feedback", {
    data: { issue_type: "route_outdated", route_id: "X-23", description: text },
  });
  const { feedback_id } = await sent.json();

  // The address of a report shows nothing without a login.
  await page.goto(`/reviewer/reports/${feedback_id}`);
  await expect(page.getByRole("heading", { name: "Reviewer Login" })).toBeVisible();
  await expect(page.getByText(text)).toHaveCount(0);
  await login(page, "reviewer@example.test");
  await expect(page.getByText(text)).toBeVisible();
  expect(page.url()).not.toContain("password");
  await expect(page).not.toHaveTitle(/hacked/);
  expect(await page.evaluate(() => document.cookie)).toBe("");
  await expect(page.getByRole("cell", { name: "X-23" }).first()).toBeVisible();

  await page.getByRole("button", { name: "Request Information" }).click();
  await page.getByLabel("Reason and evidence").fill("Kab se band hai?");
  await page.getByRole("button", { name: "Save decision" }).click();
  await expect(page.getByText("Kab se band hai?")).toBeVisible();
  await page.getByRole("button", { name: "Approve" }).click();
  await page.getByLabel("Reason and evidence").fill("Depot se pata kiya");
  await page.getByLabel("Correct value").fill("Band");
  await page.getByRole("button", { name: "Save decision" }).click();
  await expect(page.getByText("This report has a final decision.")).toBeVisible();
  await expect(page.getByText("Kab se band hai?")).toBeVisible();
  await expect(page.getByText("Correct value: Band.")).toBeVisible();

  await page.getByRole("link", { name: "Pending Reports" }).first().click();
  await expect(title(page)).toHaveText("Pending Reports");
  await expect(page.getByRole("status")).toContainText("report");
  await expect(page.getByText(text)).toHaveCount(0); // no longer waiting
  await page.goto("/reviewer/reviewed");
  await page.getByLabel("Route ID").fill("X-23");
  await page.getByRole("button", { name: "Filter" }).click();
  await expect(page.getByText(text)).toBeVisible();

  await page.goto("/reviewer");
  await expect(title(page)).toHaveText("Dashboard");
  await expect(page.getByRole("link", { name: /^\d+ Approved/ })).toBeVisible();
  await expect(page.getByRole("table")).toBeVisible();
  await page.goto("/reviewer/dataset");
  await expect(page.getByText("1,279")).toBeVisible();
  await openMenu();
  await page.getByRole("button", { name: "Logout" }).click();
  await expect(page.getByRole("heading", { name: "Reviewer Login" })).toBeVisible();
  expect((await page.request.get("/api/admin/feedback")).status()).toBe(401);

  // Passengers see the effect, but not the reviewer's note.
  await page.goto("/results?fromStop=Qayoomabad&toStop=Chamra+Chorangi");
  const card = page.getByRole("article", { name: "Route X-23", exact: true });
  await expect(card.getByText("Needs verification", { exact: true })).toBeVisible();
  await expect(page.getByText("Depot se pata kiya")).toHaveCount(0);
});

test("wrong password and an ordinary account are refused", async ({ page }) => {
  await page.goto("/reviewer");
  await login(page, "reviewer@example.test", "wrong");
  const alert = page.locator("main").getByRole("alert");
  await expect(alert).toContainText("email or password is not correct");
  await login(page, "other@example.test");
  await expect(alert).toContainText("not allowed to review");
  await expect(title(page)).toHaveText("Reviewer Login");
});
