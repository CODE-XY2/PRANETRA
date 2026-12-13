import { expect, test } from "@playwright/test";

test("Landing header alignment, /privacy route, Hindi/English, Dark Mode, and portal flows", async ({
  page,
}) => {
  const consoleErrors: string[] = [];
  const pageErrors: string[] = [];
  const failedRequests: string[] = [];

  page.on("console", (msg) => {
    if (msg.type() === "error" && !msg.text().includes("401 (Unauthorized)")) {
      consoleErrors.push(msg.text());
    }
  });
  page.on("pageerror", (err) => pageErrors.push(err.message));
  page.on("response", (res) => {
    if (res.status() >= 500) failedRequests.push(`${res.status()} ${res.url()}`);
  });

  // 1. Landing Page & extreme-left header branding check
  await page.goto("/");
  await expect(page.getByText("Smarter Healthcare. Better Connected.")).toBeVisible();
  await expect(page.getByRole("navigation", { name: "Primary Navigation" })).toHaveCount(0);

  const logoBox = await page.getByRole("link", { name: "PRANETRA Home" }).boundingBox();
  expect(logoBox).not.toBeNull();
  expect(logoBox!.x).toBeLessThan(40);

  // 2. Click footer Privacy Policy link -> opens /privacy
  await page.getByRole("link", { name: "Privacy Policy" }).click();
  await expect(page).toHaveURL(/\/privacy$/);
  await expect(page.getByRole("heading", { name: "Privacy Policy" })).toBeVisible();
  await expect(page.getByText("Introduction and Purpose of PRANETRA")).toBeVisible();

  // Direct load of /privacy + Hindi switch + Dark Mode reload persistence
  await page.goto("/privacy");
  await expect(page.getByRole("heading", { name: "Privacy Policy" })).toBeVisible();
  await page.getByRole("button", { name: "हिंदी" }).click();
  await expect(page.getByRole("heading", { name: "गोपनीयता नीति" })).toBeVisible();
  await page.getByRole("button", { name: "Switch to dark mode" }).click();
  await expect(page.locator("html")).toHaveClass(/dark/);
  await page.reload();
  await expect(page.locator("html")).toHaveClass(/dark/);
  await expect(page.getByRole("heading", { name: "गोपनीयता नीति" })).toBeVisible();

  // Back to Home works & English restores cleanly
  await page.getByRole("button", { name: "EN" }).click();
  await page.getByRole("link", { name: /Back to Home/i }).first().click();
  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByText("Smarter Healthcare. Better Connected.")).toBeVisible();

  // 3. Mobile viewport layout check
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(page.getByText("Smarter Healthcare. Better Connected.")).toBeVisible();
  await page.setViewportSize({ width: 1280, height: 800 });

  // 4. Existing Portal Demo Workflows remain functional
  await page.getByRole("button", { name: "Try Demo" }).first().click();
  await expect(page).toHaveURL(/\/patient/, { timeout: 15000 });
  await expect(page.getByText(/CM-248910/)).toBeVisible({ timeout: 15000 });

  expect(consoleErrors).toEqual([]);
  expect(pageErrors).toEqual([]);
  expect(failedRequests).toEqual([]);
});
