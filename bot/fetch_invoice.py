# -*- coding: utf-8 -*-
"""
Figma 月帳單 PDF 自動下載 → Slack 通知

流程：
  1. 起一個 headless 真 Chrome（沿用 login.py 存好的登入狀態）
  2. 呼叫 Figma 網頁自己在用的 API：/api/plans/team/<team_id>/invoices
     → 拿到每張 invoice 的 Stripe PDF 直連（invoice_pdf_url）
  3. 下載目標月份的 PDF（Stripe 連結免登入）
  4. Slack webhook 發通知（月份/編號/金額/本機路徑/Stripe 連結）

用法：
  python fetch_invoice.py                 # 抓本月（排程用）
  python fetch_invoice.py --month 2026-10 # 抓指定月份（補抓）
  python fetch_invoice.py --list          # 只列出所有 invoice
  python fetch_invoice.py --no-slack      # 不發 Slack
  python fetch_invoice.py --force         # 已抓過也重抓重發
"""
import argparse
import json
import subprocess
import sys
import time
import traceback
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import chrome  # noqa: E402

TW = timezone(timedelta(hours=8))
CONFIG_PATH = HERE / "config.json"
STATE_PATH = Path.home() / ".figma-invoice-state.json"


class SessionExpired(Exception):
    pass


# ---------- 設定 / 狀態 ----------
def load_config() -> dict:
    if not CONFIG_PATH.exists():
        sys.exit(f"找不到 {CONFIG_PATH}，請複製 config.example.json 改名後填值")
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    cfg["download_dir"] = Path(cfg.get("download_dir", "~/Documents/Figma_Invoices")).expanduser()
    return cfg


def load_state() -> dict:
    try:
        return json.loads(STATE_PATH.read_text())
    except Exception:
        return {"downloaded": {}, "notified": {}}


def save_state(state: dict):
    STATE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=1))


# ---------- 通知 ----------
def mac_notify(title: str, msg: str):
    msg = msg.replace('"', "'")
    subprocess.run(["osascript", "-e", f'display notification "{msg}" with title "{title}" sound name "Glass"'],
                   check=False)


