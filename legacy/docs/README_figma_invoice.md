# Figma Invoice PDF 自動下載程式

## 📋 功能說明

這個程式可以自動從 Figma 下載當月的 invoice PDF 檔案。可以設定為每月 20 號自動執行。

## 🚀 安裝步驟

### 1. 安裝必要的 Python 套件

```bash
# 啟動虛擬環境（如果有的話）
source venv/bin/activate  # macOS/Linux
# 或
venv\Scripts\activate  # Windows

# 安裝 Playwright
pip install playwright

# 安裝 Playwright 瀏覽器
playwright install chromium
```

### 2. 設定程式

編輯 `figma_config.json` 設定檔：

```json
{
  "figma_email": "your-email@example.com",
  "figma_password": "your-password",
  "download_dir": "./figma_invoices",
  "headless": false,
  "timeout": 60000,
  "wait_after_login": 5,
  "wait_after_navigation": 3,
  "billing_url": "https://www.figma.com/settings/billing",
  "log_file": "figma_invoice_downloader.log"
}
```

**設定說明：**
- `figma_email`: 您的 Figma 帳號 Email
- `figma_password`: 您的 Figma 帳號密碼
- `download_dir`: PDF 檔案下載的目錄（預設：`./figma_invoices`）
- `headless`: 是否在背景執行（`false`=顯示瀏覽器，`true`=背景執行）
- `timeout`: 超時時間（毫秒）
- `wait_after_login`: 登入後等待時間（秒）
- `wait_after_navigation`: 頁面導航後等待時間（秒）
- `billing_url`: Figma Billing 頁面 URL
- `log_file`: 日誌檔案名稱

## 📖 使用方法

### 方法 1: 手動執行

```bash
python figma_invoice_downloader.py
```

### 方法 2: 設定定期自動執行（每月 20 號）

#### macOS/Linux (使用 cron)

1. **編輯 crontab**
   ```bash
   crontab -e
   ```

2. **添加定時任務**
   ```bash
   # 每月 20 號上午 10 點執行
   0 10 20 * * cd ~/OP_item_data && ~/OP_item_data/venv/bin/python figma_invoice_downloader.py >> ~/OP_item_data/figma_cron.log 2>&1
   ```

   **說明：**
   - `0 10 20 * *`: 每月 20 號上午 10 點
   - `cd ~/OP_item_data`: 切換到專案目錄
   - `~/OP_item_data/venv/bin/python`: Python 直譯器路徑（使用虛擬環境）
   - `figma_invoice_downloader.py`: 要執行的腳本
   - `>> .../figma_cron.log 2>&1`: 將輸出寫入日誌檔案

3. **檢查 crontab 設定**
   ```bash
   crontab -l
   ```

#### macOS (使用 launchd - 推薦)

1. **建立 plist 檔案**

   建立檔案：`~/Library/LaunchAgents/com.figma.invoice.downloader.plist`

   ```xml
   <?xml version="1.0" encoding="UTF-8"?>
   <!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
   <plist version="1.0">
   <dict>
       <key>Label</key>
       <string>com.figma.invoice.downloader</string>
       <key>ProgramArguments</key>
       <array>
           <string>~/OP_item_data/venv/bin/python</string>
           <string>~/OP_item_data/figma_invoice_downloader.py</string>
       </array>
       <key>WorkingDirectory</key>
       <string>~/OP_item_data</string>
       <key>StartCalendarInterval</key>
       <dict>
           <key>Day</key>
           <integer>20</integer>
           <key>Hour</key>
           <integer>10</integer>
           <key>Minute</key>
           <integer>0</integer>
       </dict>
       <key>StandardOutPath</key>
       <string>~/OP_item_data/figma_launchd.log</string>
       <key>StandardErrorPath</key>
       <string>~/OP_item_data/figma_launchd_error.log</string>
   </dict>
   </plist>
   ```

2. **載入 launchd 任務**
   ```bash
   launchctl load ~/Library/LaunchAgents/com.figma.invoice.downloader.plist
   ```

3. **檢查任務狀態**
   ```bash
   launchctl list | grep figma
   ```

4. **卸載任務（如果需要）**
   ```bash
   launchctl unload ~/Library/LaunchAgents/com.figma.invoice.downloader.plist
   ```

