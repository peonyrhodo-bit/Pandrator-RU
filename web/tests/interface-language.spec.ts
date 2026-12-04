import { expect, test } from '@playwright/test';

test.use({ storageState: { cookies: [], origins: [] } });

test('Russian is the default and the English preference survives reload', async ({
  page
}) => {
  await page.setViewportSize({ width: 360, height: 800 });
  await page.goto('/');
  await expect(
    page.getByRole('heading', { name: 'Вход в рабочую область' })
  ).toBeVisible();

  await page.getByLabel('Пароль владельца').fill('incorrect-fixture-password');
  await page.getByRole('button', { name: 'Войти' }).click();
  await expect(
    page.getByText('Неверный пароль.', { exact: true })
  ).toBeVisible();

  await page.getByRole('button', { name: 'English' }).click();
  await expect(
    page.getByRole('heading', { name: 'Open your workspace' })
  ).toBeVisible();
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  await page.getByRole('button', { name: 'Русский' }).click();

  await page.getByLabel('Пароль владельца').fill('pandrator-e2e');
  await page.getByRole('button', { name: 'Войти' }).click();
  await expect(
    page.getByRole('heading', { name: 'Создать проект' })
  ).toBeVisible();

  await page.getByRole('button', { name: 'Открыть навигацию' }).click();
  await expect(
    page.getByRole('link', { name: 'Звуки и музыка' })
  ).toBeVisible();
  await page.getByRole('link', { name: 'Звуки и музыка' }).click();
  await expect(
    page.getByRole('heading', { name: 'Звуки и музыка' })
  ).toBeVisible();
  await expect(page.locator('html')).toHaveAttribute('lang', 'ru');
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth)
  ).toBeLessThanOrEqual(360);
});
