const puppeteer = require('puppeteer');
const fs = require('fs');

(async () => {
  const browser = await puppeteer.launch({ headless: false }); // 打开有头模式
  const page = await browser.newPage();

  try {
    // 打开 Figma 登录页面
    await page.goto('https://www.figma.com/login', { waitUntil: 'networkidle2' });

    // 找到并点击 Google 登录按钮
    const googleLoginButton = await page.evaluateHandle(() =>
      Array.from(document.querySelectorAll('button')).find(
        (btn) =>
          btn.innerText.includes('Continue with Google') || // 检查按钮文本
          btn.textContent.includes('Continue with Google')
      )
    );
    if (!googleLoginButton) {
      throw new Error("Google login button not found!");
    }
    await googleLoginButton.click();

    // 监听弹出窗口
    const [popup] = await Promise.all([
      new Promise((resolve) => browser.once('targetcreated', resolve)),
      console.log('Waiting for Google login popup...'),
    ]);
    const popupPage = await popup.page();

    if (!popupPage) {
      throw new Error('Google login popup not found!');
    }

    // 输入 Google Email
    await popupPage.waitForSelector('input[type="email"]', { visible: true });
    await popupPage.type('input[type="email"]', process.env.GOOGLE_EMAIL, { delay: 100 });
    await popupPage.click('#identifierNext'); // 点击 "下一步"

    // 输入 Google Password
    await popupPage.waitForSelector('input[type="password"]', { visible: true });
    await popupPage.type('input[type="password"]', process.env.GOOGLE_PASSWORD, { delay: 100 });
    await popupPage.click('#passwordNext'); // 点击 "下一步"


    // 等待登录完成并返回主页面
    await popupPage.waitForNavigation({ waitUntil: 'networkidle2' });
    console.log('Google login successful!');

    // 回到主页面，跳转到 Figma Billing 页面
    await page.goto('https://www.figma.com/settings/billing', { waitUntil: 'networkidle2' });

    // 找到 Invoice PDF 链接并下载
    const downloadLink = await page.evaluateHandle(() =>
      Array.from(document.querySelectorAll('a')).find((a) =>
        a.textContent.includes('Download Invoice')
      )
    );
    if (!downloadLink) {
      throw new Error("Invoice download link not found!");
    }
    const href = await page.evaluate((link) => link.href, downloadLink);

    // 下载文件
    const response = await page.goto(href);
    const buffer = await response.buffer();
    fs.writeFileSync('invoice.pdf', buffer);

    console.log('Invoice downloaded successfully!');
  } catch (error) {
    console.error('Error:', error.message);
  } finally {
    await browser.close();
  }
})();