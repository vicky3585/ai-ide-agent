// Example Playwright test scaffold
// This can be used as a template for generated tests

import { test, expect } from '@playwright/test';

test.describe('Example Test Suite', () => {
  test('should load the page', async ({ page }) => {
    await page.goto('http://localhost:9090');
    await expect(page).toHaveTitle(/.*/, { timeout: 5000 });
  });

  test('should have correct content', async ({ page }) => {
    await page.goto('http://localhost:9090');
    const content = await page.textContent('body');
    expect(content).toBeTruthy();
  });
});