#### Windows (使用工作排程器)

1. **開啟工作排程器**
   - 搜尋「工作排程器」並開啟

2. **建立基本工作**
   - 點擊「建立基本工作」
   - 名稱：`Figma Invoice Downloader`
   - 觸發程序：每月
   - 開始日期：當月 20 號
   - 動作：啟動程式
   - 程式或腳本：`C:\path\to\venv\Scripts\python.exe`
   - 引數：`figma_invoice_downloader.py`
   - 開始於：專案目錄路徑

## 🔍 故障排除

### 問題 1: 登入失敗

**可能原因：**
- Email 或密碼錯誤
- Figma 使用 SSO 登入（需要手動處理）
- 需要 2FA 驗證

**解決方法：**
1. 檢查 `figma_config.json` 中的帳號密碼是否正確
2. 如果使用 SSO，可能需要手動登入後再執行
3. 如果使用 2FA，可能需要調整程式碼以處理 2FA

### 問題 2: 找不到 invoice 連結

**可能原因：**
- Figma 頁面結構改變
- Invoice 尚未生成（通常在計費後才會出現）

**解決方法：**
1. 手動檢查 Figma Billing 頁面，確認 invoice 是否存在
2. 如果頁面結構改變，可能需要更新程式碼中的選擇器
3. 確認當月的 invoice 已經生成

### 問題 3: 下載失敗

**可能原因：**
- 下載目錄權限問題
- 網路連線問題
- 瀏覽器下載設定問題

**解決方法：**
1. 檢查下載目錄是否有寫入權限
2. 檢查網路連線
3. 嘗試設定 `headless: false` 以查看瀏覽器行為

### 問題 4: 程式執行時間過長

**可能原因：**
- 網路速度慢
- 頁面載入時間長

**解決方法：**
1. 增加 `timeout` 設定值
2. 增加 `wait_after_login` 和 `wait_after_navigation` 的時間

## 📝 日誌檔案

程式會自動記錄執行日誌到 `figma_invoice_downloader.log` 檔案。如果遇到問題，可以查看日誌檔案了解詳細資訊。

## 🔒 安全性建議

1. **保護設定檔**
   - 不要將 `figma_config.json` 提交到版本控制系統
   - 將 `figma_config.json` 加入 `.gitignore`

2. **使用環境變數（進階）**
   - 可以修改程式碼，從環境變數讀取帳號密碼
   - 避免在設定檔中明文儲存密碼

3. **定期更新密碼**
   - 定期更新 Figma 帳號密碼
   - 更新設定檔中的密碼

## 📁 檔案結構

```
OP_item_data/
├── figma_invoice_downloader.py    # 主程式
├── figma_config.json              # 設定檔
├── figma_invoices/                # 下載的 PDF 檔案目錄
│   ├── Invoice_2025_01.pdf
│   ├── Invoice_2025_02.pdf
│   └── ...
├── figma_invoice_downloader.log   # 日誌檔案
└── README_figma_invoice.md        # 說明文件
```

## 🎯 進階設定

### 自訂檔案名稱格式

如果需要自訂下載檔案的命名格式，可以修改 `get_current_month_invoice_name()` 方法：

```python
def get_current_month_invoice_name(self) -> str:
    now = datetime.now()
    # 自訂格式，例如：Figma_Invoice_2025-01.pdf
    month_str = now.strftime('%Y-%m')
    return f"Figma_Invoice_{month_str}.pdf"
```

### 處理多個 Figma 帳號

如果需要處理多個 Figma 帳號，可以：

1. 建立多個設定檔（`figma_config_account1.json`, `figma_config_account2.json`）
2. 修改程式碼以接受設定檔參數
3. 分別設定 cron job 執行

## 📞 支援

如果遇到問題，請：

1. 查看日誌檔案 `figma_invoice_downloader.log`
2. 檢查 Figma 頁面結構是否改變
3. 確認帳號密碼是否正確
4. 確認當月的 invoice 是否已經生成

## 🔄 更新日誌

- **2025-01**: 初始版本
  - 支援自動登入 Figma
  - 支援自動下載當月 invoice PDF
  - 支援定期自動執行

