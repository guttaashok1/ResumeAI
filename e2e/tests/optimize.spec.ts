import { test, expect } from "@playwright/test";
import { registerUser, loginViaAPI, setAuthToken, uniqueEmail } from "../fixtures/helpers";
import * as path from "path";
import * as fs from "fs";

const SAMPLE_RESUME = `John Doe
Software Engineer
john@example.com | San Francisco, CA

EXPERIENCE
Senior Software Engineer - TechCorp (2020-Present)
- Developed scalable Python microservices handling 10M+ requests/day
- Led team of 5 engineers building React frontend with TypeScript
- Reduced API latency by 40% through Redis caching optimization

Software Engineer - StartupXYZ (2017-2020)
- Built RESTful APIs with FastAPI and PostgreSQL
- Implemented CI/CD pipelines using Jenkins and Docker
- Collaborated with product team on agile delivery

EDUCATION
B.S. Computer Science - UC Berkeley (2017)

SKILLS
Python, JavaScript, TypeScript, React, FastAPI, PostgreSQL, Redis, Docker, AWS`;

test.describe("Optimize Wizard", () => {
  let testEmail: string;

  test.beforeEach(async ({ page }) => {
    testEmail = uniqueEmail();
    await registerUser(page, testEmail, "Password123!");
    const token = await loginViaAPI(page, testEmail, "Password123!");
    await page.goto("/");
    await setAuthToken(page, token);
    await page.goto("/optimize");
    await expect(page).toHaveURL(/optimize/, { timeout: 8000 });
  });

  test("shows step 1 resume upload by default", async ({ page }) => {
    await expect(page.locator("body")).toContainText(/upload|paste/i);
  });

  test("can paste resume text and proceed to step 2", async ({ page }) => {
    // Click paste tab if it exists
    const pasteTab = page.locator('[data-testid="paste-tab"], button:has-text("Paste")');
    if (await pasteTab.isVisible({ timeout: 2000 }).catch(() => false)) {
      await pasteTab.click();
    }

    // Fill in paste area
    const textarea = page.locator('[data-testid="resume-text"], textarea');
    await textarea.fill(SAMPLE_RESUME);

    // Submit step 1
    const nextBtn = page.locator('[data-testid="next-btn"], button:has-text("Next"), button:has-text("Continue")');
    await nextBtn.click();

    // Step 2 should appear
    await expect(page.locator("body")).toContainText(/target role|job title/i, { timeout: 5000 });
  });

  test("step 2: can add target roles and proceed", async ({ page }) => {
    // Complete step 1 via paste
    const pasteTab = page.locator('[data-testid="paste-tab"], button:has-text("Paste")');
    if (await pasteTab.isVisible({ timeout: 2000 }).catch(() => false)) {
      await pasteTab.click();
    }
    await page.locator('[data-testid="resume-text"], textarea').fill(SAMPLE_RESUME);
    await page.locator('[data-testid="next-btn"], button:has-text("Next"), button:has-text("Continue")').click();

    // Step 2: Add roles
    await page.locator('[data-testid="role-input"], input[placeholder*="role"]').fill("Software Engineer");
    await page.keyboard.press("Enter");

    // Proceed to step 3
    await page.locator('[data-testid="next-btn"], button:has-text("Next"), button:has-text("Continue")').click();
    await expect(page.locator("body")).toContainText(/intensity|optimization|job description/i, { timeout: 5000 });
  });

  test("full wizard flow: submit and see progress", async ({ page }) => {
    // Step 1: paste resume
    const pasteTab = page.locator('[data-testid="paste-tab"], button:has-text("Paste")');
    if (await pasteTab.isVisible({ timeout: 2000 }).catch(() => false)) {
      await pasteTab.click();
    }
    await page.locator('[data-testid="resume-text"], textarea').fill(SAMPLE_RESUME);
    await page.locator('[data-testid="next-btn"], button:has-text("Next"), button:has-text("Continue")').click();

    // Step 2: add role
    await expect(page.locator("body")).toContainText(/target role|job title/i, { timeout: 5000 });
    await page.locator('[data-testid="role-input"], input[placeholder*="role"]').fill("Software Engineer");
    await page.keyboard.press("Enter");
    await page.locator('[data-testid="next-btn"], button:has-text("Next"), button:has-text("Continue")').click();

    // Step 3: configure (default settings, just continue)
    await expect(page.locator("body")).toContainText(/intensity|optimization/i, { timeout: 5000 });
    await page.locator('[data-testid="next-btn"], button:has-text("Next"), button:has-text("Continue"), button:has-text("Review")').click();

    // Step 4: submit
    const submitBtn = page.locator('[data-testid="submit-btn"], button:has-text("Optimize"), button:has-text("Submit")');
    await expect(submitBtn).toBeVisible({ timeout: 5000 });
    await submitBtn.click();

    // Should show progress/polling (queued → processing → optimizing)
    await expect(page.locator("body")).toContainText(/processing|optimizing|queued|pending/i, { timeout: 10000 });
  });

  test("completed optimization shows ATS score and download links", async ({ page }) => {
    // Step 1: paste resume
    const pasteTab = page.locator('[data-testid="paste-tab"], button:has-text("Paste")');
    if (await pasteTab.isVisible({ timeout: 2000 }).catch(() => false)) {
      await pasteTab.click();
    }
    await page.locator('[data-testid="resume-text"], textarea').fill(SAMPLE_RESUME);
    await page.locator('[data-testid="next-btn"], button:has-text("Next"), button:has-text("Continue")').click();

    // Step 2
    await page.locator('[data-testid="role-input"], input[placeholder*="role"]').fill("Software Engineer");
    await page.keyboard.press("Enter");
    await page.locator('[data-testid="next-btn"], button:has-text("Next"), button:has-text("Continue")').click();

    // Step 3
    await page.locator('[data-testid="next-btn"], button:has-text("Next"), button:has-text("Continue"), button:has-text("Review")').click();

    // Step 4: submit
    await page.locator('[data-testid="submit-btn"], button:has-text("Optimize"), button:has-text("Submit")').click();

    // Wait for completion (mock backend completes quickly)
    await expect(page.locator("body")).toContainText(
      /complete|download|ats score/i,
      { timeout: 30000 }
    );

    // Should show download buttons
    const downloadBtns = page.locator('[data-testid*="download"], a:has-text("Download"), button:has-text("Download")');
    await expect(downloadBtns.first()).toBeVisible({ timeout: 10000 });
  });

  test("file upload option is present", async ({ page }) => {
    // Check for dropzone or file input
    const dropzone = page.locator('[data-testid="dropzone"], input[type="file"], [class*="dropzone"]');
    await expect(dropzone.first()).toBeAttached({ timeout: 5000 });
  });
});
