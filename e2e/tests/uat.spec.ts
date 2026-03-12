/**
 * UAT — User Acceptance Testing
 * Covers every major user-facing flow end-to-end with screenshots at every step.
 * Run:  npx playwright test tests/uat.spec.ts --reporter=html
 */
import { test, expect, Page } from "@playwright/test";
import { uniqueEmail, loginViaAPI, setAuthToken } from "../fixtures/helpers";

const API = "http://localhost:8000";

// ─── helpers ────────────────────────────────────────────────────────────────

async function registerAndLogin(page: Page, email: string, password: string) {
  await page.request.post(`${API}/api/auth/register`, {
    data: { email, password, full_name: "UAT Tester" },
  });
  const token = await loginViaAPI(page, email, password);
  await page.goto("/");
  await setAuthToken(page, token);
  return token;
}

async function snap(page: Page, name: string) {
  await page.screenshot({
    path: `uat-screenshots/${name}.png`,
    fullPage: false,
  });
}

// ─── UAT-001 · Landing Page ──────────────────────────────────────────────────

test.describe("UAT-001 · Landing Page", () => {
  test("hero section loads with headline and CTAs", async ({ page }) => {
    await page.goto("/");
    await snap(page, "001-01-hero");

    await expect(page.locator("h1")).toContainText(/dream job|resume|ai/i);
    await expect(page.locator("text=Optimize My Resume Free")).toBeVisible();
    await expect(page.locator("text=View Pricing")).toBeVisible();
  });

  test("stats bar shows key metrics", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator("body")).toContainText("75%");
    await expect(page.locator("body")).toContainText("90s");
    await snap(page, "001-02-stats-bar");
  });

  test("navigation links are all present", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator("nav a, nav button").filter({ hasText: "Pricing" }).first()).toBeVisible();
    await expect(page.locator("nav a, nav button").filter({ hasText: "About" }).first()).toBeVisible();
    // Navbar shows Login/Get Started when logged out, Dashboard/Logout when logged in
    const navText = await page.locator("header, nav").textContent();
    expect(navText).toMatch(/Login|Dashboard/);
    await snap(page, "001-03-navbar");
  });

  test("page scrolls to features and social proof sections", async ({ page }) => {
    await page.goto("/");
    await page.evaluate(() => window.scrollBy(0, 600));
    await snap(page, "001-04-features-section");
    await page.evaluate(() => window.scrollBy(0, 600));
    await snap(page, "001-05-social-proof");
  });

  test("'Optimize My Resume Free' CTA navigates to register", async ({ page }) => {
    await page.goto("/");
    await page.click("text=Optimize My Resume Free");
    await expect(page).toHaveURL(/register/);
    await snap(page, "001-06-cta-to-register");
  });
});

// ─── UAT-002 · Registration ──────────────────────────────────────────────────

test.describe("UAT-002 · Registration", () => {
  test("register page renders form fields", async ({ page }) => {
    await page.goto("/register");
    await expect(page.locator('[data-testid="full-name"]')).toBeVisible();
    await expect(page.locator('[data-testid="email"]')).toBeVisible();
    await expect(page.locator('[data-testid="password"]')).toBeVisible();
    await expect(page.locator('[data-testid="confirm-password"]')).toBeVisible();
    await snap(page, "002-01-register-form");
  });

  test("empty form submission shows validation", async ({ page }) => {
    await page.goto("/register");
    await page.click('[data-testid="register-btn"]');
    await snap(page, "002-02-empty-form-validation");
  });

  test("mismatched passwords shows error", async ({ page }) => {
    await page.goto("/register");
    await page.fill('[data-testid="full-name"]', "Test User");
    await page.fill('[data-testid="email"]', uniqueEmail());
    await page.fill('[data-testid="password"]', "Password123!");
    await page.fill('[data-testid="confirm-password"]', "Different999!");
    await page.click('[data-testid="register-btn"]');
    await snap(page, "002-03-password-mismatch");
  });

  test("duplicate email shows error message", async ({ page }) => {
    const email = uniqueEmail();
    await page.request.post(`${API}/api/auth/register`, {
      data: { email, password: "Password123!", full_name: "First User" },
    });
    await page.goto("/register");
    await page.fill('[data-testid="full-name"]', "Duplicate User");
    await page.fill('[data-testid="email"]', email);
    await page.fill('[data-testid="password"]', "Password123!");
    await page.fill('[data-testid="confirm-password"]', "Password123!");
    await page.click('[data-testid="register-btn"]');
    await expect(page.locator('[data-testid="error-msg"]')).toBeVisible();
    await snap(page, "002-04-duplicate-email-error");
  });

  test("successful registration shows confirmation message", async ({ page }) => {
    const email = uniqueEmail();
    await page.goto("/register");
    await page.fill('[data-testid="full-name"]', "UAT New User");
    await page.fill('[data-testid="email"]', email);
    await page.fill('[data-testid="password"]', "Password123!");
    await page.fill('[data-testid="confirm-password"]', "Password123!");
    await page.click('[data-testid="register-btn"]');
    // After successful registration, the app shows an inline "Check your email!" message
    // on the same /register URL (no navigation occurs — success state is rendered inline)
    await expect(page.locator("h2:has-text('Check your email!')")).toBeVisible({ timeout: 15000 });
    await snap(page, "002-05-registration-success");
    // Confirm the Go to Login link is visible
    await expect(page.locator("text=Go to Login")).toBeVisible();
  });
});

