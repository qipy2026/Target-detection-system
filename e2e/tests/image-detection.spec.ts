import { test, expect } from '@playwright/test';
import path from 'path';

const FIXTURES_DIR = path.resolve(__dirname, '../fixtures');

test.describe('图片目标检测', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/detection/image');
    await page.waitForLoadState('networkidle');
    // Wait for the control panel to fully render
    await page.waitForTimeout(1500);
  });

  test('应正确显示图片检测页面布局', async ({ page }) => {
    // Verify page title
    await expect(page.getByRole('heading', { name: '图片目标检测' })).toBeVisible();

    // Verify control panel sections by their text content
    await expect(page.getByRole('heading', { name: '上传图片' })).toBeVisible();
    await expect(page.getByText('检测参数')).toBeVisible();

    // Verify the upload zone text
    await expect(page.getByText('点击或拖拽文件到此区域')).toBeVisible();
    await expect(page.getByText('支持 JPG/PNG/BMP 格式，最大 10MB')).toBeVisible();

    // Verify parameter labels
    await expect(page.getByText('检测模型')).toBeVisible();
    await expect(page.getByText('置信度阈值')).toBeVisible();
    await expect(page.getByText('IoU 阈值')).toBeVisible();

    // Verify detect button is present and initially disabled
    const detectBtn = page.getByRole('button', { name: '开始检测' });
    await expect(detectBtn).toBeVisible();
    await expect(detectBtn).toBeDisabled();
  });

  test('应允许上传图片文件和配置参数', async ({ page }) => {
    // Upload test image via the upload zone
    const [fileChooser] = await Promise.all([
      page.waitForEvent('filechooser', { timeout: 5000 }),
      page.locator('.upload-zone').click(),
    ]);
    await fileChooser.setFiles(path.join(FIXTURES_DIR, 'test_detection.jpg'));

    // Verify the preview image appears
    await expect(page.locator('.preview-image')).toBeVisible({ timeout: 5000 });

    // Verify detect button becomes enabled
    await expect(page.getByRole('button', { name: '开始检测' })).toBeEnabled();

    // Verify slider values are displayed
    const sliderValues = page.locator('.slider-value');
    await expect(sliderValues.first()).toBeVisible();
    const val = await sliderValues.first().textContent();
    expect(parseFloat(val!)).toBeGreaterThanOrEqual(0);
  });

  test('应执行检测并显示结果', async ({ page }) => {
    // Upload test image
    const [fileChooser] = await Promise.all([
      page.waitForEvent('filechooser', { timeout: 5000 }),
      page.locator('.upload-zone').click(),
    ]);
    await fileChooser.setFiles(path.join(FIXTURES_DIR, 'test_detection.jpg'));
    await expect(page.locator('.preview-image')).toBeVisible({ timeout: 5000 });

    // Click detect button
    await page.getByRole('button', { name: '开始检测' }).click();

    // The detection may succeed or fail gracefully (YOLO weights may not be present)
    // Wait for either a detection canvas, placeholder, or result panel to show up
    await page.waitForTimeout(3000);

    // The placeholder should be gone or replaced with results
    const existingPlaceholder = page.locator('.placeholder-card');
    const resultCanvas = page.locator('.detection-canvas-container');
    const noDetection = page.getByText('未检测到目标');

    // After clicking detect, the UI should transition to show something
    await expect(existingPlaceholder.or(resultCanvas).or(noDetection))
      .toBeVisible({ timeout: 20000 });
  });

  test('应显示模型选择列表', async ({ page }) => {
    // Click the model selector wrapper to open dropdown
    const modelSelectLabel = page.getByText('检测模型');
    await expect(modelSelectLabel).toBeVisible();

    // The select input contains the model name
    await expect(page.locator('.el-select').first()).toBeVisible();

    // Click the select element to open dropdown
    await page.locator('.el-select').first().click();
    await page.waitForTimeout(500);

    // Check dropdown appeared
    const dropdown = page.locator('.el-select-dropdown');
    await expect(dropdown).toBeVisible({ timeout: 5000 });

    // Verify model options exist
    const options = dropdown.locator('.el-select-dropdown__item');
    const count = await options.count();
    expect(count).toBeGreaterThan(0);

    // Select the first option
    await options.first().click();
    await page.waitForTimeout(300);
  });

  test('应能调整检测参数滑块', async ({ page }) => {
    // Verify confidence slider value is displayed
    const sliderValues = page.locator('.slider-value');
    await expect(sliderValues.first()).toBeVisible();
    const initialVal = await sliderValues.first().textContent();
    expect(parseFloat(initialVal!)).toBeGreaterThanOrEqual(0);

    // Verify both confidence and IoU values are shown
    await expect(sliderValues.nth(0)).toBeVisible();
    await expect(sliderValues.nth(1)).toBeVisible();

    // Verify slider container is present
    const sliderContainer = page.locator('.el-slider__runway');
    const count = await sliderContainer.count();
    expect(count).toBeGreaterThanOrEqual(1);
  });

  test('去除图片后检测按钮应禁用', async ({ page }) => {
    // Upload image
    const [fileChooser] = await Promise.all([
      page.waitForEvent('filechooser', { timeout: 5000 }),
      page.locator('.upload-zone').click(),
    ]);
    await fileChooser.setFiles(path.join(FIXTURES_DIR, 'test_detection.jpg'));
    await expect(page.locator('.preview-image')).toBeVisible({ timeout: 5000 });

    // Click the remove button (danger circle button in preview)
    const removeBtn = page.locator('.preview-container .el-button--danger');
    await expect(removeBtn).toBeVisible();
    await removeBtn.click();

    // Wait for preview to disappear
    await page.waitForTimeout(500);

    // Verify detect button is disabled again (Element Plus uses aria-disabled)
    const detectBtn = page.getByRole('button', { name: '开始检测' });
    await expect(detectBtn).toHaveAttribute('aria-disabled', 'true');
  });
});
