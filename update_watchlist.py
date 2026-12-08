import json
import os
import requests
import gspread
from google.oauth2.service_account import Credentials


def is_valid_stock(code: str) -> bool:
    """只保留 4 位數普通個股，排除 00 開頭 ETF、權證與特別股"""
    code = code.strip()
    return len(code) == 4 and code.isdigit() and not code.startswith("00")


def fetch_top50_turnover() -> list[tuple[str, str, int]]:
    """抓取上市(TWSE)與上櫃(TPEx)當日成交金額前 50 名個股"""
    stocks = []
    headers = {"User-Agent": "Mozilla/5.0"}

    # 1. 上市 (TWSE OpenAPI)
    twse_url = "https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL"
    resp_twse = requests.get(twse_url, headers=headers, timeout=20)
    resp_twse.raise_for_status()
    for row in resp_twse.json():
        code = row.get("Code", "").strip()
        name = row.get("Name", "").strip()
        val_str = str(row.get("TradeValue", "0")).replace(",", "").strip()
        if is_valid_stock(code) and val_str.isdigit():
            stocks.append((code, name, int(val_str)))

    # 2. 上櫃 (TPEx OpenAPI)
    tpex_url = "https://www.tpex.org.tw/openapi/v1/tpex_mainboard_quotes"
    resp_tpex = requests.get(tpex_url, headers=headers, timeout=20)
    resp_tpex.raise_for_status()
    for row in resp_tpex.json():
        code = row.get("SecuritiesCompanyCode", "").strip()
        name = row.get("CompanyName", "").strip()
        val_str = str(row.get("TransactionAmount", "0")).replace(",", "").strip()
        if is_valid_stock(code) and val_str.isdigit():
            stocks.append((code, name, int(val_str)))

    # 依成交金額由大到小排序，取前 50 名
    stocks.sort(key=lambda x: x[2], reverse=True)
    return stocks[:50]


def update_google_sheet(top50: list[tuple[str, str, int]]) -> None:
    sheet_id = os.environ["GOOGLE_SHEET_ID"]
    creds_info = json.loads(os.environ["GOOGLE_CREDS_JSON"])
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]
    creds = Credentials.from_service_account_info(creds_info, scopes=scopes)
    gc = gspread.authorize(creds)
    sh = gc.open_by_key(sheet_id)
    ws = sh.worksheet("Watchlist")

    # 符合 sheet.py 格式：A欄 stock_id、B欄 name、C欄 enabled
    rows = [["stock_id", "name", "enabled"]] + [
        [code, name, "TRUE"] for code, name, _ in top50
    ]
    ws.clear()
    ws.update(range_name="A1", values=rows)
    print(f"成功更新 Watchlist：共 {len(top50)} 檔成交金額前 50 大個股")
    print("前 5 名：", ", ".join([f"{c} {n}" for c, n, _ in top50[:5]]))


if __name__ == "__main__":
    top50_list = fetch_top50_turnover()
    if not top50_list:
        raise RuntimeError("未能取得成交金額排行資料，中止更新 Watchlist")
    update_google_sheet(top50_list)
