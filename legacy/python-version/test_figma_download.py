# -*- coding: utf-8 -*-
"""
Figma Invoice Downloader - 測試腳本
用於快速測試下載功能
"""

import sys
from figma_invoice_downloader import FigmaInvoiceDownloader

def test_config():
    """測試設定檔"""
    print("=" * 60)
    print("測試設定檔")
    print("=" * 60)
    
    downloader = FigmaInvoiceDownloader()
    
    print(f"📧 Email: {downloader.config.get('figma_email', '未設定')}")
    print(f"🔒 密碼: {'已設定' if downloader.config.get('figma_password') else '未設定'}")
    print(f"📁 下載目錄: {downloader.download_dir}")
    print(f"🌐 Billing URL: {downloader.config.get('billing_url')}")
    print()
    
    if not downloader.config.get('figma_email'):
        print("❌ 錯誤: 請在 figma_config.json 中設定 figma_email")
        return False
    
    if not downloader.config.get('figma_password'):
        print("❌ 錯誤: 請在 figma_config.json 中設定 figma_password")
        return False
    
    print("✅ 設定檔檢查通過")
    return True

def test_download():
    """測試下載功能"""
    print("=" * 60)
    print("測試下載功能")
    print("=" * 60)
    print()
    
    if not test_config():
        return False
    
    downloader = FigmaInvoiceDownloader()
    
    print("開始下載...")
    print("（這會開啟瀏覽器，請觀察執行過程）")
    print()
    
    success = downloader.download_current_month_invoice()
    
    if success:
        print()
        print("✅ 測試成功！")
        print(f"📁 請檢查下載目錄: {downloader.download_dir}")
    else:
        print()
        print("❌ 測試失敗")
        print(f"📝 請查看日誌: {downloader.config.get('log_file')}")
    
    return success

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "config":
        test_config()
    else:
        test_download()