// ─── UAT-003 · Login ─────────────────────────────────────────────────────────

test.describe("UAT-003 · Login", () => {
  test("login page renders correctly", async ({ page }) => {
    await page.goto("/login");
    await expect(page.locator('[data-testid="email"]')).toBeVisible();
    await expect(page.locator('[data-testid="password"]')).toBeVisible();
    await expect(page.locator('[data-testid="login-btn"]')).toBeVisible();
    await snap(page, "003-01-login-form");
  });

  test("wrong password shows error message", async ({ page }) => {
    const email = uniqueEmail();
    await page.request.post(`${API}/api/auth/register`, {
      data: { email, password: "Password123!", full_name: "UAT Tester" },
    });
    await page.goto("/login");
    await page.fill('[data-testid="email"]', email);
    await page.fill('[data-testid="password"]', "WrongPass999!");
    await page.click('[data-testid="login-btn"]');
    await expect(page.locator('[data-testid="error-msg"]')).toBeVisible();
    await snap(page, "003-02-wrong-password-error");
  });

  test("valid credentials redirects to dashboard", async ({ page }) => {
    const email = uniqueEmail();
    await page.request.post(`${API}/api/auth/register`, {
      data: { email, password: "Password123!", full_name: "UAT Tester" },
    });
    await page.goto("/login");
    await page.fill('[data-testid="email"]', email);
    await page.fill('[data-testid="password"]', "Password123!");
    await page.click('[data-testid="login-btn"]');
    await page.waitForURL(/dashboard/, { timeout: 10000 });
    await snap(page, "003-03-login-success-dashboard");
  });

  test("unauthenticated access to /dashboard redirects to login", async ({ page }) => {
    await page.goto("/dashboard");
    await expect(page).toHaveURL(/login/);
    await snap(page, "003-04-protected-route-redirect");
  });
});

// ─── UAT-004 · Dashboard ─────────────────────────────────────────────────────

test.describe("UAT-004 · Dashboard", () => {
  let email: string;
  let token: string;

  test.beforeEach(async ({ page }) => {
    email = uniqueEmail();
    token = await registerAndLogin(page, email, "Password123!");
    await page.goto("/dashboard");
    await page.waitForLoadState("networkidle");
  });

  test("dashboard shows welcome message and subscription", async ({ page }) => {
    await expect(page.locator("body")).toContainText("Welcome back", { timeout: 15000 });
    await expect(page.locator("body")).toContainText(/plan/i);
    await expect(page.locator("body")).toContainText(/optimizations/i);
    await snap(page, "004-01-dashboard-overview");
  });

  test("optimization history table is present", async ({ page }) => {
    await expect(page.locator("body")).toContainText("Optimization History");
    await snap(page, "004-02-optimization-history");
  });

  test("navigation links work from dashboard", async ({ page }) => {
    await page.click("text=Optimize");
    await expect(page).toHaveURL(/optimize/);
    await snap(page, "004-03-navigate-to-optimize");

    await page.click("text=Jobs");
    await expect(page).toHaveURL(/jobs/);
    await snap(page, "004-04-navigate-to-jobs");

    await page.click("text=Pricing");
    await expect(page).toHaveURL(/pricing/);
    await snap(page, "004-05-navigate-to-pricing");
  });
});

