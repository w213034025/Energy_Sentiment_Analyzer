import yfinance as yf

FUTURES_MAP = {
    "CL": ("WTI CRUDE OIL (CL)", "CL=F", "/ bbl"),
    "NG": ("NATURAL GAS (NG)", "NG=F", "/ MMBtu"),
    "RB": ("RBOB GASOLINE (RB)", "RB=F", "/ gal"),
    "HO": ("HEATING OIL / ULSD (HO)", "HO=F", "/ gal")
}

def fetch_instrument_market_data(ticker_code: str) -> dict:
    name, yf_symbol, unit = FUTURES_MAP[ticker_code]
    hist = yf.Ticker(yf_symbol).history(period="6mo")
    if hist.empty or len(hist) < 2:
        return {"name": name, "price": "N/A", "pct_change": 0.0, "unit": unit, "history": []}

    latest_close = hist["Close"].iloc[-1]
    prev_close = hist["Close"].iloc[-2]
    pct_change = ((latest_close - prev_close) / prev_close) * 100

    return {
        "name": name,
        "price": f"${latest_close:.2f} {unit}",
        "pct_change": round(pct_change, 2),
        "history": hist["Close"]
    }
