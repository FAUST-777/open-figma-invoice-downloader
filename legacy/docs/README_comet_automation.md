# Comet 瀏覽器 AI 助理自動化程式使用說明

## 功能說明

這個程式可以定期自動化在 Comet 瀏覽器的 AI 助理輸入框輸入指定文字。

## 安裝步驟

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

# 安裝 schedule（用於定期執行）
pip install schedule
```

### 2. 設定程式

編輯 `comet_config.json` 設定檔：

```json
{
  "comet_browser_path": "",  // Comet 瀏覽器路徑（留空則自動尋找）
  "target_url": "https://your-ai-assistant-url.com",  // AI 助理頁面 URL
  "input_text": "你好，請幫我分析一下今天的數據",  // 要輸入的文字
  "input_selector": "",  // 輸入框 CSS 選擇器（留空則自動尋找）
  "submit_button_selector": "",  // 提交按鈕選擇器（可選）
  "wait_time_after_input": 2,  // 輸入後等待時間（秒）
  "headless": false,  // false=顯示瀏覽器, true=背景執行
  "timeout": 30000,  // 超時時間（毫秒）
  "schedule_times": ["09:00", "14:00", "18:00"],  // 定期執行時間
  "log_file": "comet_automation.log"  // 日誌檔案名稱
}
```

### 3. 如何找到輸入框的 CSS 選擇器

#### 方法一：使用瀏覽器開發者工具

1. 在 Comet 瀏覽器中打開 AI 助理頁面
2. 按 `F12` 或右鍵選擇「檢查元素」
3. 點擊左上角的「選擇元素」工具（或按 `Ctrl+Shift+C`）
4. 點擊 AI 助理的輸入框
5. 在開發者工具中，右鍵點擊選中的元素
6. 選擇「Copy」→「Copy selector」
7. 將複製的選擇器貼到設定檔的 `input_selector` 欄位

#### 方法二：讓程式自動尋找

如果 `input_selector` 留空，程式會自動嘗試尋找輸入框。如果找不到，請使用方法一。

### 4. 執行程式

#### 立即執行一次

```bash
python comet_ai_automation.py
# 選擇選項 1
```

#### 定期自動執行

```bash
python comet_ai_automation.py
# 選擇選項 2
```

程式會根據 `schedule_times` 中的時間自動執行。

### 5. 使用系統排程（替代方案）

如果不想讓程式一直運行，可以使用系統的 cron（macOS/Linux）或工作排程器（Windows）：

#### macOS/Linux (cron)

```bash
# 編輯 crontab
crontab -e

# 添加以下行（每天 09:00 執行）
0 9 * * * cd ~/OP_item_data && ~/OP_item_data/venv/bin/python comet_ai_automation.py <<< "1"
```

#### Windows (工作排程器)

1. 打開「工作排程器」
2. 建立基本工作
3. 設定觸發條件（例如：每天 09:00）
4. 設定動作：啟動程式
   - 程式：`C:\path\to\venv\Scripts\python.exe`
   - 引數：`comet_ai_automation.py`
   - 開始於：`C:\path\to\OP_item_data`

## 常見問題

### Q1: 找不到 Comet 瀏覽器

**解決方法：**
1. 手動指定 Comet 瀏覽器路徑：
   - macOS: `/Applications/Comet.app/Contents/MacOS/Comet`
   - Windows: `C:\Program Files\Comet\Comet.exe`
   - 將路徑填入 `comet_browser_path`

2. 或者使用系統預設的 Chromium 瀏覽器（程式會自動使用）

### Q2: 無法找到輸入框

**解決方法：**
1. 使用瀏覽器開發者工具找到輸入框的 CSS 選擇器
2. 將選擇器填入設定檔的 `input_selector`
3. 常見的選擇器範例：
   - `textarea[placeholder="輸入訊息"]`
   - `#chat-input`
   - `.message-input textarea`

### Q3: 輸入後沒有提交

**解決方法：**
1. 找到提交按鈕的 CSS 選擇器
2. 填入設定檔的 `submit_button_selector`
3. 或者程式會自動按 Enter 鍵提交

### Q4: 需要登入才能使用 AI 助理

**解決方法：**
1. 在 Comet 瀏覽器中先手動登入一次
2. 使用 `headless: false` 模式，讓瀏覽器保持登入狀態
3. 或者使用瀏覽器的使用者資料目錄（需要修改程式碼）

### Q5: 定期執行時程式關閉了

**解決方法：**
1. 使用系統的 cron 或工作排程器（見上方說明）
2. 或者使用 `nohup`（macOS/Linux）讓程式在背景執行：
   ```bash
   nohup python comet_ai_automation.py <<< "2" > output.log 2>&1 &
   ```

## 進階設定

### 使用不同的瀏覽器使用者資料

如果需要保持登入狀態，可以修改程式碼使用特定的使用者資料目錄：

```python
# 在 input_text_to_ai 方法中
context = browser.new_context(
    user_data_dir="/path/to/user/data"
)
page = context.new_page()
```

### 處理需要驗證碼的情況

如果 AI 助理需要驗證碼，目前程式無法自動處理。建議：
1. 使用 `headless: false` 模式，手動輸入驗證碼
2. 或者尋找 API 方式直接呼叫 AI 助理

## 日誌檔案

程式執行記錄會保存在 `comet_automation.log` 檔案中，可以查看執行歷史和錯誤訊息。

## 注意事項

1. 請確保 Comet 瀏覽器已安裝
2. 請確保網路連線正常
3. 如果 AI 助理頁面需要登入，請先手動登入
4. 定期執行時，請確保電腦不會進入睡眠模式
5. 建議先在非 headless 模式下測試，確認一切正常後再切換到 headless 模式



