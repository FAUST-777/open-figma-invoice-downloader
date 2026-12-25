# figma-invoice-downloader

> 每月 20 號 Figma 出帳後，自動下載當月 invoice PDF，並發 Slack 通知

## 架構（V4，2026-11 重寫）

```
launchd（每小時）──► fetch_invoice.py --scheduled
                       │ 20 號前／本月已完成 → 秒退（不開瀏覽器）
                       ▼
          headless 真 Google Chrome（專用設定檔 ~/.figma-invoice-chrome，沿用你的登入）
                       │ CDP
                       ▼
          GET https://www.figma.com/api/plans/team/<team_id>/invoices
                       │ 取本月 state=paid 那張的 invoice_pdf_url（Stripe 直連）
                       ▼
          下載 PDF → ~/Documents/Figma_Invoices/Figma_Invoice_YYYY-MM_<編號>.pdf
                       ▼
          Slack webhook：月份／編號／金額／期間／本機路徑／Stripe PDF 連結
```

**為什麼比舊版可靠**
- 不自動化 Google 登入：你本人在專用 Chrome 裡登入一次，之後沿用 cookie（Google 會擋自動化登入）
- 不點按鈕、不猜 DOM：直接讀 Figma 網頁本身在用的 invoices API，改版也不容易壞
- PDF 是 Stripe 公開連結：下載不需要登入，Slack 裡的連結同事點了就能下載

## 安裝

```bash
python3 -m venv .venv && .venv/bin/pip install playwright   # 不需要 playwright install（用系統 Chrome）
cp bot/config.example.json bot/config.json                   # 填 slack_webhook_url
.venv/bin/python bot/login.py                                # 跳出 Chrome → 用 Google 登入 Figma → ⌘Q
cp launchd/com.example.figma-invoice.plist ~/Library/LaunchAgents/
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.example.figma-invoice.plist
```

## 常用指令

| 目的 | 指令 |
|---|---|
| 列出全部 invoice | `.venv/bin/python bot/fetch_invoice.py --list` |
| 補抓某月 | `.venv/bin/python bot/fetch_invoice.py --month 2026-10` |
| 重抓並重發 Slack | `... --month 2026-10 --force` |
| 只下載不發 Slack | `... --no-slack` |
| 登入過期重登 | `.venv/bin/python bot/login.py` |
| 看排程紀錄 | `cat logs/figma-invoice.log` |
| 看已抓過哪些月 | `cat ~/.figma-invoice-state.json` |

## 通知規則
- ✅ 下載成功：Slack 一則＋Mac 通知
- ⚠️ 登入過期：Slack＋Mac 通知（6 小時內不重發），重登後下一小時自動補抓
- ⚠️ 22 號仍沒出帳：Slack＋Mac 通知（每天最多一次）
- ❌ 其他錯誤：Slack＋Mac 通知（6 小時內不重發）

## legacy/
V1 Puppeteer / V2 Playwright / V3 Comet AI 舊版，保留作紀錄，不再使用。
