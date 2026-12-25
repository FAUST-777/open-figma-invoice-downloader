# -*- coding: utf-8 -*-
"""
一次性登入：開一個 Figma 專用的 Chrome 視窗，你自己用 Google 登入 Figma，
登入完直接關掉視窗即可。之後排程都沿用這個登入狀態。

（登入過期時 Slack 會提醒你，再跑一次這支就好）
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import chrome  # noqa: E402

if chrome.port_open():
    print("⚠️ Figma 專用 Chrome 已經開著了，請直接在那個視窗登入。")
    sys.exit(0)

print("開啟 Figma 專用 Chrome …")
print("👉 請用 Google 登入 Figma，看到 Figma 首頁後關掉整個視窗（⌘Q）就完成了。")
# 登入時不開除錯埠：完全是一般 Chrome，Google 不會判定為自動化
proc = chrome.launch("https://www.figma.com/login", debug=False)
proc.wait()
print("✅ 視窗已關閉，登入狀態已保存在", chrome.PROFILE_DIR)
