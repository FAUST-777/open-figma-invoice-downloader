# Comet瀏覽器AI助理自動化指南

## 📋 方法總覽

### 方法1: Selenium（功能完整，需要設定）
- ✅ 可以自動打開瀏覽器
- ✅ 可以自動導航到指定頁面
- ✅ 可以自動找到輸入框
- ❌ 需要安裝ChromeDriver
- ❌ 需要知道頁面的CSS選擇器

### 方法2: PyAutoGUI（簡單易用，推薦）
- ✅ 不需要安裝瀏覽器驅動
- ✅ 使用簡單，直接模擬鍵盤
- ✅ 適合快速測試
- ❌ 需要手動打開瀏覽器
- ❌ 需要手動點擊輸入框

## 🔧 安裝步驟

### 方法1: 安裝Selenium

```bash
# 安裝Selenium
pip3 install selenium

# 安裝ChromeDriver（Mac）
brew install chromedriver

# 或下載ChromeDriver
# https://chromedriver.chromium.org/downloads
```

### 方法2: 安裝PyAutoGUI（推薦）

```bash
pip3 install pyautogui
```

## 📖 使用方法

### 方法1: Selenium自動化

1. **找到Comet AI的輸入框選擇器**
   - 打開Comet瀏覽器
   - 進入AI助理頁面
   - 按F12打開開發者工具
   - 點擊輸入框，查看HTML元素
   - 複製CSS選擇器（例如：`textarea[placeholder='輸入訊息']`）

2. **修改腳本參數**
   ```python
   COMET_AI_URL = "https://comet.ai/chat"  # Comet AI的URL
   INPUT_SELECTOR = "textarea[placeholder='輸入訊息']"  # 輸入框選擇器
   SUBMIT_SELECTOR = "button[type='submit']"  # 提交按鈕選擇器（可選）
   ```

3. **執行腳本**
   ```bash
   python3 comet_automation.py
   ```

### 方法2: PyAutoGUI自動化（推薦）

1. **手動準備**
   - 打開Comet瀏覽器
   - 進入AI助理頁面
   - 點擊輸入框（確保游標在輸入框中）

2. **執行腳本**
   ```bash
   python3 comet_automation_simple.py
   ```

3. **腳本會自動**
   - 等待5秒（給你時間準備）
   - 自動輸入文字
   - 自動按下Enter發送

## ⏰ 定期自動化

### 使用cron（Mac/Linux）

1. **編輯crontab**
   ```bash
   crontab -e
   ```

2. **添加定時任務**
   ```bash
   # 每天上午9點執行
   0 9 * * * /usr/bin/python3 ~/OP_item_data/comet_automation_simple.py

   # 每小時執行一次
   0 * * * * /usr/bin/python3 ~/OP_item_data/comet_automation_simple.py
   ```

### 使用Python的schedule庫

```python
import schedule
import time

def job():
    # 你的自動化代碼
    automate_messages(["訊息1", "訊息2"])

# 每天9點執行
schedule.every().day.at("09:00").do(job)

# 每小時執行
schedule.every().hour.do(job)

while True:
    schedule.run_pending()
    time.sleep(60)
```

## 🔍 如何找到輸入框選擇器

1. **打開開發者工具**
   - 在Comet瀏覽器中按 `F12` 或 `Cmd+Option+I` (Mac)

2. **選擇元素**
   - 點擊開發者工具左上角的選擇工具
   - 點擊輸入框

3. **查看HTML**
   - 在Elements面板中，找到選中的元素
   - 右鍵點擊 → Copy → Copy selector

4. **常見選擇器範例**
   ```css
   /* 文字輸入框 */
   textarea[placeholder='輸入訊息']
   input[type='text']
   
   /* 可編輯div */
   div[contenteditable='true']
   
   /* 按類別 */
   .chat-input
   #message-input
   ```

## ⚠️ 注意事項

1. **PyAutoGUI安全設定**
   - 如果滑鼠移到螢幕角落，會觸發安全機制停止腳本
   - 可以設定 `pyautogui.FAILSAFE = False` 關閉（不推薦）

2. **輸入速度**
   - 預設輸入速度是0.05秒/字元
   - 可以調整 `interval` 參數

3. **延遲設定**
   - 建議在每條訊息之間設定延遲（3-5秒）
   - 避免被系統判定為機器人

4. **瀏覽器視窗**
   - 確保Comet瀏覽器視窗在前景
   - 不要最小化視窗

## 🐛 常見問題

### Q: Selenium找不到元素？
A: 
- 檢查選擇器是否正確
- 增加等待時間
- 確認頁面已完全載入

### Q: PyAutoGUI輸入錯誤？
A:
- 確認輸入框已選中
- 檢查鍵盤佈局（中英文切換）
- 增加延遲時間

### Q: 如何定期執行？
A:
- 使用cron（系統級定時任務）
- 使用Python的schedule庫
- 使用系統的Automator（Mac）

## 📝 自訂範例

```python
# 自訂訊息列表
messages = [
    "請分析以下資料：",
    "商品分類統計",
    "生成報告"
]

# 執行自動化
automate_messages(messages, delay_between=5)
```


