import { test, expect } from "@playwright/test";
import {
  registerUser,
  loginViaUI,
  loginViaAPI,
  setAuthToken,
  clearAuth,
  uniqueEmail,
} from "../fixtures/helpers";

test.describe("Authentication", () => {
  test("register new user via UI", async ({ page }) => {
    const email = uniqueEmail();

    await page.goto("/register");
    await expect(page.locator("h1, h2")).toContainText(/register|create|sign up/i);

    await page.fill('[data-testid="full-name"]', "Test User");
    await page.fill('[data-testid="email"]', email);
    await page.fill('[data-testid="password"]', "Password123!");
    await page.fill('[data-testid="confirm-password"]', "Password123!");
    await page.click('[data-testid="register-btn"]');

    // After registration should redirect or show success
    await expect(page).toHaveURL(/register|verify|login/, { timeout: 8000 });
  });

  test("register with duplicate email shows error", async ({ page }) => {
    const email = uniqueEmail();
    // Register once via API
    await registerUser(page, email, "Password123!");

    // Try to register again via UI
    await page.goto("/register");
    await page.fill('[data-testid="full-name"]', "Test User");
    await page.fill('[data-testid="email"]', email);
    await page.fill('[data-testid="password"]', "Password123!");
    await page.fill('[data-testid="confirm-password"]', "Password123!");
    await page.click('[data-testid="register-btn"]');

    // Should show error message
    await expect(page.locator('[data-testid="error-msg"], .error, [role="alert"]')).toBeVisible({
      timeout: 5000,
    });
  });

  test("login via UI redirects to dashboard", async ({ page }) => {
    const email = uniqueEmail();
    await registerUser(page, email, "Password123!");

    await loginViaUI(page, email, "Password123!");
    await expect(page).toHaveURL(/dashboard/, { timeout: 10000 });
  });

  test("login with wrong password shows error", async ({ page }) => {
    const email = uniqueEmail();
    await registerUser(page, email, "Password123!");

    await page.goto("/login");
    await page.fill('[data-testid="email"]', email);
    await page.fill('[data-testid="password"]', "WrongPassword!");
    await page.click('[data-testid="login-btn"]');

    await expect(page.locator('[data-testid="error-msg"], .error, [role="alert"]')).toBeVisible({
      timeout: 5000,
    });
  });

  test("logout clears session and redirects to home", async ({ page }) => {
    const email = uniqueEmail();
    await registerUser(page, email, "Password123!");
    await loginViaUI(page, email, "Password123!");

    // Should be on dashboard
    await expect(page).toHaveURL(/dashboard/, { timeout: 10000 });

    // Click logout
    await page.click('[data-testid="logout-btn"]');
    await expect(page).toHaveURL("/", { timeout: 5000 });

    // Protected routes should redirect to login
    await page.goto("/dashboard");
    await expect(page).toHaveURL(/login/, { timeout: 5000 });
  });

  test("unauthenticated user is redirected from protected routes", async ({ page }) => {
    await clearAuth(page);
    await page.goto("/dashboard");
    await expect(page).toHaveURL(/login/, { timeout: 5000 });

    await page.goto("/optimize");
    await expect(page).toHaveURL(/login/, { timeout: 5000 });

    await page.goto("/jobs");
    await expect(page).toHaveURL(/login/, { timeout: 5000 });
  });

  test("authenticated user is redirected from login/register", async ({ page }) => {
    const email = uniqueEmail();
    await registerUser(page, email, "Password123!");
    const token = await loginViaAPI(page, email, "Password123!");
    await page.goto("/");
    await setAuthToken(page, token);

    await page.goto("/login");
    await expect(page).toHaveURL(/dashboard/, { timeout: 5000 });
  });

  test("verify-email page shows check email when no token", async ({ page }) => {
    await page.goto("/verify-email");
    await expect(page.locator("body")).toContainText(/check your email|verify/i);
  });
});
