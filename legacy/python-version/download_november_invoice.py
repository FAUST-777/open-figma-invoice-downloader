# -*- coding: utf-8 -*-
"""
快速下載 11 月 invoice 的腳本
"""

from figma_invoice_downloader import FigmaInvoiceDownloader

def main():
    print("=" * 60)
    print("下載 2024年11月 Figma Invoice PDF")
    print("=" * 60)
    print()
    
    # 建立下載器，指定 11 月
    downloader = FigmaInvoiceDownloader(target_month=11, target_year=2024)
    
    # 檢查設定（使用 Google 登入時不需要 email/password）
    use_google_login = downloader.config.get('use_google_login', True)
    
    if not use_google_login:
        # 只有使用 Email/Password 登入時才需要檢查
        if not downloader.config.get('figma_email'):
            print("❌ 錯誤: 請先在 figma_config.json 中設定 figma_email")
            return
        
        if not downloader.config.get('figma_password'):
            print("❌ 錯誤: 請先在 figma_config.json 中設定 figma_password")
            return
    else:
        print("✅ 使用 Google 帳號登入（不需要設定 email/password）")
    
    print(f"📅 目標月份: {downloader.target_year}年{downloader.target_month}月")
    print(f"📁 下載目錄: {downloader.download_dir}")
    print(f"📄 檔案名稱: {downloader.get_invoice_name()}")
    print()
    print("開始下載...")
    print("（這會開啟瀏覽器，請觀察執行過程）")
    print()
    
    success = downloader.download_invoice()
    
    if success:
        print()
        print("✅ 下載完成！")
        print(f"📁 檔案位置: {downloader.download_dir}")
        print(f"📄 檔案名稱: {downloader.get_invoice_name()}")
    else:
        print()
        print("❌ 下載失敗")
        print(f"📝 請查看日誌: {downloader.config.get('log_file')}")

if __name__ == "__main__":
    main()

