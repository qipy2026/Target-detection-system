import { test, expect } from '@playwright/test';
import path from 'path';

const FIXTURES_DIR = path.resolve(__dirname, '../fixtures');

test.describe('视频目标检测', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/detection/video');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(1500);
  });

  test('应正确显示视频检测页面布局', async ({ page }) => {
    // Verify page title and description
    await expect(page.getByRole('heading', { name: '视频目标检测' })).toBeVisible();
    await expect(page.getByText('上传视频文件，系统将通过 Celery 异步任务进行逐帧检测')).toBeVisible();

    // Verify upload zone
    await expect(page.getByText('点击或拖拽视频文件到此区域')).toBeVisible();
    await expect(page.getByText('支持 MP4/AVI/MOV 格式，最大 500MB')).toBeVisible();

    // Verify parameter section
    await expect(page.getByText('检测参数')).toBeVisible();
    await expect(page.getByText('检测模型')).toBeVisible();

    // Verify submit button is disabled initially
    const submitBtn = page.getByRole('button', { name: '提交检测' });
    await expect(submitBtn).toBeVisible();
    await expect(submitBtn).toBeDisabled();
  });

  test('应上传视频文件并显示文件信息', async ({ page }) => {
    // Upload test video using the upload zone
    const [fileChooser] = await Promise.all([
      page.waitForEvent('filechooser', { timeout: 5000 }),
      page.locator('.upload-zone').click(),
    ]);
    await fileChooser.setFiles(path.join(FIXTURES_DIR, 'test_video.mp4'));

    // Verify file info appears (the tag contains the filename)
    await expect(page.getByText('test_video.mp4').first()).toBeVisible({ timeout: 5000 });

    // Verify submit button becomes enabled
    await expect(page.getByRole('button', { name: '提交检测' })).toBeEnabled();
  });

  test('应提交视频检测任务并显示确认信息', async ({ page }) => {
    // Upload video
    const [fileChooser] = await Promise.all([
      page.waitForEvent('filechooser', { timeout: 5000 }),
      page.locator('.upload-zone').click(),
    ]);
    await fileChooser.setFiles(path.join(FIXTURES_DIR, 'test_video.mp4'));
    await expect(page.getByText('test_video.mp4').first()).toBeVisible({ timeout: 5000 });

    // Click submit button
    await page.getByRole('button', { name: '提交检测' }).click();

    // Wait for the API response and check for success text
    // The template shows: <el-result icon="success" title="任务已提交"> when successful
    await expect(page.getByText('任务已提交').first()).toBeVisible({ timeout: 20000 });

    // Verify the task ID is shown
    await expect(page.getByText('任务 ID:').first()).toBeVisible({ timeout: 5000 });
  });

  test('提交后应有前往检测历史的导航链接', async ({ page }) => {
    // Upload and submit video
    const [fileChooser] = await Promise.all([
      page.waitForEvent('filechooser', { timeout: 5000 }),
      page.locator('.upload-zone').click(),
    ]);
    await fileChooser.setFiles(path.join(FIXTURES_DIR, 'test_video.mp4'));
    await expect(page.getByText('test_video.mp4').first()).toBeVisible({ timeout: 5000 });

    await page.getByRole('button', { name: '提交检测' }).click();
    await page.waitForTimeout(2000);

    // Check for "前往检测历史" button
    const historyBtn = page.locator('.el-result__extra').getByRole('button');
    await expect(historyBtn).toBeVisible({ timeout: 20000 });

    // Click and verify navigation
    await historyBtn.click();
    await page.waitForURL('/history', { timeout: 10000 });
    await expect(page.getByRole('heading', { name: '检测历史' })).toBeVisible();
  });

  test('应允许选择检测模型', async ({ page }) => {
    // Verify model selector by checking the label
    await expect(page.getByText('检测模型')).toBeVisible();

    // Click the select to open dropdown
    await page.locator('.el-select').first().click();
    await page.waitForTimeout(500);

    const dropdown = page.locator('.el-select-dropdown');
    await expect(dropdown).toBeVisible({ timeout: 5000 });

    // Verify options exist
    const options = dropdown.locator('.el-select-dropdown__item');
    const count = await options.count();
    expect(count).toBeGreaterThan(0);
  });

  test('应显示置信度和 IoU 滑块值', async ({ page }) => {
    // Verify the slider values are shown
    const sliderValues = page.locator('.slider-value');
    await expect(sliderValues.nth(0)).toBeVisible();
    await expect(sliderValues.nth(1)).toBeVisible();

    const confVal = await sliderValues.nth(0).textContent();
    const iouVal = await sliderValues.nth(1).textContent();
    expect(parseFloat(confVal!)).toBeGreaterThan(0);
    expect(parseFloat(iouVal!)).toBeGreaterThan(0);
  });
});