def slack(cfg: dict, text: str):
    url = cfg.get("slack_webhook_url")
    if not url:
        print("（未設定 slack_webhook_url，略過 Slack）")
        return
    req = urllib.request.Request(url, data=json.dumps({"text": text}).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        r.read()


def notify_once(cfg, state, key: str, title: str, msg: str, cooldown_h: float = 6):
    """同一種警告 cooldown_h 小時內只發一次，避免每小時洗版"""
    now = time.time()
    if now - state["notified"].get(key, 0) < cooldown_h * 3600:
        return
    mac_notify(title, msg)
    try:
        slack(cfg, f"⚠️ *{title}*\n{msg}")
    except Exception as e:
        print("Slack 發送失敗:", e)
    state["notified"][key] = now
    save_state(state)


# ---------- Figma ----------
def fetch_invoices(team_id: str) -> list:
    from playwright.sync_api import sync_playwright

    if chrome.port_open():
        raise RuntimeError("Figma 專用 Chrome 已在執行（可能正在 login.py），稍後再試")
    proc = chrome.launch(headless=True)
    try:
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(f"http://127.0.0.1:{chrome.CDP_PORT}")
            ctx = browser.contexts[0]
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto("https://www.figma.com/files", wait_until="domcontentloaded", timeout=60000)
            time.sleep(2)
            if "/login" in page.url:
                raise SessionExpired()
            r = page.request.get(f"https://www.figma.com/api/plans/team/{team_id}/invoices")
            if r.status in (401, 403):
                raise SessionExpired()
            if not r.ok:
                raise RuntimeError(f"invoices API 回 {r.status}: {r.text()[:200]}")
            return r.json()["meta"]["invoices"]
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()


def month_of(inv: dict) -> str:
    return datetime.fromisoformat(inv["issued_at"].replace("Z", "+00:00")).astimezone(TW).strftime("%Y-%m")


def download_pdf(inv: dict, dest_dir: Path) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    path = dest_dir / f"Figma_Invoice_{month_of(inv)}_{inv['number']}.pdf"
    req = urllib.request.Request(inv["invoice_pdf_url"], headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    if not data.startswith(b"%PDF"):
        raise RuntimeError(f"下載內容不是 PDF（前 20 bytes: {data[:20]!r}）")
    path.write_bytes(data)
    return path


def money(cents: int, cur: str) -> str:
    return f"{cur.upper()} {cents / 100:,.2f}"


def slack_message(inv: dict, path: Path, team_name: str) -> str:
    def d(s):
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(TW).strftime("%Y/%m/%d")
    lines = [
        f"🧾 *Figma {month_of(inv)} invoice 已下載*（{team_name}）",
        f"• 編號：`{inv['number']}`",
        f"• 金額：*{money(inv['total'], inv['currency'])}*（稅 {money(inv.get('total_tax_amount') or 0, inv['currency'])}）",
        f"• 期間：{d(inv['period_starts_at'])} – {d(inv['period_ends_at'])}",
        f"• 本機檔案：`{path}`",
    ]
    if inv.get("invoice_pdf_url"):
        lines.append(f"• <{inv['invoice_pdf_url']}|下載 PDF（Stripe）>")
    if inv.get("hosted_invoice_url"):
        lines.append(f"• <{inv['hosted_invoice_url']}|線上 invoice 頁>")
    return "\n".join(lines)


# ---------- 主流程 ----------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", help="YYYY-MM，預設本月（台灣時間）")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--no-slack", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--scheduled", action="store_true", help="排程模式：20 號前或本月已完成就直接結束")
    a = ap.parse_args()

    cfg = load_config()
    state = load_state()
    now = datetime.now(TW)
    target = a.month or now.strftime("%Y-%m")
    stamp = now.strftime("%Y-%m-%d %H:%M:%S")

    if a.scheduled and not a.force:
        if now.day < cfg.get("release_day", 20):
            print(f"[{stamp}] 還沒到 {cfg.get('release_day', 20)} 號，略過")
            return
        if target in state["downloaded"]:
            print(f"[{stamp}] {target} 已完成（{state['downloaded'][target]['path']}），略過")
            return

    print(f"[{stamp}] 目標月份 {target}，讀取 Figma invoice 清單 …")
    try:
        invoices = fetch_invoices(cfg["team_id"])
    except SessionExpired:
        notify_once(cfg, state, "session", "Figma 登入已過期",
                    "請在終端機執行：~/figma-invoice-downloader/.venv/bin/python "
                    "~/figma-invoice-downloader/bot/login.py 重新登入，之後會自動補抓")
        sys.exit(2)

    if a.list:
        for inv in invoices:
            print(month_of(inv), inv["state"], inv.get("number"), money(inv["total"], inv["currency"]),
                  "PDF✓" if inv.get("invoice_pdf_url") else "-")
        return

    hits = [i for i in invoices if month_of(i) == target and i["state"] == "paid" and i.get("invoice_pdf_url")]
    if not hits:
        print(f"{target} 的 invoice 還沒出來（或尚未付款）")
        if a.scheduled and now.day >= cfg.get("release_day", 20) + cfg.get("late_warning_days", 2):
            notify_once(cfg, state, f"late-{target}", "Figma invoice 還沒出來",
                        f"已經 {now.month}/{now.day}，{target} 的 invoice 仍未出現或未付款，請手動確認 Figma 帳單頁",
                        cooldown_h=24)
        return

    for inv in hits:
        if inv["number"] in {v.get("number") for v in state["downloaded"].values()} and not a.force:
            print("已抓過", inv["number"])
            continue
        path = download_pdf(inv, cfg["download_dir"])
        print("✅ 已下載", path)
        if not a.no_slack:
            slack(cfg, slack_message(inv, path, cfg.get("team_name", "Figma")))
            print("✅ 已發 Slack")
        state["downloaded"][target] = {"number": inv["number"], "path": str(path), "at": stamp}
        save_state(state)
    mac_notify("Figma invoice 已下載", f"{target} invoice 已存到 {cfg['download_dir']}")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:
        traceback.print_exc()
        try:
            cfg, st = load_config(), load_state()
            notify_once(cfg, st, "error", "Figma invoice 抓取失敗", f"{type(e).__name__}: {e}"[:300])
        except Exception:
            mac_notify("Figma invoice 抓取失敗", str(e)[:200])
        sys.exit(1)
