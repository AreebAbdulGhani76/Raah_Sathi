import { expect, test, type Page } from "@playwright/test";
import { EXAMPLES } from "../src/lib/examples";

async function search(page: Page, from: string, to: string) {
  await page.getByRole("combobox", { name: "From" }).fill(from);
  await page.getByRole("combobox", { name: "To" }).fill(to);
  await page.getByRole("combobox", { name: "To" }).press("Escape");
  await page.getByRole("button", { name: "Find Routes" }).click();
}

const title = (page: Page) => page.getByRole("heading", { level: 1 });

/** Nothing may stick out sideways, and everything that can be pressed needs a name. */
async function expectSoundLayout(page: Page) {
  const problems = await page.evaluate(() => {
    const found: string[] = [];
    if (document.documentElement.scrollWidth > document.documentElement.clientWidth)
      found.push("page scrolls sideways");
    for (const e of document.querySelectorAll<HTMLElement>("button, a, input, select, textarea")) {
      const labels = (e as HTMLInputElement).labels;
      if (!e.innerText?.trim() && !labels?.length) found.push(`no name: ${e.outerHTML}`);
      const box = e.getBoundingClientRect();
      const isTarget = e.matches("button, input:not([type=radio]), select, textarea");
      if (isTarget && box.height > 0 && box.height < 44) found.push(`too small: ${e.outerHTML}`);
    }
    return found;
  });
  expect(problems).toEqual([]);
}

test("one transfer, from the search to every step", async ({ page }) => {
  await page.goto("/");
  await expect(title(page)).toHaveText("Find Your Bus Route in Karachi");
  await expect(page.getByText("563")).toBeVisible();
  await expectSoundLayout(page);
  await search(page, "malir halt", "keamari");
  await expect(title(page)).toHaveText("Available Routes");
  await expect(page.getByRole("heading", { name: "One Transfer" })).toBeVisible();
  const card = page.getByRole("article", { name: "Route Muslim, then W-11" });
  await expect(card.getByText("Change at Tower")).toBeVisible();
  await expect(card.getByText("Dataset-listed", { exact: true })).toBeVisible();
  await expect(card.getByText(/Nobody has confirmed/)).toBeHidden();
  await card.getByText("Why this status?").click();
  await expect(card.getByText(/Nobody has confirmed/)).toBeVisible();
  await expect(page.getByText(/This is not confirmed/)).toBeVisible();
  await expectSoundLayout(page);

  await card.getByRole("link", { name: "View Journey" }).click();
  // Sharing or reloading the address gives the same journey.
  for (const again of [false, true]) {
    if (again) await page.reload();
    await expect(title(page)).toContainText("Keamari");
    await expect(page.getByText("Get off Route Muslim, board Route W-11")).toBeVisible();
    await expect(page.getByText(/Nobody has confirmed/)).toBeVisible();
  }
  await expectSoundLayout(page);
  await page.getByRole("link", { name: "Back to Results" }).click();
  await expect(title(page)).toHaveText("Available Routes");
});

test("a direct bus", async ({ page }) => {
  await page.goto("/results?fromStop=Qayoomabad&toStop=Chamra+Chorangi");
  await expect(page.getByRole("heading", { name: "Direct Routes" })).toBeVisible();
  await expect(page.getByText(/^Change at/)).toHaveCount(0);
});

test("two transfers", async ({ page }) => {
  await page.goto("/results?fromStop=Faqeer+Colony+10&toStop=Baloch+Pul");
  await expect(page.getByRole("heading", { name: "Two Transfers" })).toBeVisible();
  await page.getByRole("link", { name: "View Journey" }).first().click();
  await expect(page.getByText(/^Get off Route .* board Route/)).toHaveCount(2);
  await expectSoundLayout(page);
});

