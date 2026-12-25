const puppeteer = require('puppeteer');
const fs = require('fs');
const path = require('path');

(async () => {
  const downloadPath = path.resolve('./downloads'); // 设置下载路径
  const browser = await puppeteer.launch({
    headless: false,
    userDataDir: './user_data', // 使用持久化登录
  });

  const page = await browser.newPage();

  try {
    // 设置下载行为，避免弹窗
    const client = await page.target().createCDPSession();
    await client.send('Page.setDownloadBehavior', {
      behavior: 'allow',
      downloadPath: downloadPath,
    });

    // 打开 Billing 页面
    await page.goto(
      'https://www.figma.com/files/team/YOUR_TEAM_ID/team-admin-console/billing?fuid=1097376536212829398',
      { waitUntil: 'networkidle2' }
    );

    // 提取发票信息
    const invoices = await page.$$eval(
      'div.entity--adminTableRow--ma0ao',
      (rows) =>
        rows.slice(1).map((row) => {
          const date = row.querySelector('.invoices_table--colDate--pZCFN div')?.innerText || '';
          const viewLink = row.querySelector('a.invoices_table--link--ipo4O')?.href || '';
          return { date, viewLink };
        })
    );

    if (!invoices || invoices.length === 0) {
      throw new Error('No invoice rows found in the table.');
    }

    console.log('Invoices found:', invoices);

    // 获取最新发票
    const latestInvoice = invoices.find((invoice) => invoice.viewLink);
    if (!latestInvoice) {
      throw new Error('No "View invoice" link found.');
    }

    console.log('Downloading latest invoice:', latestInvoice);

    // 打开最新发票的下载链接
    await page.goto(latestInvoice.viewLink, { waitUntil: 'networkidle2' });

    console.log(`Invoice downloaded successfully to ${downloadPath}`);
  } catch (error) {
    console.error('Error during automated task:', error.message);
  } finally {
    await browser.close();
  }
})();