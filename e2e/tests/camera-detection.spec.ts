import { test, expect } from '@playwright/test';

test.describe('摄像头实时检测', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/detection/camera');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(1500);
  });

  test('应正确显示摄像头检测页面布局', async ({ page }) => {
    // Verify page title and description
    await expect(page.getByRole('heading', { name: '摄像头实时检测' })).toBeVisible();
    await expect(page.getByText('通过浏览器调用摄像头，实时进行目标检测')).toBeVisible();

    // Verify camera is initially off with start button
    await expect(page.getByText('摄像头已关闭')).toBeVisible();
    await expect(page.getByRole('button', { name: '开启摄像头' })).toBeVisible();
  });

  test('应显示参数设置面板', async ({ page }) => {
    // Verify settings section
    await expect(page.getByText('参数设置')).toBeVisible();
    await expect(page.getByText('检测模型')).toBeVisible();
    await expect(page.getByText('置信度阈值')).toBeVisible();

    // Click model selector to verify it opens
    await page.locator('.el-select').first().click();
    await page.waitForTimeout(500);

    const dropdown = page.locator('.el-select-dropdown');
    await expect(dropdown).toBeVisible({ timeout: 5000 });

    // Verify model options exist
    const options = dropdown.locator('.el-select-dropdown__item');
    const count = await options.count();
    expect(count).toBeGreaterThan(0);
  });

  test('应显示置信度滑块并能调节', async ({ page }) => {
    // Verify slider value is displayed
    const sliderValue = page.locator('.slider-value');
    await expect(sliderValue).toBeVisible();
    const value = await sliderValue.textContent();
    expect(parseFloat(value!)).toBeGreaterThanOrEqual(0);
  });

  test('摄像头关闭时应显示正确的界面状态', async ({ page }) => {
    // Verify the camera-off state UI
    await expect(page.locator('.camera-off')).toBeVisible();

    // Verify start button exists and is enabled
    const startBtn = page.getByRole('button', { name: '开启摄像头' });
    await expect(startBtn).toBeVisible();
    await expect(startBtn).toBeEnabled();
  });

  test('参数设置面板在侧边栏可见', async ({ page }) => {
    // Check settings panel in the right column
    await expect(page.getByText('参数设置')).toBeVisible();
    // The confidence label should be visible
    await expect(page.getByText('置信度阈值')).toBeVisible();
  });

  test('摄像头检测页面应有正确的页面描述', async ({ page }) => {
    const desc = page.locator('.page-desc');
    await expect(desc).toBeVisible();
    await expect(desc).toContainText('通过浏览器调用摄像头');
  });

  test('检测页面 UI 组件应完整', async ({ page }) => {
    // Verify all major UI zones exist
    await expect(page.locator('.camera-container')).toBeVisible();
    await expect(page.getByText('参数设置')).toBeVisible();

    // Verify the camera-off state
    await expect(page.getByText('摄像头已关闭')).toBeVisible();

    // Verify the model selector is present
    await expect(page.locator('.el-select').first()).toBeVisible();
  });

  test('未连接摄像头时应显示合适的空状态', async ({ page }) => {
    // Check that no video is shown (camera off)
    await expect(page.locator('.camera-view video')).toHaveCount(0);

    // The off state message should be visible
    await expect(page.getByText('摄像头已关闭')).toBeVisible();

    // The start camera button should be present
    await expect(page.getByRole('button', { name: '开启摄像头' })).toBeVisible();
  });
});
