import { expect, test } from "@playwright/test";

const pages = ["/", "/movement/", "/cohorts/", "/customers/", "/definitions/"];

for (const path of pages) {
  test(`${path} fits the screen and loads without errors`, async ({ page }) => {
    const errors: string[] = [];
    page.on("pageerror", (error) => errors.push(error.message));
    page.on("console", (message) => message.type() === "error" && errors.push(message.text()));
    await page.goto(path);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - window.innerWidth,
    );
    expect(overflow).toBeLessThanOrEqual(0);
    expect(errors).toEqual([]);
  });
}

test("the time range survives a reload", async ({ page }) => {
  await page.goto("/movement/");
  const title = page.getByRole("heading", { level: 1 });
  const before = await title.textContent();
  await page.getByRole("button", { name: "24 months" }).click();
  await expect(title).not.toHaveText(before ?? "");
  const after = await title.textContent();
  await expect(page).toHaveURL(/months=24/);
  await page.reload();
  await expect(title).toHaveText(after ?? "");
});

test("the bridge and the table agree on the closing MRR", async ({ page }) => {
  await page.goto("/movement/");
  const end = await page.locator(".bridge li").last().locator(".bridge-amount").textContent();
  await expect(page.locator(".data tbody tr").first().locator("td").last()).toHaveText(end ?? "");
});

test("find a customer, open it, and go back", async ({ page }) => {
  await page.goto("/customers/?show=at-risk");
  const first = page.locator(".customers tbody button").first();
  const name = (await first.textContent()) ?? "";
  await page.getByRole("searchbox").fill(name);
  await expect(page.locator(".customers tbody tr")).toHaveCount(1);
  await first.click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(name);
  await expect(page.getByRole("heading", { name: /risk, \d+ of 100/ })).toBeVisible();
  await page.goBack();
  await expect(page.getByRole("searchbox")).toHaveValue(name);
});

test("the chart can be read with the keyboard", async ({ page }) => {
  await page.goto("/");
  const chart = page.getByRole("slider");
  await chart.focus();
  await page.keyboard.press("ArrowLeft");
  await expect(chart).toHaveAttribute("aria-valuetext", /Nov 2026: \$/);
});
