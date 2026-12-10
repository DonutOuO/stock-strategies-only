"""夜盤盤前快報

早上排程（台灣 07:43，夜盤 05:00 收完、開盤 09:00 前）讀昨晚台指期夜盤
+ 昨日選股訊號，推播今日開盤方向預判與個股順風/逆風對照。

執行: uv run python premarket.py
"""

import os
import sys
from datetime import datetime, timezone, timedelta

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from stock_strategies.night_session import get_night_session
from stock_strategies.sheet import read_latest_signals
from stock_strategies.notify import send_telegram, format_premarket


REQUIRED_ENV = [
    "FINMIND_TOKEN",
    "TELEGRAM_BOT_TOKEN",
    "TELEGRAM_CHAT_ID",
    "GOOGLE_SHEET_ID",
    "GOOGLE_CREDS_JSON",
]

TW_TZ = timezone(timedelta(hours=8))


def main():
    missing = [k for k in REQUIRED_ENV if not os.environ.get(k)]
    if missing:
        print(f"❌ 缺少環境變數: {missing}", file=sys.stderr)
        sys.exit(1)

    # 過期排程防呆：若為定時排程且因 GitHub 塞車延遲到台灣時間 09:30 之後才啟動，直接略過
    tw_now = datetime.now(TW_TZ)
    event_name = os.environ.get("GITHUB_EVENT_NAME", "")
    if event_name == "schedule" and (
        tw_now.hour > 9 or (tw_now.hour == 9 and tw_now.minute >= 30)
    ):
        print(
            f"⚠️ 排程延遲過久（目前台灣時間 {tw_now:%Y-%m-%d %H:%M}，已過 09:30 開盤），略過過期盤前快報"
        )
        return

    # 1. 取得台指期夜盤
    print(f"[{tw_now:%Y-%m-%d %H:%M:%S}] 取得台指期夜盤...")
    night = get_night_session()
    if night:
        print(f"  → {night['date']} 夜盤 {night['pct']:+.2f}% ({night['label']})")
    else:
        print("  → 夜盤資料暫時取不到")

    # 2. 讀昨日訊號（沿用 14:37 排程寫進 Signals 分頁的結果）
    #    讀 300 筆以涵蓋多日（單日掃描可能就數十筆 SKIP），
    #    format_premarket 會自動挑「最近一批有 BUY/WATCH」的日期。
    print("讀取昨日訊號...")
    try:
        signals = read_latest_signals(limit=300)
    except Exception as e:
        print(f"⚠️ 讀取訊號失敗: {e}", file=sys.stderr)
        signals = []
    print(f"  → {len(signals)} 筆")

    # 3. 發送 Telegram 盤前快報
    print("發送 Telegram 盤前快報...")
    send_telegram(format_premarket(night, signals))
    print("✅ 完成")


if __name__ == "__main__":
    main()
