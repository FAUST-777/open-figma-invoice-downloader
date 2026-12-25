# -*- coding: utf-8 -*-
"""
Comet瀏覽器AI助理自動化腳本
使用Selenium自動輸入文字並按下輸入
"""
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options

def setup_comet_browser():
    """設定Comet瀏覽器"""
    chrome_options = Options()
    
    # 如果Comet是基於Chromium的，可以使用Chrome驅動
    # 如果需要使用Comet的特定路徑，取消下面的註解並修改路徑
    # chrome_options.binary_location = "/Applications/Comet.app/Contents/MacOS/Comet"
    
    # 保持瀏覽器開啟
    chrome_options.add_experimental_option("detach", True)
    
    # 其他選項
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    
    # 初始化驅動
    try:
        driver = webdriver.Chrome(options=chrome_options)
        return driver
    except Exception as e:
        print(f"無法啟動瀏覽器: {e}")
        print("請確保已安裝ChromeDriver或Comet瀏覽器驅動")
        return None

def send_message_to_comet_ai(driver, message, input_selector=None, submit_selector=None):
    """
    發送訊息到Comet AI助理
    
    Args:
        driver: Selenium WebDriver實例
        message: 要發送的訊息
        input_selector: 輸入框的CSS選擇器（如果已知）
        submit_selector: 提交按鈕的CSS選擇器（如果已知）
    """
    try:
        # 方法1: 如果知道輸入框的選擇器
        if input_selector:
            input_element = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, input_selector))
            )
            input_element.clear()
            input_element.send_keys(message)
            
            # 如果有提交按鈕
            if submit_selector:
                submit_button = driver.find_element(By.CSS_SELECTOR, submit_selector)
                submit_button.click()
            else:
                # 直接按Enter
                input_element.send_keys(Keys.RETURN)
        else:
            # 方法2: 自動尋找輸入框（常見的AI助理輸入框）
            # 嘗試常見的選擇器
            common_selectors = [
                "textarea[placeholder*='message']",
                "textarea[placeholder*='輸入']",
                "textarea[placeholder*='Message']",
                "input[type='text'][placeholder*='message']",
                "input[type='text'][placeholder*='輸入']",
                "div[contenteditable='true']",
                "textarea",
                "input[type='text']"
            ]
            
            input_element = None
            for selector in common_selectors:
                try:
                    input_element = WebDriverWait(driver, 2).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                    )
                    if input_element.is_displayed() and input_element.is_enabled():
                        break
                except:
                    continue
            
            if input_element:
                input_element.clear()
                input_element.send_keys(message)
                input_element.send_keys(Keys.RETURN)
                print(f"✅ 成功發送訊息: {message}")
            else:
                print("❌ 找不到輸入框，請手動指定選擇器")
                return False
        
        # 等待一下讓訊息發送
        time.sleep(1)
        return True
        
    except Exception as e:
        print(f"❌ 發送訊息失敗: {e}")
        return False

def automate_comet_ai(messages, url=None, input_selector=None, submit_selector=None, interval=5):
    """
    自動化發送多條訊息到Comet AI
    
    Args:
        messages: 要發送的訊息列表
        url: Comet AI助理的URL（如果需要在特定頁面）
        input_selector: 輸入框的CSS選擇器
        submit_selector: 提交按鈕的CSS選擇器
        interval: 每條訊息之間的間隔（秒）
    """
    driver = setup_comet_browser()
    
    if not driver:
        return
    
    try:
        # 如果提供了URL，先導航到該頁面
        if url:
            driver.get(url)
            time.sleep(3)  # 等待頁面載入
        
        # 發送每條訊息
        for i, message in enumerate(messages, 1):
            print(f"\n📤 發送第 {i}/{len(messages)} 條訊息...")
            success = send_message_to_comet_ai(driver, message, input_selector, submit_selector)
            
            if success and i < len(messages):
                print(f"⏳ 等待 {interval} 秒後發送下一條...")
                time.sleep(interval)
        
        print("\n✅ 所有訊息發送完成！")
        
        # 保持瀏覽器開啟（可選）
        # input("按Enter關閉瀏覽器...")
        # driver.quit()
        
    except Exception as e:
        print(f"❌ 自動化過程出錯: {e}")
        driver.quit()

def schedule_automation(messages, schedule_time, url=None, input_selector=None):
    """
    定時自動化（需要配合系統的定時任務）
    
    Args:
        messages: 要發送的訊息列表
        schedule_time: 執行時間（格式: "HH:MM"）
        url: Comet AI助理的URL
        input_selector: 輸入框的CSS選擇器
    """
    import datetime
    
    while True:
        now = datetime.datetime.now().strftime("%H:%M")
        if now == schedule_time:
            print(f"⏰ 到達預定時間 {schedule_time}，開始執行...")
            automate_comet_ai(messages, url, input_selector)
            break
        time.sleep(30)  # 每30秒檢查一次

# 使用範例
if __name__ == "__main__":
    # 範例1: 發送單條訊息
    messages = [
        "你好，請幫我分析一下這個資料",
        "這是一個測試訊息"
    ]
    
    # 如果知道Comet AI的URL和選擇器，填入以下參數
    COMET_AI_URL = None  # 例如: "https://comet.ai/chat"
    INPUT_SELECTOR = None  # 例如: "textarea[placeholder='輸入訊息']"
    SUBMIT_SELECTOR = None  # 例如: "button[type='submit']"
    
    # 執行自動化
    automate_comet_ai(
        messages=messages,
        url=COMET_AI_URL,
        input_selector=INPUT_SELECTOR,
        submit_selector=SUBMIT_SELECTOR,
        interval=3  # 每條訊息間隔3秒
    )


