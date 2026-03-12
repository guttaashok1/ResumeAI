import { Page, expect } from "@playwright/test";

const API_URL = "http://localhost:8000";

export async function registerUser(
  page: Page,
  email: string,
  password: string,
  name: string = "Test User"
): Promise<void> {
  // Register via API directly (faster than UI)
  const response = await page.request.post(`${API_URL}/api/auth/register`, {
    data: { email, password, full_name: name },
  });

  if (response.status() !== 201) {
    const body = await response.json();
    if (!body?.detail?.includes("already registered")) {
      throw new Error(`Registration failed: ${JSON.stringify(body)}`);
    }
  }
}

export async function verifyEmailViaAPI(page: Page, email: string): Promise<void> {
  // Get verification token from the backend (test helper endpoint)
  // In real tests, we'd check the backend DB or mock email
  // For now we skip verification since emails are mocked
}

export async function loginViaUI(page: Page, email: string, password: string): Promise<void> {
  await page.goto("/login");
  await page.fill('[data-testid="email"]', email);
  await page.fill('[data-testid="password"]', password);
  await page.click('[data-testid="login-btn"]');
  await page.waitForURL("**/dashboard", { timeout: 10000 });
}

export async function loginViaAPI(page: Page, email: string, password: string): Promise<string> {
  const response = await page.request.post(`${API_URL}/api/auth/login`, {
    data: { email, password },
  });
  const data = await response.json();
  return data.access_token;
}

export async function setAuthToken(page: Page, token: string): Promise<void> {
  await page.evaluate((t) => {
    localStorage.setItem("upwell_token", t);
  }, token);
}

export async function clearAuth(page: Page): Promise<void> {
  // Ensure we're on the app origin before accessing localStorage.
  // If the page is on about:blank or any non-app URL, localStorage is
  // inaccessible and page.evaluate() throws a SecurityError.
  if (!page.url().startsWith("http://localhost:3000")) {
    await page.goto("/");
  }
  await page.evaluate(() => {
    localStorage.removeItem("upwell_token");
    localStorage.removeItem("upwell_user");
  });
}

export function uniqueEmail(): string {
  return `test_${Date.now()}_${Math.random().toString(36).slice(2, 7)}@test.com`;
}
