# -*- coding: utf-8 -*-
"""
Figma Invoice PDF 自動下載程式
每月自動下載當月的 invoice PDF 檔案

使用方法：
1. 設定 figma_config.json 檔案
2. 執行：python figma_invoice_downloader.py
3. 或設定 cron job 每月 20 號自動執行
"""

import time
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict
import re

try:
    from playwright.sync_api import sync_playwright, Browser, Page, TimeoutError as PlaywrightTimeoutError
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    print("錯誤: Playwright 未安裝，請執行: pip install playwright && playwright install chromium")


class FigmaInvoiceDownloader:
    """Figma Invoice PDF 自動下載類別"""
    
    def __init__(self, config_file: str = "figma_config.json", target_month: Optional[int] = None, target_year: Optional[int] = None):
        """
        初始化下載程式
        
        Args:
            config_file: 設定檔路徑
            target_month: 目標月份 (1-12)，None 表示當月
            target_year: 目標年份，None 表示當年
        """
        self.config_file = config_file
        self.config = self.load_config()
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        
        # 設定目標月份和年份
        now = datetime.now()
        self.target_year = target_year if target_year else now.year
        self.target_month = target_month if target_month else now.month
        
        # 下載目錄改為 download 資料夾
        self.download_dir = self.config.get('download_dir', './download')
        
        # 確保下載目錄存在
        Path(self.download_dir).mkdir(parents=True, exist_ok=True)
        
    def load_config(self) -> dict:
        """載入設定檔"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"讀取設定檔失敗: {e}")
                return self.get_default_config()
        else:
            print(f"設定檔不存在，使用預設設定")
            config = self.get_default_config()
            self.save_config(config)
            return config
    
    def save_config(self, config: dict):
        """儲存設定檔"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"儲存設定檔失敗: {e}")
    
    def get_default_config(self) -> dict:
        """取得預設設定"""
        return {
            "figma_email": "",
            "figma_password": "",
            "use_google_login": True,
            "browser_context_dir": "./figma_browser_context",
            "download_dir": "./download",
            "headless": False,
            "timeout": 60000,
            "wait_after_login": 10,
            "wait_after_navigation": 3,
            "billing_url": "https://www.figma.com/settings/billing",
            "log_file": "figma_invoice_downloader.log"
        }
    
    def log(self, message: str):
        """記錄日誌"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_message = f"[{timestamp}] {message}"
        print(log_message)
        
        # 寫入日誌檔案
        log_file = self.config.get('log_file', 'figma_invoice_downloader.log')
        try:
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(log_message + '\n')
        except Exception as e:
            print(f"寫入日誌失敗: {e}")
    
    def get_invoice_name(self) -> str:
        """取得指定月份 invoice 的檔案名稱格式"""
        # 格式：Invoice_2024_11.pdf
        month_str = f"{self.target_year}_{self.target_month:02d}"
        return f"Invoice_{month_str}.pdf"
    
    def get_target_month_info(self) -> tuple:
        """取得目標月份的資訊（用於尋找 invoice）"""
        target_date = datetime(self.target_year, self.target_month, 1)
        return (
            target_date.strftime('%B %Y'),  # "November 2024"
            target_date.strftime('%b %Y'),  # "Nov 2024"
            target_date.strftime('%Y-%m'),  # "2024-11"
            target_date.strftime('%m/%Y'),  # "11/2024"
        )
    
    def setup_download_listener(self, page: Page):
        """設定下載監聽器"""
        def handle_download(download):
            # 取得指定月份 invoice 檔案名稱
            invoice_name = self.get_invoice_name()
            # 儲存檔案
            file_path = os.path.join(self.download_dir, invoice_name)
            download.save_as(file_path)
            self.log(f"✅ 下載完成: {file_path}")
        
        page.on("download", handle_download)
    
    def login_to_figma(self, page: Page) -> bool:
        """
        登入 Figma（支援 Google 帳號登入）
        
        Args:
            page: Playwright Page 物件
            
        Returns:
            bool: 是否成功登入
        """
        try:
            use_google_login = self.config.get('use_google_login', True)
            
            if use_google_login:
                self.log("使用 Google 帳號登入...")
                return self.login_with_google(page)
            else:
                self.log("使用 Email/Password 登入...")
                return self.login_with_email_password(page)
                
        except Exception as e:
            self.log(f"❌ 登入失敗: {e}")
            return False
    
    def login_with_google(self, page: Page) -> bool:
        """使用 Google 帳號登入"""
        try:
            self.log("正在前往 Figma 登入頁面...")
            page.goto("https://www.figma.com/login", wait_until='networkidle')
            time.sleep(self.config.get('wait_after_navigation', 3))
            
            # 尋找 Google 登入按鈕
            self.log("尋找 Google 登入按鈕...")
            
            # 可能的 Google 登入按鈕選擇器
            google_button_selectors = [
                'button:has-text("Continue with Google")',
                'button:has-text("Sign in with Google")',
                'button:has-text("Google")',
                'a[href*="google"]',
                'button[data-provider="google"]',
                'button:has([alt*="Google"])',
            ]
            
            google_button = None
            for selector in google_button_selectors:
                try:
                    google_button = page.query_selector(selector)
                    if google_button:
                        self.log(f"找到 Google 登入按鈕: {selector}")
                        break
                except:
                    continue
            
            if not google_button:
                # 如果找不到按鈕，嘗試尋找所有按鈕
                self.log("未找到 Google 登入按鈕，嘗試尋找所有登入選項...")
                all_buttons = page.query_selector_all('button, a')
                for btn in all_buttons:
                    btn_text = btn.inner_text().lower()
                    if 'google' in btn_text or 'continue' in btn_text:
                        self.log(f"找到可能的登入按鈕: {btn_text}")
                        google_button = btn
                        break
            
            if google_button:
                self.log("點擊 Google 登入按鈕...")
                google_button.click()
                time.sleep(3)
                
                # 等待 Google 登入頁面載入
                self.log("等待 Google 登入頁面...")
                time.sleep(5)
                
                # 檢查是否跳轉到 Google 登入頁面
                current_url = page.url
                if 'accounts.google.com' in current_url or 'google.com' in current_url:
                    self.log("✅ 已跳轉到 Google 登入頁面")
                    self.log("⚠️  請在瀏覽器中手動完成 Google 登入...")
                    self.log("   登入完成後，程式會自動繼續")
                    
                    # 等待用戶手動登入（最多等待 2 分鐘）
                    max_wait = 120
                    wait_interval = 2
                    waited = 0
                    
                    while waited < max_wait:
                        time.sleep(wait_interval)
                        waited += wait_interval
                        current_url = page.url
                        
                        # 檢查是否已登入（URL 不再是 Google 登入頁面）
                        if 'accounts.google.com' not in current_url and 'google.com/signin' not in current_url:
                            if 'figma.com' in current_url:
                                self.log("✅ Google 登入完成，已返回 Figma")
                                time.sleep(3)
                                return True
                        
                        # 每 10 秒顯示一次提示
                        if waited % 10 == 0:
                            remaining = max_wait - waited
                            self.log(f"   等待中... 還剩 {remaining} 秒")
                    
                    self.log("⚠️  等待登入超時")
                    return False
                else:
                    self.log("⚠️  未跳轉到 Google 登入頁面，可能已登入或需要其他方式")
                    # 檢查是否已經登入
                    if 'figma.com' in current_url and 'login' not in current_url:
                        self.log("✅ 可能已經登入")
                        return True
            else:
                self.log("⚠️  未找到 Google 登入按鈕")
                self.log("   請檢查 Figma 登入頁面是否提供 Google 登入選項")
                return False
            
            return False
            
        except Exception as e:
            self.log(f"❌ Google 登入過程出錯: {e}")
            import traceback
            self.log(traceback.format_exc())
            return False
    
    def login_with_email_password(self, page: Page) -> bool:
        """使用 Email/Password 登入"""
        try:
            self.log("正在前往 Figma 登入頁面...")
            page.goto("https://www.figma.com/login", wait_until='networkidle')
            time.sleep(self.config.get('wait_after_navigation', 3))
            
            # 等待登入表單載入
            self.log("等待登入表單載入...")
            page.wait_for_selector('input[type="email"]', timeout=10000)
            
            # 輸入 Email
            email = self.config.get('figma_email')
            if not email:
                self.log("❌ 錯誤: 請在設定檔中設定 figma_email")
                return False
            
            self.log("輸入 Email...")
            page.fill('input[type="email"]', email)
            time.sleep(1)
            
            # 點擊繼續按鈕或輸入密碼
            try:
                continue_button = page.query_selector('button:has-text("Continue"), button[type="submit"]')
                if continue_button:
                    continue_button.click()
                    time.sleep(2)
            except:
                pass
            
            # 輸入密碼
            password = self.config.get('figma_password')
            if not password:
                self.log("❌ 錯誤: 請在設定檔中設定 figma_password")
                return False
            
            self.log("輸入密碼...")
            try:
                page.wait_for_selector('input[type="password"]', timeout=5000)
                page.fill('input[type="password"]', password)
                time.sleep(1)
            except:
                self.log("⚠️ 未找到密碼欄位")
                return False
            
            # 點擊登入按鈕
            self.log("點擊登入按鈕...")
            login_button = page.query_selector('button:has-text("Log in"), button[type="submit"]')
            if login_button:
                login_button.click()
            else:
                page.keyboard.press('Enter')
            
            # 等待登入完成
            self.log("等待登入完成...")
            time.sleep(self.config.get('wait_after_login', 5))
            
            # 檢查是否登入成功
            current_url = page.url
            if 'login' in current_url.lower():
                self.log("⚠️ 可能仍在登入頁面，請檢查帳號密碼是否正確")
                return False
            
            self.log("✅ 登入成功")
            return True
            
        except Exception as e:
            self.log(f"❌ 登入失敗: {e}")
            return False
    
    def navigate_to_billing(self, page: Page) -> bool:
        """
        導航到 Billing 頁面
        
        Args:
            page: Playwright Page 物件
            
        Returns:
            bool: 是否成功導航
        """
        try:
            billing_url = self.config.get('billing_url', 'https://www.figma.com/settings/billing')
            self.log(f"正在前往 Billing 頁面: {billing_url}")
            
            # 使用 domcontentloaded 而不是 networkidle，因為 networkidle 可能永遠不會觸發
            page.goto(billing_url, wait_until='domcontentloaded', timeout=60000)
            time.sleep(self.config.get('wait_after_navigation', 3))
            
            # 檢查是否成功載入
            current_url = page.url.lower()
            if 'billing' in current_url or 'settings' in current_url:
                self.log("✅ 成功導航到 Billing 頁面")
                self.log(f"   當前 URL: {page.url}")
                return True
            elif 'login' in current_url:
                self.log("⚠️ 被重定向到登入頁面，可能需要重新登入")
                return False
            else:
                self.log(f"⚠️ URL 檢查: {page.url}")
                # 即使 URL 不完全匹配，也嘗試繼續（可能是重定向）
                self.log("   嘗試繼續執行...")
                return True
                
        except Exception as e:
            self.log(f"❌ 導航到 Billing 頁面失敗: {e}")
            import traceback
            self.log(traceback.format_exc())
            return False
    
    def find_and_download_invoice(self, page: Page) -> bool:
        """
        尋找並下載指定月份的 invoice
        
        Args:
            page: Playwright Page 物件
            
        Returns:
            bool: 是否成功下載
        """
        try:
            self.log(f"正在尋找 {self.target_year}年{self.target_month}月的 invoice...")
            
            # 取得目標月份的資訊
            month_full, month_short, month_ym, month_my = self.get_target_month_info()
            
            # 可能的 invoice 連結文字格式
            invoice_patterns = [
                month_full,      # "November 2024"
                month_short,      # "Nov 2024"
                month_ym,        # "2024-11"
                month_my,        # "11/2024"
                str(self.target_month),  # "11"
                'Download',
                'Invoice',
                'PDF'
            ]
            
            # 方法 1: 尋找包含當月日期的連結或按鈕
            invoice_found = False
            for pattern in invoice_patterns:
                try:
                    # 尋找包含當月資訊的元素
                    elements = page.query_selector_all(f'text=/{pattern}/i')
                    for element in elements:
                        # 檢查是否為可點擊的元素（連結或按鈕）
                        tag_name = element.evaluate('el => el.tagName.toLowerCase()')
                        if tag_name in ['a', 'button']:
                            # 檢查父元素是否包含 invoice 相關文字
                            parent_text = element.evaluate('el => el.parentElement?.textContent || ""')
                            if 'invoice' in parent_text.lower() or 'download' in parent_text.lower():
                                self.log(f"找到 invoice 連結: {pattern}")
                                element.click()
                                invoice_found = True
                                break
                    if invoice_found:
                        break
                except:
                    continue
            
            # 方法 2: 如果方法 1 失敗，嘗試尋找所有下載連結
            if not invoice_found:
                self.log("嘗試尋找所有下載連結...")
                download_links = page.query_selector_all('a[href*="invoice"], a[href*="download"], button:has-text("Download")')
                
                if download_links:
                    self.log(f"找到 {len(download_links)} 個可能的下載連結")
                    # 點擊第一個（通常是最新的）
                    download_links[0].click()
                    invoice_found = True
            
            # 方法 3: 如果還是找不到，嘗試直接訪問 invoice URL
            if not invoice_found:
                self.log("嘗試直接訪問 invoice URL...")
                # Figma 的 invoice URL 格式可能是：
                # https://www.figma.com/settings/billing/invoice/[invoice_id]
                # 或需要從 API 取得
                self.log("⚠️ 無法自動找到 invoice 連結，可能需要手動檢查頁面結構")
                return False
            
            # 等待下載開始
            self.log("等待下載開始...")
            time.sleep(5)
            
            # 檢查下載目錄是否有新檔案
            files_before = set(os.listdir(self.download_dir))
            time.sleep(3)
            files_after = set(os.listdir(self.download_dir))
            new_files = files_after - files_before
            
            if new_files:
                self.log(f"✅ 發現新下載的檔案: {new_files}")
                return True
            else:
                self.log("⚠️ 未發現新下載的檔案，可能下載失敗或需要手動操作")
                return False
                
        except Exception as e:
            self.log(f"❌ 下載 invoice 失敗: {e}")
            return False
    
    def download_invoice(self) -> bool:
        """
        下載指定月份的 invoice PDF
        
        Returns:
            bool: 是否成功下載
        """
        if not PLAYWRIGHT_AVAILABLE:
            self.log("❌ 錯誤: Playwright 未安裝")
            return False
        
        try:
            with sync_playwright() as p:
                # 啟動瀏覽器
                self.log("正在啟動瀏覽器...")
                
                # 使用 persistent context 來保存登入狀態（支援 Google 登入）
                browser_context_dir = self.config.get('browser_context_dir', './figma_browser_context')
                use_persistent_context = self.config.get('use_google_login', True)
                
                if use_persistent_context:
                    # 使用 persistent context 保存登入狀態
                    self.log(f"使用 persistent context 保存登入狀態: {browser_context_dir}")
                    
                    # 檢查是否已經有保存的登入狀態
                    if os.path.exists(browser_context_dir):
                        self.log("✅ 發現已保存的登入狀態，將使用已登入的瀏覽器")
                    
                    context = p.chromium.launch_persistent_context(
                        user_data_dir=browser_context_dir,
                        headless=self.config.get('headless', False),
                        accept_downloads=True,
                        args=['--disable-blink-features=AutomationControlled'],  # 減少被偵測為自動化的風險
                        timeout=120000  # 增加超時時間到 120 秒
                    )
                    # persistent context 會自動建立頁面
                    page = context.pages[0] if context.pages else context.new_page()
                    self.page = page
                    self.browser = None  # persistent context 不需要單獨的 browser 物件
                    
                    # 如果已經有保存的登入狀態，先檢查是否已經登入
                    is_already_logged_in = False
                    if os.path.exists(browser_context_dir):
                        self.log("檢查是否已經登入...")
                        try:
                            page.goto("https://www.figma.com", wait_until='domcontentloaded', timeout=30000)
                            time.sleep(2)
                            current_url = page.url
                            # 如果不在登入頁面，可能已經登入
                            if 'login' not in current_url.lower():
                                self.log("✅ 可能已經登入，將跳過登入步驟")
                                is_already_logged_in = True
                        except Exception as e:
                            self.log(f"檢查登入狀態時出錯: {e}")
                            is_already_logged_in = False
                else:
                    # 使用一般 context
                    browser = p.chromium.launch(
                        headless=self.config.get('headless', False)
                    )
                    self.browser = browser
                    context = browser.new_context(
                        accept_downloads=True
                    )
                    page = context.new_page()
                    self.page = page
                
                # 設定超時時間
                page.set_default_timeout(self.config.get('timeout', 60000))
                
                # 設定下載監聽器
                self.setup_download_listener(page)
                
                # 步驟 1: 登入（如果已經登入則跳過）
                if not is_already_logged_in:
                    if not self.login_to_figma(page):
                        self.log("❌ 登入失敗，無法繼續")
                        return False
                else:
                    self.log("✅ 已登入，跳過登入步驟，直接前往 Billing 頁面")
                
                # 步驟 2: 導航到 Billing 頁面
                if not self.navigate_to_billing(page):
                    # 如果導航失敗且被重定向到登入頁面，嘗試重新登入
                    current_url = page.url.lower()
                    if 'login' in current_url:
                        self.log("⚠️ 被重定向到登入頁面，嘗試重新登入...")
                        if not self.login_to_figma(page):
                            self.log("❌ 重新登入失敗，無法繼續")
                            return False
                        # 重新嘗試導航
                        if not self.navigate_to_billing(page):
                            self.log("❌ 重新導航到 Billing 頁面失敗")
                            return False
                    else:
                        self.log("❌ 無法導航到 Billing 頁面")
                        return False
                
                # 步驟 3: 尋找並下載 invoice
                if not self.find_and_download_invoice(page):
                    self.log("❌ 無法下載 invoice")
                    return False
                
                self.log(f"✅ {self.target_year}年{self.target_month}月 invoice 下載流程完成")
                
                # 保持瀏覽器開啟一段時間以確保下載完成
                if not self.config.get('headless', False):
                    self.log("等待下載完成，請檢查瀏覽器...")
                    time.sleep(10)
                
                return True
                
        except Exception as e:
            self.log(f"❌ 執行失敗: {e}")
            import traceback
            self.log(traceback.format_exc())
            return False
        finally:
            # 如果是 persistent context，不需要關閉（會保存狀態）
            if not self.config.get('use_google_login', True):
                if self.browser:
                    self.browser.close()
            else:
                # persistent context 會自動保存，不需要手動關閉
                if hasattr(self, 'page') and self.page:
                    self.log("瀏覽器狀態已保存，下次執行將自動使用已登入的狀態")


def main():
    """主函數"""
    import sys
    
    print("=" * 60)
    print("Figma Invoice PDF 自動下載程式")
    print("=" * 60)
    print()
    
    # 解析命令列參數
    target_month = None
    target_year = None
    
    if len(sys.argv) > 1:
        # 支援格式: python figma_invoice_downloader.py 11 或 python figma_invoice_downloader.py 11 2024
        try:
            target_month = int(sys.argv[1])
            if len(sys.argv) > 2:
                target_year = int(sys.argv[2])
        except ValueError:
            print("❌ 錯誤: 月份參數必須是數字 (1-12)")
            return
    
    downloader = FigmaInvoiceDownloader(target_month=target_month, target_year=target_year)
    
    # 檢查設定（使用 Google 登入時不需要 email/password）
    use_google_login = downloader.config.get('use_google_login', True)
    
    if not use_google_login:
        # 只有使用 Email/Password 登入時才需要檢查
        if not downloader.config.get('figma_email'):
            print("❌ 錯誤: 請先在 figma_config.json 中設定 figma_email")
            print("   設定檔位置: figma_config.json")
            return
        
        if not downloader.config.get('figma_password'):
            print("❌ 錯誤: 請先在 figma_config.json 中設定 figma_password")
            print("   設定檔位置: figma_config.json")
            return
    else:
        print("✅ 使用 Google 帳號登入（不需要設定 email/password）")
    
    # 執行下載
    print(f"📅 目標月份: {downloader.target_year}年{downloader.target_month}月")
    print(f"📁 下載目錄: {downloader.download_dir}")
    print()
    
    success = downloader.download_invoice()
    
    if success:
        print()
        print("✅ 下載完成！")
        print(f"📁 檔案位置: {downloader.download_dir}")
        print(f"📄 檔案名稱: {downloader.get_invoice_name()}")
    else:
        print()
        print("❌ 下載失敗，請檢查日誌檔案了解詳細資訊")
        print(f"📝 日誌檔案: {downloader.config.get('log_file', 'figma_invoice_downloader.log')}")


if __name__ == "__main__":
    main()

