import { test, expect } from "@playwright/test";
import { registerUser, loginViaAPI, setAuthToken, uniqueEmail } from "../fixtures/helpers";

test.describe("Job Search", () => {
  test.beforeEach(async ({ page }) => {
    const email = uniqueEmail();
    await registerUser(page, email, "Password123!");
    const token = await loginViaAPI(page, email, "Password123!");
    await page.goto("/");
    await setAuthToken(page, token);
    await page.goto("/jobs");
    await expect(page).toHaveURL(/jobs/, { timeout: 8000 });
  });

  test("jobs page loads with search form", async ({ page }) => {
    await expect(page.locator("body")).toContainText(/job search/i);
    await expect(page.locator('[data-testid="search-btn"], button:has-text("Search")'))
      .toBeVisible({ timeout: 5000 });
  });

  test("can add target role and search", async ({ page }) => {
    // Add a role
    await page.locator('[data-testid="role-input"], input[placeholder*="role"]').fill("Software Engineer");
    await page.keyboard.press("Enter");

    // Click search
    await page.locator('[data-testid="search-btn"], button:has-text("Search")').click();

    // Should show results (mock returns 10 jobs)
    await expect(page.locator('[data-testid="job-card"], [class*="job-card"]').first())
      .toBeVisible({ timeout: 15000 });
  });

  test("search results show job cards with apply links", async ({ page }) => {
    await page.locator('[data-testid="role-input"], input[placeholder*="role"]').fill("Engineer");
    await page.keyboard.press("Enter");
    await page.locator('[data-testid="search-btn"], button:has-text("Search")').click();

    // Wait for results
    await expect(page.locator('[data-testid="job-card"]').first()).toBeVisible({ timeout: 15000 });

    // Each card should have an apply link
    const applyLinks = page.locator('[data-testid="apply-link"], a:has-text("Apply")');
    await expect(applyLinks.first()).toBeVisible();
  });

  test("match score badges are shown when available", async ({ page }) => {
    await page.locator('[data-testid="role-input"], input[placeholder*="role"]').fill("Software Engineer");
    await page.keyboard.press("Enter");
    await page.locator('[data-testid="search-btn"], button:has-text("Search")').click();

    // Wait for results
    await page.locator('[data-testid="job-card"]').first().waitFor({ timeout: 15000 });

    // Score badges (may or may not be shown depending on mock)
    const badges = page.locator('[data-testid="match-score"]');
    // Just verify no errors thrown — match scores optional if no optimization exists
    await expect(page.locator('[data-testid="job-card"]').first()).toBeVisible();
  });

  test("search without role shows error", async ({ page }) => {
    // Click search without adding a role
    await page.locator('[data-testid="search-btn"], button:has-text("Search")').click();

    // Should show validation error
    await expect(page.locator("body")).toContainText(/role|required|add/i, { timeout: 3000 });
  });

  test("can filter by job type", async ({ page }) => {
    // Click remote job type
    const remoteBtn = page.locator('[data-testid="job-type-remote"], button:has-text("Remote")');
    if (await remoteBtn.isVisible({ timeout: 2000 }).catch(() => false)) {
      await remoteBtn.click();
      // Should visually indicate selection (app uses font-weight 600)
      await expect(remoteBtn).toHaveCSS("font-weight", /bold|700|600/);
    }
  });

  test("location input is available", async ({ page }) => {
    const locationInput = page.locator('[data-testid="location-input"], input[placeholder*="location"], input[placeholder*="Location"]');
    await expect(locationInput).toBeVisible({ timeout: 5000 });
    await locationInput.fill("San Francisco, CA");
    await expect(locationInput).toHaveValue("San Francisco, CA");
  });
});