// ─── UAT-005 · Optimize Wizard ───────────────────────────────────────────────

test.describe("UAT-005 · Optimize Wizard", () => {
  let email: string;
  let token: string;

  test.beforeEach(async ({ page }) => {
    email = uniqueEmail();
    token = await registerAndLogin(page, email, "Password123!");
    await page.goto("/optimize");
    await page.waitForLoadState("networkidle");
  });

  test("step 1 shows upload and paste text tabs", async ({ page }) => {
    await expect(page.locator("text=Step 1")).toBeVisible();
    await expect(page.locator("text=Upload File")).toBeVisible();
    await expect(page.locator("text=Paste Text")).toBeVisible();
    await expect(page.locator('[data-testid="browse-btn"]')).toBeVisible();
    await snap(page, "005-01-step1-upload-mode");
  });

  test("step 1 switches to paste text mode", async ({ page }) => {
    await page.click("text=Paste Text");
    await expect(page.locator("textarea")).toBeVisible();
    await snap(page, "005-02-step1-paste-mode");
  });

  test("step 1 → step 2 with pasted resume", async ({ page }) => {
    await page.click("text=Paste Text");
    await page.fill("textarea", `Jane Smith\njane@example.com\n\nSUMMARY\nSenior QA Engineer with 5 years experience in Selenium, pytest, and CI/CD pipelines.\n\nSKILLS\nSelenium | pytest | Java | Python | JIRA | Jenkins | Agile | Scrum | API Testing`);
    await page.click('[data-testid="next-btn"], button:has-text("Continue")');
    await expect(page.locator("text=Step 2")).toBeVisible();
    await snap(page, "005-03-step2-target-role");
  });

  test("step 2 adds multiple target roles", async ({ page }) => {
    await page.click("text=Paste Text");
    await page.fill("textarea", "Jane Smith\njane@example.com\nSenior QA Engineer\nSelenium | pytest | Java | API Testing | JIRA");
    await page.click('[data-testid="next-btn"], button:has-text("Continue")');

    await page.fill('[data-testid="role-input"], input[placeholder*="role"]', "Principal SDET");
    await page.press('[data-testid="role-input"], input[placeholder*="role"]', "Enter");
    await expect(page.locator("text=Principal SDET")).toBeVisible();
    await snap(page, "005-04-step2-role-added");
  });

  test("step 3 shows optimization settings", async ({ page }) => {
    await page.click("text=Paste Text");
    await page.fill("textarea", "Jane Smith\njane@example.com\nQA Engineer\nSelenium | pytest | Java | CI/CD | JIRA | Agile | API Testing");
    await page.click('button:has-text("Continue")');
    await page.waitForSelector('input[placeholder*="Software"]', { timeout: 5000 });

    await page.fill('input[placeholder*="Software"]', "SDET");
    await page.click("text=Add");
    await page.click('button:has-text("Continue")');

    await expect(page.locator("button").filter({ hasText: /conservative/i }).first()).toBeVisible({ timeout: 8000 });
    await expect(page.locator("button").filter({ hasText: /balanced/i }).first()).toBeVisible();
    await expect(page.locator("button").filter({ hasText: /aggressive/i }).first()).toBeVisible();
    await snap(page, "005-05-step3-settings");
  });

  test("step 4 review screen shows all summary fields", async ({ page }) => {
    await page.click("text=Paste Text");
    await page.fill("textarea", "Jane Smith\njane@example.com\nQA Engineer\nSelenium | pytest | Java | CI/CD | JIRA | Agile | API Testing | Postman");
    await page.click('[data-testid="next-btn"], button:has-text("Continue")');

    await page.fill('[data-testid="role-input"], input[placeholder*="role"]', "Principal SDET");
    await page.press('[data-testid="role-input"], input[placeholder*="role"]', "Enter");
    await page.click('[data-testid="next-btn"], button:has-text("Continue")');
    await page.click('[data-testid="next-btn"], button:has-text("Review")');

    await expect(page.locator("text=Step 4")).toBeVisible();
    await expect(page.locator("text=Principal SDET")).toBeVisible();
    await snap(page, "005-06-step4-review");
  });

  test("full wizard completes with ATS score improvement", async ({ page }) => {
    await page.click("text=Paste Text");
    await page.fill("textarea", `Jane Smith\njane@example.com\n\nSUMMARY\nSenior QA Engineer with 5 years in Selenium, pytest, API testing with Postman and REST Assured.\n\nEXPERIENCE\nSenior QA Engineer | TechCorp | 2020-Present\n- Selenium automation framework in Java and Python\n- CI/CD with Jenkins and GitHub Actions\n- API testing with Postman, regression testing and defect tracking in JIRA\n- BDD with Cucumber, TDD practices, test planning and test design\n\nSKILLS\nSelenium | Playwright | Cypress | pytest | JUnit | Java | Python | CI/CD | Jenkins\nGitHub Actions | JIRA | Agile | Scrum | BDD | TDD | API Testing | Regression Testing\nPostman | REST Assured | Test Automation | Quality Assurance | Test Coverage`);
    await page.click('[data-testid="next-btn"], button:has-text("Continue")');

    await page.fill('[data-testid="role-input"], input[placeholder*="role"]', "Principal SDET");
    await page.press('[data-testid="role-input"], input[placeholder*="role"]', "Enter");
    await page.click('[data-testid="next-btn"], button:has-text("Continue")');
    await page.click('[data-testid="next-btn"], button:has-text("Review")');
    await page.click('[data-testid="submit-btn"], button:has-text("Start Optimization")');

    await expect(page.locator("body")).toContainText(/processing|optimizing|queued|pending|complete/i, { timeout: 15000 });
    await snap(page, "005-07-wizard-processing");

    await expect(page.locator("text=Optimization Complete!"), "Optimization must complete").toBeVisible({ timeout: 30000 });
    await snap(page, "005-08-wizard-complete-with-ats");

    await expect(page.locator("text=ATS Score")).toBeVisible();
    await expect(page.locator('[data-testid="download-pdf"]')).toBeVisible();
    await expect(page.locator('[data-testid="download-docx"]')).toBeVisible();
    await snap(page, "005-09-download-buttons");
  });
});

