import { test as setup, expect } from '@playwright/test';
import path from 'path';

const AUTH_FILE = path.resolve(__dirname, '../.auth/user.json');

// Demo user credentials
const TEST_USER = {
  username: 'playwright-test',
  password: 'testpass123',
  email: 'playwright@test.com',
};

setup('authenticate as test user', async ({ page }) => {
  // Try to login first — user may already exist from a previous run
  await page.goto('/login');
  await page.waitForLoadState('domcontentloaded');
  await page.waitForTimeout(1000);

  await page.getByPlaceholder('请输入用户名').fill(TEST_USER.username);
  await page.getByPlaceholder('请输入密码').fill(TEST_USER.password);
  await page.getByRole('button', { name: '登录' }).click();

  // Wait briefly to see if navigation happens
  await page.waitForTimeout(1500);

  if (page.url().includes('/dashboard')) {
    // Login succeeded
    console.log('Login succeeded');
  } else {
    // Login likely failed — try registering
    console.log('Login failed, attempting registration');
    await page.goto('/register');
    await page.waitForLoadState('domcontentloaded');
    await page.waitForTimeout(1000);

    await page.getByPlaceholder('请输入用户名').fill(TEST_USER.username);
    await page.getByPlaceholder('请输入邮箱').fill(TEST_USER.email);
    await page.getByPlaceholder('请输入密码（至少 6 位）').fill(TEST_USER.password);
    await page.getByPlaceholder('请再次输入密码').fill(TEST_USER.password);
    await page.getByRole('button', { name: '注册' }).click();

    await page.waitForURL('/dashboard', { timeout: 10000 });
  }

  // Confirm we're on the dashboard
  await expect(page.locator('.welcome-card')).toBeVisible({ timeout: 5000 });

  // Save storage state (cookies, localStorage)
  await page.context().storageState({ path: AUTH_FILE });
});
