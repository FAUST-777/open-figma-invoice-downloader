# -*- coding: utf-8 -*-
"""
Comet瀏覽器AI助理自動化腳本（簡化版）
使用PyAutoGUI模擬鍵盤輸入
"""
import time
import pyautogui

# 安全設定：防止滑鼠移到角落時中斷
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.5  # 每個操作之間暫停0.5秒

def send_message_simple(message, delay=2):
    """
    簡單方法：模擬鍵盤輸入
    
    使用前請：
    1. 手動打開Comet瀏覽器並進入AI助理頁面
    2. 點擊輸入框
    3. 執行此函數
    """
    print(f"⏳ 等待 {delay} 秒，請確保輸入框已選中...")
    time.sleep(delay)
    
    # 清空現有內容（全選+刪除）
    pyautogui.hotkey('command', 'a')  # Mac用command，Windows用ctrl
    time.sleep(0.2)
    pyautogui.press('delete')
    time.sleep(0.2)
    
    # 輸入訊息
    print(f"📤 正在輸入: {message}")
    pyautogui.write(message, interval=0.05)  # 模擬打字速度
    
    # 按下Enter發送
    time.sleep(0.5)
    pyautogui.press('enter')
    print(f"✅ 訊息已發送: {message}")

def automate_messages(messages, delay_between=3):
    """
    自動發送多條訊息
    
    Args:
        messages: 訊息列表
        delay_between: 每條訊息之間的延遲（秒）
    """
    print("=" * 50)
    print("🚀 Comet AI自動化開始")
    print("=" * 50)
    print("\n⚠️  請先完成以下步驟：")
    print("1. 打開Comet瀏覽器")
    print("2. 進入AI助理頁面")
    print("3. 點擊輸入框")
    print(f"4. 腳本將在5秒後開始執行...\n")
    
    time.sleep(5)
    
    for i, message in enumerate(messages, 1):
        print(f"\n[{i}/{len(messages)}] 處理訊息...")
        send_message_simple(message, delay=1)
        
        if i < len(messages):
            print(f"⏳ 等待 {delay_between} 秒後發送下一條...")
            time.sleep(delay_between)
    
    print("\n" + "=" * 50)
    print("✅ 所有訊息發送完成！")
    print("=" * 50)

# 使用範例
if __name__ == "__main__":
    messages = [
        "你好，請幫我分析一下這個資料",
        "這是一個測試訊息",
        "謝謝你的幫助"
    ]
    
    automate_messages(messages, delay_between=3)