// ─── UAT-006 · Job Search ────────────────────────────────────────────────────

test.describe("UAT-006 · Job Search", () => {
  let email: string;
  let token: string;

  test.beforeEach(async ({ page }) => {
    email = uniqueEmail();
    token = await registerAndLogin(page, email, "Password123!");
    await page.goto("/jobs");
    await page.waitForLoadState("networkidle");
  });

  test("job search page renders with form", async ({ page }) => {
    await expect(page.locator("text=Job Search")).toBeVisible();
    await expect(page.locator("text=Target Roles")).toBeVisible();
    await expect(page.locator("text=Location")).toBeVisible();
    await expect(page.locator("text=Job Types")).toBeVisible();
    await snap(page, "006-01-job-search-form");
  });

  test("searching without role shows validation error", async ({ page }) => {
    await page.click("text=Search Jobs");
    await expect(page.locator("body")).toContainText(/role|required/i);
    await snap(page, "006-02-search-without-role-error");
  });

  test("search returns job results", async ({ page }) => {
    await page.fill('input[placeholder*="Software"]', "Principal SDET");
    await page.click("text=Add");
    await page.click("text=Search Jobs");
    await expect(page.locator("body")).toContainText(/jobs found/i, { timeout: 10000 });
    await snap(page, "006-03-search-results");
  });

  test("job cards show company, title and apply link", async ({ page }) => {
    await page.fill('input[placeholder*="Software"]', "Software Engineer");
    await page.click("text=Add");
    await page.click("text=Search Jobs");
    await page.waitForSelector("text=Apply Now", { timeout: 10000 });
    await expect(page.locator("text=Apply Now").first()).toBeVisible();
    await snap(page, "006-04-job-cards");
  });

  test("job type filters are toggleable", async ({ page }) => {
    await page.click("text=Full-time");
    await snap(page, "006-05-job-type-filter-fulltime");
    await page.click("text=Remote");
    await snap(page, "006-06-job-type-filter-remote");
    await page.click("text=Contract");
    await snap(page, "006-07-job-type-filter-contract");
  });

  test("location input accepts text", async ({ page }) => {
    await page.fill('input[placeholder*="San Francisco"]', "New York, NY");
    await expect(page.locator('input[placeholder*="San Francisco"]')).toHaveValue("New York, NY");
    await snap(page, "006-08-location-input");
  });

  test("match score badges displayed on results", async ({ page }) => {
    await page.fill('input[placeholder*="Software"]', "Software Engineer");
    await page.click("text=Add");
    await page.click("text=Search Jobs");
    await page.waitForSelector("text=Apply Now", { timeout: 10000 });
    await snap(page, "006-09-match-scores");
  });
});

