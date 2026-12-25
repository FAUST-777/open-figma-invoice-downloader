# 開發歷程：figma-invoice-downloader

> 從「每月手動下載 10+ 個 Figma invoice 給會計」演進到「Comet AI Browser 自動化」的三代版本

---

## 📌 一句話總結
公司有多個 Figma workspace，每月都要下載 invoice PDF 給會計。從 **Node.js Puppeteer** 起步，演進到 **Python Playwright**，最後嘗試用 **Comet AI Browser** 讓 LLM 直接操作瀏覽器 — 三代演進的「同個需求、不同實作」紀錄。

---

## 🎯 最初需求

來自對話後段（衍生自 n8n IF debug 對話）：

> 「我現在要做更小的需求 — 我想定期從 figma 裡面的 billing 抓取 invoice 的 PDF 檔案到某個資料夾，再讓 python 去把資料定期丟給 slack bot，讓機器人貼 PDF 到 slack 群」

**操作步驟**：
1. 進 Figma home
2. 點左邊 "Admin"
3. 點左邊 "billing"
4. 點右邊按鈕 "view invoice"
5. 點中間資料列表，找接近今天日期的最上面那筆
6. 右邊展開分割小介面 → 顯示當月 invoice
7. 點右下角 "Download PDF"

**下載資料夾**：`~/Downloads/Figma_invoice`

---

## 🛤️ 三代演進

### V1: Node.js + Puppeteer（2024-12）

**為什麼選 Node.js**：
- Puppeteer 是 Google Chrome 官方
- npm ecosystem 成熟
- Cookie / session 管理直覺

`nodejs-version/`：
- `saveSession.js`: 第一次跑，用真實瀏覽器登入，把 cookie 存起來
- `automateInvoice.js`: 用 saved session 自動跑流程
- `downloadFigmaInvoice.js`: 點 download PDF + 等檔案下載

**踩坑**：
- Figma 的 SPA 路由切換很快，要用 `waitForSelector` 不是 `sleep`
- "View invoice" 按鈕是在 iframe 內，要先 `frame()` 進去
- Download 完成的 event 沒有，要用 `client.send('Page.setDownloadBehavior')`

**結果**：能跑，但每次 Figma UI 改版就壞。

---

### V2: Python + Playwright（2025-12）

**為什麼換 Python**：
- 公司其他工具都 Python，少一個語言
- Playwright Python 比 Puppeteer 多一些 API
- 要跟 Slack bot 整合，Slack SDK 在 Python 比較好

`python-version/figma_invoice_downloader.py`（27KB，完整版）：
- Config 從 JSON 載入（包含帳密、下載路徑）
- 支援多 workspace 批次下載
- 支援指定月份（不只當月）
- 加 retry / 例外處理
- 整合 Slack 上傳

`download_november_invoice.py`：簡單版本，hardcode 11 月份的快速腳本

`test_figma_download.py`：把流程切片成測試 case

**踩坑**：
1. Playwright 的 `download` event 要先 `page.expect_download()` 包起來
2. Figma 用 React + 動態 className，要靠 text content / role selector
3. macOS Keychain 鎖定 session 後 cookie 失效
4. 第二次跑要重新登入 — 用 `storage_state` 持久化

---

### V3 實驗: Comet AI Browser（2025-12）

**為什麼想試 Comet**：
- 純腳本版每次 Figma UI 改就壞
- Comet AI Browser = 給 LLM 用的瀏覽器，可以用自然語言指令
- 想試試「指令式」自動化能不能比「程式式」更穩

`comet-automation/`：
- `comet_automation.py`: 用 Comet SDK 操作
- `comet_automation_simple.py`: 簡化版
- `comet_ai_automation.py`: 全 AI 版（LLM 解析網頁 + 決定點哪裡）

**指令範例**：
```python
agent.run("""
1. Go to figma.com and login (use saved session)
2. Navigate to Admin → Billing
3. Click 'View invoice'
4. Find the most recent invoice row
5. Click 'Download PDF' on the right side
6. Save to ~/Downloads/Figma_invoice/
""")
```

**評估結果**：
- ✅ 即使 Figma UI 改版，LLM 還能找到對的按鈕
- ❌ 每次 token 成本不便宜（~$0.05/run）
- ❌ 比腳本慢 5-10 倍
- ❌ 偶發誤判（點錯按鈕）
- **結論**：適合「介面變動頻繁、容錯高」的場景；不適合每月固定流程

**最終決定**：留 V2 Python 版當 production，V3 當研究參考。

---

## 💡 關鍵決策回顧

| 時間 | 決策 | 為什麼 |
|---|---|---|
| 2024-12 | V1 Node.js Puppeteer | 第一版快速 prototype |
| 2025-12 | V2 Python Playwright | 跟公司 stack 統一 + Slack 整合 |
| 2025-12 | V3 Comet AI 實驗 | 解 UI 改版維護成本 |
| 2025-12 | V2 留作 production | V3 太貴太慢 |

