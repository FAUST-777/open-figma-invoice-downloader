# -*- coding: utf-8 -*-
"""
Comet 瀏覽器 AI 助理自動化輸入程式
定期在 Comet 瀏覽器的 AI 助理輸入框自動輸入指定文字
"""

import time
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

try:
    from playwright.sync_api import sync_playwright, Browser, Page, TimeoutError as PlaywrightTimeoutError
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    print("警告: Playwright 未安裝，請執行: pip install playwright && playwright install")

try:
    import schedule
    SCHEDULE_AVAILABLE = True
except ImportError:
    SCHEDULE_AVAILABLE = False
    print("警告: schedule 未安裝，請執行: pip install schedule")


class CometAIAutomation:
    """Comet 瀏覽器 AI 助理自動化類別"""
    
    def __init__(self, config_file: str = "comet_config.json"):
        """
        初始化自動化程式
        
        Args:
            config_file: 設定檔路徑
        """
        self.config_file = config_file
        self.config = self.load_config()
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        
    def load_config(self) -> dict:
        """載入設定檔"""
        default_config = {
            "comet_browser_path": "",  # Comet 瀏覽器路徑，留空則使用系統預設
            "target_url": "",  # AI 助理頁面 URL
            "input_text": "你好，請幫我分析一下今天的數據",  # 要輸入的文字
            "input_selector": "",  # 輸入框的 CSS 選擇器，留空則自動尋找
            "submit_button_selector": "",  # 提交按鈕的 CSS 選擇器（可選）
            "wait_time_after_input": 2,  # 輸入後等待時間（秒）
            "headless": False,  # 是否使用無頭模式
            "timeout": 30000,  # 超時時間（毫秒）
            "schedule_times": ["09:00", "14:00", "18:00"],  # 定期執行時間列表
            "log_file": "comet_automation.log"  # 日誌檔案
        }
        
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    user_config = json.load(f)
                default_config.update(user_config)
                print(f"已載入設定檔: {self.config_file}")
            except Exception as e:
                print(f"載入設定檔失敗，使用預設設定: {e}")
        else:
            # 建立預設設定檔
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(default_config, f, ensure_ascii=False, indent=2)
            print(f"已建立預設設定檔: {self.config_file}")
            print("請編輯設定檔後重新執行程式")
        
        return default_config
    
    def log(self, message: str):
        """記錄日誌"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_message = f"[{timestamp}] {message}"
        print(log_message)
        
        # 寫入日誌檔案
        try:
            with open(self.config['log_file'], 'a', encoding='utf-8') as f:
                f.write(log_message + '\n')
        except Exception as e:
            print(f"寫入日誌失敗: {e}")
    
    def find_comet_browser_path(self) -> Optional[str]:
        """自動尋找 Comet 瀏覽器路徑"""
        possible_paths = [
            # macOS 常見路徑
            "/Applications/Comet.app/Contents/MacOS/Comet",
            "/Applications/Comet Browser.app/Contents/MacOS/Comet Browser",
            "~/Applications/Comet.app/Contents/MacOS/Comet",
            # Windows 常見路徑
            "C:\\Program Files\\Comet\\Comet.exe",
            "C:\\Program Files (x86)\\Comet\\Comet.exe",
            # Linux 常見路徑
            "/usr/bin/comet",
            "/usr/local/bin/comet",
            "~/.local/bin/comet"
        ]
        
        for path in possible_paths:
            expanded_path = os.path.expanduser(path)
            if os.path.exists(expanded_path):
                self.log(f"找到 Comet 瀏覽器: {expanded_path}")
                return expanded_path
        
        self.log("未找到 Comet 瀏覽器，將使用系統預設瀏覽器")
        return None
    
    def find_input_box(self, page: Page) -> Optional[str]:
        """自動尋找 AI 助理輸入框"""
        # 常見的輸入框選擇器
        common_selectors = [
            'textarea[placeholder*="輸入"]',
            'textarea[placeholder*="輸入"]',
            'textarea[placeholder*="問"]',
            'textarea[placeholder*="message"]',
            'textarea[placeholder*="Message"]',
            'input[type="text"][placeholder*="輸入"]',
            'textarea',
            'div[contenteditable="true"]',
            '[role="textbox"]',
            'textarea[aria-label*="輸入"]',
            'textarea[aria-label*="message"]',
        ]
        
        for selector in common_selectors:
            try:
                element = page.query_selector(selector)
                if element:
                    # 檢查元素是否可見
                    if element.is_visible():
                        self.log(f"找到輸入框: {selector}")
                        return selector
            except Exception:
                continue
        
        # 如果找不到，嘗試尋找所有 textarea
        try:
            textareas = page.query_selector_all('textarea')
            for textarea in textareas:
                if textarea.is_visible():
                    # 取得 textarea 的屬性來建立選擇器
                    placeholder = textarea.get_attribute('placeholder') or ''
                    aria_label = textarea.get_attribute('aria-label') or ''
                    if '輸入' in placeholder or 'message' in placeholder.lower() or '輸入' in aria_label:
                        self.log(f"找到輸入框（透過屬性）: placeholder={placeholder}")
                        return 'textarea'
        except Exception:
            pass
        
        self.log("警告: 無法自動找到輸入框，請在設定檔中手動指定 input_selector")
        return None
    
    def input_text_to_ai(self) -> bool:
        """
        在 AI 助理輸入框輸入文字
        
        Returns:
            bool: 是否成功
        """
        if not PLAYWRIGHT_AVAILABLE:
            self.log("錯誤: Playwright 未安裝")
            return False
        
        try:
            with sync_playwright() as p:
                # 啟動瀏覽器
                browser_path = self.config.get('comet_browser_path') or self.find_comet_browser_path()
                
                if browser_path:
                    self.log(f"使用指定瀏覽器: {browser_path}")
                    browser = p.chromium.launch(
                        executable_path=browser_path,
                        headless=self.config.get('headless', False)
                    )
                else:
                    self.log("使用系統預設 Chromium 瀏覽器")
                    browser = p.chromium.launch(headless=self.config.get('headless', False))
                
                self.browser = browser
                
                # 建立新頁面
                page = browser.new_page()
                self.page = page
                
                # 設定超時時間
                page.set_default_timeout(self.config.get('timeout', 30000))
                
                # 前往目標 URL
                target_url = self.config.get('target_url')
                if not target_url:
                    self.log("錯誤: 請在設定檔中設定 target_url")
                    return False
                
                self.log(f"前往頁面: {target_url}")
                page.goto(target_url, wait_until='networkidle')
                
                # 等待頁面載入
                time.sleep(2)
                
                # 尋找輸入框
                input_selector = self.config.get('input_selector')
                if not input_selector:
                    input_selector = self.find_input_box(page)
                    if not input_selector:
                        self.log("錯誤: 無法找到輸入框")
                        return False
                
                # 等待輸入框出現
                try:
                    page.wait_for_selector(input_selector, timeout=10000)
                except PlaywrightTimeoutError:
                    self.log(f"錯誤: 輸入框未在指定時間內出現: {input_selector}")
                    return False
                
                # 點擊輸入框（確保獲得焦點）
                self.log(f"點擊輸入框: {input_selector}")
                page.click(input_selector)
                time.sleep(0.5)
                
                # 輸入文字
                input_text = self.config.get('input_text', '')
                self.log(f"輸入文字: {input_text}")
                
                # 清除現有內容（如果有）
                page.fill(input_selector, '')
                time.sleep(0.3)
                
                # 輸入新文字
                page.type(input_selector, input_text, delay=50)  # delay 模擬真實打字
                
                # 等待輸入完成
                time.sleep(self.config.get('wait_time_after_input', 2))
                
                # 如果有提交按鈕，點擊它
                submit_selector = self.config.get('submit_button_selector')
                if submit_selector:
                    try:
                        self.log(f"點擊提交按鈕: {submit_selector}")
                        page.click(submit_selector)
                        time.sleep(1)
                    except Exception as e:
                        self.log(f"點擊提交按鈕失敗（可能不需要）: {e}")
                
                # 或者按 Enter 鍵提交
                if not submit_selector:
                    self.log("按 Enter 鍵提交")
                    page.press(input_selector, 'Enter')
                    time.sleep(1)
                
                self.log("✓ 成功輸入文字")
                
                # 如果使用 headless 模式，立即關閉；否則保持開啟讓用戶查看
                if self.config.get('headless', False):
                    browser.close()
                else:
                    self.log("瀏覽器保持開啟，請手動關閉")
                    # 等待 30 秒後自動關閉（可調整）
                    time.sleep(30)
                    browser.close()
                
                return True
                
        except Exception as e:
            self.log(f"錯誤: {str(e)}")
            import traceback
            self.log(traceback.format_exc())
            return False
    
    def run_scheduled(self):
        """執行定期任務"""
        schedule_times = self.config.get('schedule_times', [])
        
        if not schedule_times:
            self.log("警告: 未設定定期執行時間")
            return
        
        for time_str in schedule_times:
            schedule.every().day.at(time_str).do(self.input_text_to_ai)
            self.log(f"已設定定期執行時間: {time_str}")
        
        self.log("定期任務已啟動，等待執行...")
        self.log("按 Ctrl+C 停止程式")
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # 每分鐘檢查一次
        except KeyboardInterrupt:
            self.log("程式已停止")


def main():
    """主函數"""
    print("=" * 60)
    print("Comet 瀏覽器 AI 助理自動化程式")
    print("=" * 60)
    print()
    
    automation = CometAIAutomation()
    
    # 檢查必要套件
    if not PLAYWRIGHT_AVAILABLE:
        print("\n請先安裝 Playwright:")
        print("  pip install playwright")
        print("  playwright install chromium")
        return
    
    # 檢查設定檔
    if not automation.config.get('target_url'):
        print("\n請先編輯設定檔 comet_config.json，設定以下項目:")
        print("  - target_url: AI 助理頁面的 URL")
        print("  - input_text: 要輸入的文字")
        print("  - input_selector: 輸入框的 CSS 選擇器（可選，會自動尋找）")
        print("\n設定完成後重新執行程式")
        return
    
    # 選擇執行模式
    print("\n請選擇執行模式:")
    print("1. 立即執行一次")
    print("2. 定期自動執行（根據設定檔中的 schedule_times）")
    
    choice = input("\n請輸入選項 (1 或 2): ").strip()
    
    if choice == '1':
        print("\n開始執行...")
        success = automation.input_text_to_ai()
        if success:
            print("\n✓ 執行成功！")
        else:
            print("\n✗ 執行失敗，請查看日誌")
    elif choice == '2':
        if not SCHEDULE_AVAILABLE:
            print("\n請先安裝 schedule 套件:")
            print("  pip install schedule")
            return
        automation.run_scheduled()
    else:
        print("無效的選項")


if __name__ == "__main__":
    main()