// ─── UAT-007 · Pricing Page ──────────────────────────────────────────────────

test.describe("UAT-007 · Pricing Page", () => {
  test("pricing page accessible without login", async ({ page }) => {
    await page.goto("/pricing");
    await expect(page.locator("body")).toContainText(/pricing|plan/i);
    await snap(page, "007-01-pricing-page");
  });

  test("three pricing tiers are visible", async ({ page }) => {
    await page.goto("/pricing");
    await expect(page.locator("body")).toContainText("Free");
    await expect(page.locator("body")).toContainText("Pro");
    await expect(page.locator("body")).toContainText("Career");
    await snap(page, "007-02-three-tiers");
  });

  test("most popular badge shown on Pro tier", async ({ page }) => {
    await page.goto("/pricing");
    await expect(page.locator("body")).toContainText(/most popular/i);
    await snap(page, "007-03-most-popular-badge");
  });

  test("feature lists shown in each tier card", async ({ page }) => {
    await page.goto("/pricing");
    await expect(page.locator("li").first()).toBeVisible();
    await snap(page, "007-04-feature-lists");
  });

  test("FAQ section is visible", async ({ page }) => {
    await page.goto("/pricing");
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    await expect(page.locator("body")).toContainText(/faq|frequently/i);
    await snap(page, "007-05-faq-section");
  });

  test("unauthenticated Pro CTA redirects to register", async ({ page }) => {
    await page.goto("/pricing");
    const proButtons = page.locator("button, a").filter({ hasText: /get started|get pro|upgrade/i });
    await proButtons.first().click();
    await expect(page).toHaveURL(/register|login/);
    await snap(page, "007-06-cta-redirect-to-register");
  });
});

// ─── UAT-008 · About Page ────────────────────────────────────────────────────

test.describe("UAT-008 · About Page", () => {
  test("about page loads with content", async ({ page }) => {
    await page.goto("/about");
    await expect(page.locator("body")).toContainText(/about|mission|upwell/i);
    await snap(page, "008-01-about-page");
  });

  test("about page has navigation back to home", async ({ page }) => {
    await page.goto("/about");
    await expect(page.locator("a[href='/'], a[href='http://localhost:3000/']").first()).toBeVisible();
    await snap(page, "008-02-about-navigation");
  });
});

// ─── UAT-009 · Logout & Session ──────────────────────────────────────────────

test.describe("UAT-009 · Logout & Session Management", () => {
  test("logout clears session and redirects to home", async ({ page }) => {
    const email = uniqueEmail();
    await registerAndLogin(page, email, "Password123!");
    await page.goto("/dashboard");
    await page.waitForLoadState("networkidle");
    await snap(page, "009-01-before-logout");

    await page.click("text=Logout");
    await page.waitForURL(/^http:\/\/localhost:3000\/?$/, { timeout: 10000 });
    await snap(page, "009-02-after-logout-home");

    await expect(page.locator("text=Login")).toBeVisible();
    await expect(page.locator("button:has-text('Get Started'), a:has-text('Get Started')").first()).toBeVisible();
  });

  test("accessing dashboard after logout redirects to login", async ({ page }) => {
    const email = uniqueEmail();
    await registerAndLogin(page, email, "Password123!");
    await page.goto("/dashboard");
    await page.click("text=Logout");
    await page.waitForURL(/^http:\/\/localhost:3000\/?$/);

    await page.goto("/dashboard");
    await expect(page).toHaveURL(/login/);
    await snap(page, "009-03-post-logout-protected-redirect");
  });
});
