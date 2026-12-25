const puppeteer = require('puppeteer');

(async () => {
  const browser = await puppeteer.launch({
    headless: false, // 打开有头模式以便手动操作
    userDataDir: './user_data', // 指定持久化会话存储目录
  });

  const page = await browser.newPage();

  try {
    // 打开 Figma 登录页面
    await page.goto('https://www.figma.com/login', { waitUntil: 'networkidle2' });

    console.log('Please log in manually and complete two-step verification.');
    console.log('Do not close the browser until you have completed the login.');

    // 等待用户完成登录和验证
    await new Promise((resolve) => setTimeout(resolve, 60000)); // 等待 60 秒（可调整时间）
    console.log('Login session saved. Future logins will reuse this session.');

  } catch (error) {
    console.error('Error during login:', error.message);
  } finally {
    await browser.close();
  }
})();