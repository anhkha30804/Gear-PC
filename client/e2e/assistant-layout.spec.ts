import {expect, test} from "@playwright/test";

const WIDTHS = [375, 768, 1024, 1280, 1440];

test.beforeEach(async ({page}) => {
  // A visitor, so that no backend is needed.
  await page.route(/\/api\/(backend|ai)\//, (route) => route.fulfill({status: 401, json: {data: null, message: "UNAUTHORIZED", errors: []}}));
});

for (const width of WIDTHS) {
  test(`the assistant fits a ${width}px screen`, async ({page}) => {
    await page.setViewportSize({width, height: 800});
    await page.goto("/vi/assistant");
    const box = page.locator("textarea");
    await expect(box).toBeInViewport({ratio: 1});
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    const last = page.locator("header").first().locator("a:visible, button:visible").last();
    if (width >= 1024) await expect(last).toBeInViewport({ratio: 1});
  });
}

test("the Ask AI button leaves the total bar of the PC builder free", async ({page}) => {
  await page.setViewportSize({width: 375, height: 800});
  await page.goto("/vi/build-pc");
  const button = await page.getByRole("link", {name: "Hỏi AI"}).last().boundingBox();
  const view = await page.getByRole("link", {name: "Xem cấu hình"}).boundingBox();
  expect(button && view && button.y + button.height <= view.y).toBe(true);
});

test("a visitor signs in without losing the question", async ({page}) => {
  await page.goto("/vi/assistant");
  await page.getByRole("button", {name: "Tìm card màn hình dưới 10 triệu"}).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.locator("textarea")).toHaveValue("Tìm card màn hình dưới 10 triệu");
});