---

## 🧯 踩坑 Top 10

1. **Figma SPA 切換要用 `waitForSelector`** — 不是 sleep
2. **"View invoice" 在 iframe 內** — 要 `frame()` 進去
3. **Download event 在 Puppeteer 沒有** — 用 `Page.setDownloadBehavior`
4. **Playwright `expect_download()` 要包起來** — 在 click 之前
5. **macOS Keychain 鎖定 → cookie 失效** — `storage_state` JSON 持久化
6. **Figma 沒有 invoice API** — 只能爬瀏覽器
7. **多 workspace 切換用 URL** — `/files/team/{id}/billing`
8. **PDF 下載完成判定** — 等 `.pdf` 檔出現 + 等 1 秒避免半檔
9. **LLM 自動化貴** — 每月一次跑 OK，每天跑會破產
10. **Slack file_upload v1 deprecated** — 用 `files.uploadV2`

---

## 📚 完整對話索引

- [n8n + Figma Invoice 對話](<id>) — Figma invoice 需求發起（後段）

---

## 🚧 未完成 / 未來想做

- [ ] 加 GitHub Actions 雲端排程（不用本機 cron）
- [ ] 多 workspace 並行下載
- [ ] Slack 通知改成 Block Kit 格式
- [ ] 整合到統一 dashboard
- [ ] PDF OCR → 寫進財務 Sheet（金額 / 期間 / workspace name）
- [ ] 用 1Password CLI 拿密碼，不放 config json
- [ ] Comet AI 版改成 fallback（V2 失敗時才呼叫）
- [ ] 監控告警（連續 3 次失敗 → Slack 警示）

---

## 📝 部署 cheatsheet

```bash
# Python 版（production 推薦）
cd python-version/

# 1. 建虛擬環境
python3 -m venv .venv && source .venv/bin/activate
pip install playwright slack-sdk python-dotenv
playwright install chromium

# 2. 第一次跑（登入 + 存 session）
python figma_invoice_downloader.py --first-time

# 3. 後續直接跑
python figma_invoice_downloader.py --month=2025-12

# 4. 排程
crontab -e
# 每月 1 號 09:00 跑
0 9 1 * * cd /path/to/python-version && /path/.venv/bin/python figma_invoice_downloader.py
```

---

## 🆕 V4：真 Chrome + Figma 內部 API（2026-11-17）

### 為什麼重寫
用戶：「這個是很早以前的方式，可能不太可靠」。檢查舊版發現：
- 每次都用程式填 Google 帳密 → Google 會擋自動化登入；而且 **Node 版把公司 Google 密碼明碼寫在 repo**（本次已從檔案移除，但 git 歷史仍在 → 建議改密碼）
- 找 invoice 按鈕全靠猜（程式註解：「可能需要手動檢查頁面結構」），從沒對準過真頁面
- 文件寫了 cron，但從未真正排程

### 探勘結果（實測）
- `/settings/billing` 已失效（導回首頁）；真正帳單頁在 `files/team/<id>/team-admin-console/billing`
- 帳號下 7 個 team，**只有 `[OP]-team`（YOUR_TEAM_ID，Professional）是付費方案**
- 帳單頁呼叫 `GET /api/plans/team/<team_id>/invoices` → 回傳 2023-02 起全部 invoice，每張有 `invoice_pdf_url`（Stripe 公開直連，免登入）
- 每月 invoice 在 **20 號 07:07 UTC（台灣 15:07）** 開出，月費 USD 42（含稅 2）

### 決策
| 問題 | 決定 | 原因 |
|---|---|---|
| 登入方式 | 專用 Chrome 設定檔，本人手動 Google 登入一次 | Playwright 自帶瀏覽器有 `--enable-automation`/mock keychain，Google 擋、cookie 也接不起來；改「自己起真 Chrome＋CDP 連線」 |
| 抓 PDF | 讀 invoices API，不點按鈕 | DOM 改版不會壞；直接拿 Stripe PDF |
| Slack | 沿用 MS 抓資料的 Incoming Webhook（只發文字） | 用戶選擇不另申請 bot token；改附 Stripe PDF 連結，同事點了即可下載，等同傳檔 |
| 排程 | launchd 每小時 + 條件閘門 | 20 號前／已完成秒退；Mac 睡著錯過也會在醒來後補跑；出帳時間若延後自動等到 |
| 下載位置 | `~/Documents/Figma_Invoices/` | |

### 驗證
- headless 模式下登入狀態有效 ✅
- `--month 2026-10` 下載 `Figma_Invoice_YYYY-MM_XXXX.pdf`（1 頁 PDF）✅
- Slack 測試訊息發送成功 ✅
- launchd 載入，`--scheduled` 於 11/17 正確判定「還沒到 20 號」✅
- 首次正式自動抓取：2026-11-20 15:07 之後的第一個整點