test("a sentence works, and a misspelled stop has to be chosen", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Try Searching Naturally").fill("Malir Halt se Keamarri jana hai");
  await page.keyboard.press("Enter");
  await expect(title(page)).toHaveText("Please confirm your stops");
  await expect(page.getByRole("article")).toHaveCount(0);
  await expectSoundLayout(page);
  await page.getByRole("button", { name: "Keamari", exact: true }).click();
  await expect(title(page)).toHaveText("Available Routes");
  await page.goBack();
  await expect(title(page)).toHaveText("Please confirm your stops");
});

test("every example sentence finds a journey", async ({ page }) => {
  for (const example of EXAMPLES) {
    await page.goto("/");
    await page.getByRole("link", { name: example }).click();
    await expect(title(page)).toHaveText("Available Routes");
    await expect(page.getByRole("article").first()).toBeVisible();
  }
});

test("suggestions can be picked with the keyboard alone", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("combobox", { name: "From" }).focus();
  await page.keyboard.type("malir h");
  await expect(page.getByRole("option", { name: "Malir Halt" })).toBeVisible();
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("Enter");
  await expect(page.getByRole("combobox", { name: "From" })).toHaveValue("Malir Halt");
  await page.keyboard.press("Tab");
  await page.keyboard.type("keamari");
  await page.keyboard.press("Escape");
  await page.keyboard.press("Enter");
  await expect(title(page)).toHaveText("Available Routes");
  await expect(title(page)).toBeFocused();
});

test("unknown stop, same stop and no route look different", async ({ page }) => {
  await page.goto("/results?from=zzzqqq&to=Tower");
  await expect(page.getByText(/No stop is called .zzzqqq/)).toBeVisible();
  await page.goto("/results?from=Tower&to=tower");
  await expect(title(page)).toHaveText("Both stops are the same");
  await page.goto("/results?fromStop=Keamari&toStop=Orangi+Zahoor+Chowk+11½");
  await expect(title(page)).toHaveText("No route found");
});

test("from the list of stops to a sent report", async ({ page }) => {
  await page.goto("/stops");
  await expect(page.getByText("563 stops")).toBeVisible();
  await expectSoundLayout(page);
  await page.getByLabel("Stop name").fill("tower");
  await page.getByRole("link", { name: /^Tower \d/ }).click();
  await expect(title(page)).toHaveText("Tower");
  await expect(page.getByText("Route W-11", { exact: true })).toBeVisible();
  await expect(page.getByText(/\(Unverified\)/)).toBeVisible();
  await expectSoundLayout(page);
  await page.getByRole("link", { name: "Report an Issue" }).last().click();
  await expect(page.getByRole("combobox", { name: /^Stop/ })).toHaveValue("Tower");
  await expectSoundLayout(page);
  await page.getByLabel("Issue Category").selectOption("Stop location is wrong");
  await page.getByLabel("Description").fill("Map par ghalat jagah");
  await page.getByRole("button", { name: "Submit Report" }).click();
  await expect(title(page)).toHaveText("Thank you, report received");
  await expect(page.getByText(/Reference ID: [0-9a-f-]{36}/)).toBeVisible();
});

test("every link in the navigation bar works", async ({ page }, info) => {
  const pages = [
    ["Find Routes", "/results"],
    ["Explore Stops", "/stops"],
    ["Report an Issue", "/report"],
    ["Home", "/"],
    ["Reviewer Login", "/reviewer/login"],
  ] as const;
  await page.goto("/");
  for (const [name, path] of pages) {
    if (info.project.name === "mobile")
      await page.getByRole("button", { name: "Open menu" }).click();
    const link = page.getByRole("navigation", { name: "Main" }).getByRole("link", { name });
    await link.click();
    await expect(page).toHaveURL(path);
    if (path !== "/reviewer/login" && info.project.name === "desktop")
      await expect(link).toHaveAttribute("aria-current", "page");
  }
});

test("an unknown stop page is a clear error", async ({ page }) => {
  await page.goto("/stops/details?name=Invented");
  await expect(page.locator("main").getByRole("alert")).toContainText("not in the dataset");
});
