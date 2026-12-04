import { chromium, devices } from "playwright-core";
import assert from "node:assert/strict";
const base = process.env.KHANEH_SMOKE_URL ?? "http://127.0.0.1:3000";

async function main() {
  const browser = await chromium.launch({ executablePath: process.env.KHANEH_CHROMIUM ?? "/usr/bin/chromium", headless: true, args: ["--no-sandbox"] });
  try {
    const desktop = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
    const page = await desktop.newPage();
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    await page.goto(base);
    assert.equal(await page.locator("html").getAttribute("lang"), "fa");
    assert.equal(await page.locator("html").getAttribute("dir"), "rtl");
    await page.getByRole("link", { name: "میز گردو" }).first().click();
    await page.getByRole("heading", { name: "میز گردو", exact: true }).waitFor();
    await page.waitForFunction(() => document.title.includes("میز گردو از کارگاه خانه"));
    assert.match(await page.title(), /میز گردو از کارگاه خانه/);
    assert.match(await page.locator('script[type="application/ld+json"]').first().textContent(), /25000000/);
    await page.getByRole("button", { name: "افزودن به سبد خرید" }).click();
    await page.getByText("به سبد خرید اضافه شد.").waitFor();
    await page.getByRole("link", { name: "مشاهدهٔ سبد" }).click();
    await page.getByRole("link", { name: "ادامهٔ خرید" }).click();
    await page.getByRole("link", { name: "ورود به حساب" }).click();
    await page.getByRole("link", { name: "ساخت حساب" }).click();
    await page.getByLabel("نام و نام خانوادگی").fill("خریدار آزمایشی");
    const phone = "0912" + String(Math.floor(Math.random() * 10000000)).padStart(7, "0");
    await page.getByLabel("شمارهٔ همراه").fill(phone);
    await page.getByLabel("گذرواژه", { exact: true }).fill("Walnut-Cabinet-2026!");
    await page.getByRole("button", { name: "ثبت نام" }).click();
    await page.waitForURL("**/checkout");
    await page.getByRole("link", { name: "مدیریت نشانی‌ها" }).click();
    await page.getByLabel("نام گیرنده").fill("خریدار آزمایشی");
    await page.getByLabel("شمارهٔ همراه گیرنده").fill(phone);
    await page.getByLabel("استان", { exact: true }).fill("تهران");
    await page.getByLabel("شهر", { exact: true }).fill("تهران");
    await page.getByLabel("کد پستی").fill("۱۲۳۴۵۶۷۸۹۰");
    await page.getByLabel("نشانی کامل").fill("خیابان آزمایش، پلاک ۱");
    await page.getByRole("button", { name: "ذخیرهٔ نشانی" }).click();
    await page.getByText("نشانی ذخیره شد.").waitFor();
    await page.getByRole("link", { name: "بازگشت به خرید" }).click();
    await page.getByLabel("نشانی تحویل").selectOption({ index: 1 });
    await page.getByRole("button", { name: "نمایش روش‌های ارسال" }).click();
    await page.getByRole("radio", { name: /پست/ }).check();
    await page.getByRole("button", { name: "ثبت سفارش و انتخاب پرداخت" }).click();
    await page.waitForURL("**/payment/select?order=*");
    await page.getByText("روش پرداخت فعالی برای این سفارش در دسترس نیست.").waitFor();
    await page.getByRole("link", { name: "بازگشت به سفارش" }).click();
    await page.getByRole("link", { name: "پیگیری ارسال" }).click();
    await page.getByText(/پست · در انتظار ارسال/).waitFor();
    await page.goto(base + "/orders");
    await page.getByText(/در انتظار پرداخت/).waitFor();
    assert.equal(errors.length, 0, errors.join("\n"));
    const sitemap = await desktop.request.get(base + "/sitemap.xml");
    assert.ok(sitemap.ok());
    assert.match(decodeURIComponent(await sitemap.text()), /میز-گردو/);

    for (const viewport of [{ width: 768, height: 1024 }, { width: 390, height: 844 }]) {
      const context = await browser.newContext(viewport.width < 500 ? devices["iPhone 13"] : { viewport });
      const responsive = await context.newPage();
      for (const path of ["/", "/products", "/products/میز-گردو", "/account/login", "/cart"]) {
        await responsive.goto(base + path);
        assert.ok(await responsive.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 2),
          `Horizontal overflow at ${viewport.width} on ${path}`);
        assert.equal(await responsive.locator("html").getAttribute("dir"), "rtl");
      }
      await context.close();
    }
    console.log("Passed Chromium smoke: SSR, JSON-LD, Persian RTL, guest cart, registration, address, shipping, checkout, order tracking, sitemap, tablet and mobile layout.");
  } finally {
    await browser.close();
  }
}

main().catch((error) => { console.error(error); process.exitCode = 1; });
