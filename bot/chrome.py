# -*- coding: utf-8 -*-
"""
專用 Chrome 啟動器。

為什麼不用 Playwright 內建的 launch()：
- Playwright 啟動的瀏覽器帶 --enable-automation、--use-mock-keychain，
  Google 登入會直接拒絕（「這個瀏覽器可能不安全」），而且 cookie 加密方式
  和真 Chrome 不同，登入狀態接不起來。
- 這裡改成「自己起一個真的 Google Chrome」＋獨立設定檔，再用 CDP 接上去操作。
  登入時是你本人在一般 Chrome 視窗裡登入，Google 看到的就是正常瀏覽器。
"""
import socket
import subprocess
import time
from pathlib import Path

CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PROFILE_DIR = Path.home() / ".figma-invoice-chrome"   # 專用設定檔，跟你平常的 Chrome 完全分開
CDP_PORT = 9333


def port_open(port: int = CDP_PORT) -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def launch(url: str = "about:blank", headless: bool = False, debug: bool = True) -> subprocess.Popen:
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    args = [
        CHROME_BIN,
        f"--user-data-dir={PROFILE_DIR}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-features=ChromeWhatsNewUI",
    ]
    if debug:
        args.append(f"--remote-debugging-port={CDP_PORT}")
    if headless:
        args += ["--headless=new", "--window-size=1400,1000"]
    args.append(url)
    proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if debug:
        for _ in range(60):
            if port_open():
                break
            time.sleep(0.5)
        else:
            proc.kill()
            raise RuntimeError("Chrome 啟動後 30 秒內沒開出除錯埠")
    return proc
