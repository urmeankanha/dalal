#!/usr/bin/env python3
"""
DALAL - Indian Stock Market Terminal
NSE (.NS) and BSE (.BO) stocks via yfinance. Free, no API key.

Usage:
    python3 dalal.py          # run it
    python3 dalal.py --demo   # demo mode, no internet needed

Controls (shown in app):
    Watchlist view  : arrows navigate, ENTER = detail chart, a = add, d = delete,
                      n = new watchlist, tab = cycle watchlists, r = refresh, q = quit
    Chart view      : b/ESC = back, 1-5 = timeframe

Install:
    pip install yfinance
"""

import curses
import os
import sys
import json
import time
import math
import threading
import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    import yfinance as yf
    HAS_YFINANCE = True
except ImportError:
    HAS_YFINANCE = False

# ---------------------------------------------------------------------------
# Config & paths
# ---------------------------------------------------------------------------

DATA_FILE = Path.home() / ".dalal_watchlists.json"

TIMEFRAMES = {
    "1": {"label": "1D",  "period": "1d",  "interval": "5m"},
    "2": {"label": "1W",  "period": "7d",  "interval": "30m"},
    "3": {"label": "1M",  "period": "1mo", "interval": "1d"},
    "4": {"label": "3M",  "period": "3mo", "interval": "1d"},
    "5": {"label": "1Y",  "period": "1y",  "interval": "1wk"},
}
DEFAULT_TF = "2"

# Popular Indian stocks as defaults — NSE symbols
DEFAULT_WATCHLISTS = {
    "Nifty 50": [
        "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS", "ICICIBANK.NS",
        "HINDUNILVR.NS", "ITC.NS", "SBIN.NS", "BAJFINANCE.NS", "BHARTIARTL.NS",
    ],
    "Tech": [
        "TCS.NS", "INFY.NS", "WIPRO.NS", "HCLTECH.NS", "TECHM.NS",
        "MPHASIS.NS", "LTIM.NS", "PERSISTENT.NS",
    ],
    "Banking": [
        "HDFCBANK.NS", "ICICIBANK.NS", "SBIN.NS", "KOTAKBANK.NS",
        "AXISBANK.NS", "INDUSINDBK.NS", "BANDHANBNK.NS",
    ],
}

# ---------------------------------------------------------------------------
# Demo data
# ---------------------------------------------------------------------------

import random
random.seed(42)

def _gen_prices(base, n, vol=0.012):
    prices = [base]
    for _ in range(n - 1):
        chg = random.gauss(0.0002, vol)
        prices.append(round(prices[-1] * (1 + chg), 2))
    return prices

DEMO_STOCKS = {
    "RELIANCE.NS": {"name": "Reliance Industries", "base": 2850.0,  "sector": "Energy"},
    "TCS.NS":      {"name": "Tata Consultancy",     "base": 3920.0,  "sector": "Tech"},
    "HDFCBANK.NS": {"name": "HDFC Bank",            "base": 1720.0,  "sector": "Banking"},
    "INFY.NS":     {"name": "Infosys",              "base": 1580.0,  "sector": "Tech"},
    "ICICIBANK.NS":{"name": "ICICI Bank",           "base": 1240.0,  "sector": "Banking"},
    "ITC.NS":      {"name": "ITC Ltd",              "base": 465.0,   "sector": "FMCG"},
    "SBIN.NS":     {"name": "State Bank India",     "base": 815.0,   "sector": "Banking"},
    "BAJFINANCE.NS":{"name":"Bajaj Finance",        "base": 7200.0,  "sector": "Finance"},
    "BHARTIARTL.NS":{"name":"Bharti Airtel",        "base": 1680.0,  "sector": "Telecom"},
    "WIPRO.NS":    {"name": "Wipro",                "base": 520.0,   "sector": "Tech"},
    "HCLTECH.NS":  {"name": "HCL Technologies",     "base": 1890.0,  "sector": "Tech"},
    "TECHM.NS":    {"name": "Tech Mahindra",        "base": 1640.0,  "sector": "Tech"},
    "KOTAKBANK.NS":{"name": "Kotak Mahindra Bank",  "base": 1980.0,  "sector": "Banking"},
    "AXISBANK.NS": {"name": "Axis Bank",            "base": 1190.0,  "sector": "Banking"},
    "MPHASIS.NS":  {"name": "Mphasis",              "base": 2880.0,  "sector": "Tech"},
    "LTIM.NS":     {"name": "LTIMindtree",          "base": 5600.0,  "sector": "Tech"},
    "PERSISTENT.NS":{"name":"Persistent Systems",  "base": 5400.0,  "sector": "Tech"},
    "HINDUNILVR.NS":{"name":"Hindustan Unilever",  "base": 2320.0,  "sector": "FMCG"},
    "INDUSINDBK.NS":{"name":"IndusInd Bank",        "base": 1050.0,  "sector": "Banking"},
    "BANDHANBNK.NS":{"name":"Bandhan Bank",         "base": 195.0,   "sector": "Banking"},
}

def demo_quote(symbol):
    d = DEMO_STOCKS.get(symbol, {"name": symbol, "base": 1000.0, "sector": "?"})
    base  = d["base"]
    chg   = random.gauss(0, 0.015)
    price = round(base * (1 + chg), 2)
    prev  = round(base * (1 + random.gauss(0, 0.01)), 2)
    hi    = round(max(price, prev) * (1 + abs(random.gauss(0, 0.005))), 2)
    lo    = round(min(price, prev) * (1 - abs(random.gauss(0, 0.005))), 2)
    vol   = int(random.uniform(500_000, 10_000_000))
    mktcap= int(price * random.uniform(1e9, 5e12))
    return {
        "symbol":   symbol,
        "name":     d["name"],
        "price":    price,
        "prev":     prev,
        "change":   round(price - prev, 2),
        "pct":      round((price - prev) / prev * 100, 2),
        "high":     hi,
        "low":      lo,
        "volume":   vol,
        "mktcap":   mktcap,
        "sector":   d["sector"],
        "exchange": "NSE" if symbol.endswith(".NS") else "BSE",
        "pe":       round(random.uniform(15, 45), 1),
        "52w_high": round(price * random.uniform(1.05, 1.40), 2),
        "52w_low":  round(price * random.uniform(0.60, 0.95), 2),
    }

def demo_history(symbol, tf_key):
    tf   = TIMEFRAMES[tf_key]
    base = DEMO_STOCKS.get(symbol, {}).get("base", 1000.0)
    n    = {"1d": 78, "7d": 56, "1mo": 22, "3mo": 65, "1y": 52}[tf["period"]]
    return _gen_prices(base, n)

# ---------------------------------------------------------------------------
# Data layer
# ---------------------------------------------------------------------------

_quote_cache  = {}
_hist_cache   = {}
_cache_lock   = threading.Lock()
QUOTE_TTL     = 60    # seconds
HIST_TTL      = 300

def _fetch_quote(symbol, demo=False):
    if demo:
        return demo_quote(symbol)
    if not HAS_YFINANCE:
        return None
    try:
        t    = yf.Ticker(symbol)
        fi   = t.fast_info
        info = {}
        try:
            info = t.info or {}
        except Exception:
            pass
        price = getattr(fi, "last_price", None) or info.get("regularMarketPrice")
        prev  = getattr(fi, "previous_close", None) or info.get("previousClose")
        if price is None:
            hist = t.history(period="2d", interval="1d")
            if not hist.empty:
                price = float(hist["Close"].iloc[-1])
                prev  = float(hist["Close"].iloc[-2]) if len(hist) > 1 else price
        if price is None:
            return None
        prev  = prev or price
        chg   = round(price - prev, 2)
        pct   = round(chg / prev * 100, 2) if prev else 0
        return {
            "symbol":   symbol,
            "name":     info.get("longName") or info.get("shortName") or symbol,
            "price":    round(float(price), 2),
            "prev":     round(float(prev), 2),
            "change":   chg,
            "pct":      pct,
            "high":     round(float(getattr(fi, "day_high",  price) or price), 2),
            "low":      round(float(getattr(fi, "day_low",   price) or price), 2),
            "volume":   int(getattr(fi, "last_volume", 0) or 0),
            "mktcap":   int(getattr(fi, "market_cap",  0) or 0),
            "sector":   info.get("sector", ""),
            "exchange": "NSE" if symbol.endswith(".NS") else "BSE",
            "pe":       info.get("trailingPE"),
            "52w_high": round(float(getattr(fi, "year_high", price) or price), 2),
            "52w_low":  round(float(getattr(fi, "year_low",  price) or price), 2),
        }
    except Exception:
        return None

def get_quote(symbol, demo=False):
    now = time.time()
    with _cache_lock:
        if symbol in _quote_cache:
            q, ts = _quote_cache[symbol]
            if now - ts < QUOTE_TTL:
                return q
    q = _fetch_quote(symbol, demo)
    with _cache_lock:
        _quote_cache[symbol] = (q, now)
    return q

def get_history(symbol, tf_key, demo=False):
    key = f"{symbol}:{tf_key}"
    now = time.time()
    with _cache_lock:
        if key in _hist_cache:
            prices, ts = _hist_cache[key]
            if now - ts < HIST_TTL:
                return prices
    if demo:
        prices = demo_history(symbol, tf_key)
    else:
        prices = []
        if HAS_YFINANCE:
            try:
                tf   = TIMEFRAMES[tf_key]
                t    = yf.Ticker(symbol)
                hist = t.history(period=tf["period"], interval=tf["interval"])
                if not hist.empty:
                    prices = [round(float(v), 2) for v in hist["Close"].dropna().tolist()]
            except Exception:
                pass
    with _cache_lock:
        _hist_cache[key] = (prices, now)
    return prices

# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------

def load_watchlists():
    if DATA_FILE.exists():
        try:
            with open(DATA_FILE) as f:
                data = json.load(f)
                if isinstance(data, dict) and data:
                    return data
        except Exception:
            pass
    return {k: list(v) for k, v in DEFAULT_WATCHLISTS.items()}

def save_watchlists(wl):
    try:
        with open(DATA_FILE, "w") as f:
            json.dump(wl, f, indent=2)
    except Exception:
        pass

# ---------------------------------------------------------------------------
# ASCII chart engine
# ---------------------------------------------------------------------------

def build_chart(prices, width, height):
    """
    Returns a list of `height` strings each `width` chars wide.
    Draws a line chart using block chars: full block for point, pipe for fill.
    Pure ASCII fallback chars used if block chars unavailable.
    """
    if not prices or width < 4 or height < 3:
        return ["No data"] + [""] * (height - 1)

    mn  = min(prices)
    mx  = max(prices)
    rng = mx - mn or 1

    # Sample prices down to fit width
    if len(prices) > width:
        step   = len(prices) / width
        sample = [prices[int(i * step)] for i in range(width)]
    else:
        sample = prices
        # Stretch to fill width
        if len(sample) < width:
            stretched = []
            for i in range(width):
                idx = int(i * len(sample) / width)
                stretched.append(sample[min(idx, len(sample) - 1)])
            sample = stretched

    def price_to_row(p):
        return int((mx - p) / rng * (height - 1))

    # Build grid
    grid = [[" "] * width for _ in range(height)]

    prev_row = price_to_row(sample[0])
    for col, price in enumerate(sample):
        row = price_to_row(price)
        # Fill column from prev_row to row (vertical line between points)
        lo_row = min(prev_row, row)
        hi_row = max(prev_row, row)
        for r in range(lo_row, hi_row + 1):
            if 0 <= r < height:
                grid[r][col] = "|"
        # Mark the exact point
        if 0 <= row < height:
            grid[row][col] = "*"
        prev_row = row

    return ["".join(row) for row in grid]

def build_sparkline(prices, width=12):
    """Single-line mini chart using ASCII chars."""
    if not prices or width < 2:
        return "-" * width
    mn  = min(prices)
    mx  = max(prices)
    rng = mx - mn or 1
    bars = "_.-:=xX#"
    n    = len(bars)
    step = max(1, len(prices) // width)
    sample = [prices[i] for i in range(0, len(prices), step)][:width]
    while len(sample) < width:
        sample.append(sample[-1])
    result = ""
    for p in sample[:width]:
        idx = int((p - mn) / rng * (n - 1))
        result += bars[min(idx, n - 1)]
    return result

# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------

def fmt_price(p):
    if p is None: return "  -.--"
    return f"{p:>10,.2f}"

def fmt_chg(chg, pct):
    if chg is None: return "     -"
    sign = "+" if chg >= 0 else ""
    return f"{sign}{chg:>8.2f} ({sign}{pct:.2f}%)"

def fmt_vol(v):
    if not v: return "-"
    if v >= 1e7: return f"{v/1e7:.2f}Cr"
    if v >= 1e5: return f"{v/1e5:.2f}L"
    return str(v)

def fmt_cap(c):
    if not c: return "-"
    if c >= 1e12: return f"{c/1e12:.2f}T"
    if c >= 1e9:  return f"{c/1e9:.1f}B"
    if c >= 1e7:  return f"{c/1e7:.1f}Cr"
    return str(c)

def market_status():
    """NSE is open Mon-Fri 9:15-15:30 IST (UTC+5:30)."""
    now_ist = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
    if now_ist.weekday() >= 5:
        return "CLOSED (Weekend)"
    t = now_ist.time()
    from datetime import time as dtime
    if dtime(9, 15) <= t <= dtime(15, 30):
        return "OPEN"
    if t < dtime(9, 15):
        return f"Pre-market  opens {dtime(9,15)}"
    return "CLOSED"

# ---------------------------------------------------------------------------
# Colours
# ---------------------------------------------------------------------------

C_DEFAULT  = 0
C_HEADER   = 1
C_SEL      = 2
C_DIM      = 3
C_UP       = 4
C_DOWN     = 5
C_FLAT     = 6
C_TITLE    = 7
C_SPARK_UP = 8
C_SPARK_DN = 9
C_LABEL    = 10
C_OPEN     = 11
C_AXIS     = 12

def init_colors():
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(C_HEADER,   curses.COLOR_BLACK,  curses.COLOR_WHITE)
    curses.init_pair(C_SEL,      curses.COLOR_BLACK,  curses.COLOR_CYAN)
    curses.init_pair(C_DIM,      curses.COLOR_WHITE,  -1)
    curses.init_pair(C_UP,       curses.COLOR_GREEN,  -1)
    curses.init_pair(C_DOWN,     curses.COLOR_RED,    -1)
    curses.init_pair(C_FLAT,     curses.COLOR_YELLOW, -1)
    curses.init_pair(C_TITLE,    curses.COLOR_CYAN,   -1)
    curses.init_pair(C_SPARK_UP, curses.COLOR_GREEN,  -1)
    curses.init_pair(C_SPARK_DN, curses.COLOR_RED,    -1)
    curses.init_pair(C_LABEL,    curses.COLOR_CYAN,   -1)
    curses.init_pair(C_OPEN,     curses.COLOR_GREEN,  curses.COLOR_BLACK)
    curses.init_pair(C_AXIS,     curses.COLOR_YELLOW, -1)

def pct_color(pct):
    if pct is None: return C_FLAT
    if pct > 0:  return C_UP
    if pct < 0:  return C_DOWN
    return C_FLAT

# ---------------------------------------------------------------------------
# Curses helpers
# ---------------------------------------------------------------------------

def ss(win, y, x, text, attr=0):
    h, w = win.getmaxyx()
    if y < 0 or y >= h or x < 0 or x >= w - 1:
        return
    try:
        win.addstr(y, x, str(text)[:w - x - 1], attr)
    except curses.error:
        pass

def hl(win, y, x, n, ch="-"):
    h, w = win.getmaxyx()
    if y < 0 or y >= h:
        return
    n = min(n, w - x - 1)
    if n > 0:
        try:
            win.hline(y, x, ord(ch), n)
        except curses.error:
            pass

# ---------------------------------------------------------------------------
# Draw: header bar
# ---------------------------------------------------------------------------

def draw_header(win, wl_name, demo):
    h, w = win.getmaxyx()
    win.bkgd(ord(" "), curses.color_pair(C_HEADER) | curses.A_BOLD)
    win.erase()
    now    = datetime.now().strftime("%H:%M:%S")
    status = market_status()
    s_attr = curses.color_pair(C_OPEN) if status == "OPEN" else curses.color_pair(C_HEADER)
    demo_s = "  [DEMO]" if demo else ""
    title  = f"DALAL  -  {wl_name}{demo_s}"
    right  = f"NSE/BSE  {now}"
    ss(win, 0, 1, title, curses.color_pair(C_HEADER) | curses.A_BOLD)
    ss(win, 0, w // 2 - len(status) // 2, status, s_attr | curses.A_BOLD)
    ss(win, 0, max(1, w - len(right) - 2), right, curses.color_pair(C_HEADER))

# ---------------------------------------------------------------------------
# Draw: watchlist tab bar
# ---------------------------------------------------------------------------

def draw_tabbar(win, watchlists, current):
    win.erase()
    h, w = win.getmaxyx()
    x = 1
    names = list(watchlists.keys())
    for i, name in enumerate(names):
        tag  = f"[{i+1}] {name}"
        sel  = (name == current)
        attr = curses.A_BOLD | curses.color_pair(C_HEADER) if sel else curses.color_pair(C_DIM) | curses.A_DIM
        if x + len(tag) + 2 >= w:
            ss(win, 0, x, "...", curses.color_pair(C_DIM))
            break
        ss(win, 0, x, tag, attr)
        x += len(tag) + 3

# ---------------------------------------------------------------------------
# Draw: watchlist
# ---------------------------------------------------------------------------

def draw_watchlist(win, symbols, quotes, selected_idx, scroll_offset, demo):
    win.erase()
    h, w = win.getmaxyx()

    SPARK_W = 14
    C_SYM   = 14
    C_NAME  = 22
    C_PRICE = 12
    C_CHG   = 18
    C_VOL   = 9
    # remaining for sparkline

    hdr = (f"  {'Symbol':<{C_SYM}} {'Name':<{C_NAME}} {'Price (INR)':>{C_PRICE}} "
           f"{'Change':>{C_CHG}} {'Volume':>{C_VOL}}  {'7D Chart':^{SPARK_W}}")
    ss(win, 0, 0, hdr, curses.color_pair(C_HEADER) | curses.A_BOLD)
    hl(win, 1, 0, w - 1)

    visible = h - 2
    if selected_idx < scroll_offset:
        scroll_offset = selected_idx
    elif selected_idx >= scroll_offset + visible:
        scroll_offset = selected_idx - visible + 1

    for i in range(visible):
        idx = i + scroll_offset
        if idx >= len(symbols):
            break
        row    = i + 2
        sym    = symbols[idx]
        q      = quotes.get(sym)
        is_sel = (idx == selected_idx)

        if q is None:
            loading = f"  {sym:<{C_SYM}} loading..."
            ss(win, row, 0, loading, curses.color_pair(C_DIM) | curses.A_DIM)
            continue

        pct    = q.get("pct", 0)
        chg    = q.get("change", 0)
        price  = q.get("price")
        name   = (q.get("name") or sym)[:C_NAME]
        vol    = fmt_vol(q.get("volume"))
        sym_s  = sym.replace(".NS", "").replace(".BO", "")[:C_SYM]
        spark  = build_sparkline(quotes.get(f"_hist_{sym}", []), SPARK_W)

        price_s = fmt_price(price)
        chg_s   = fmt_chg(chg, pct)
        col     = pct_color(pct)

        if is_sel:
            base_attr  = curses.color_pair(C_SEL) | curses.A_BOLD
            price_attr = base_attr
            chg_attr   = base_attr
            spark_attr = base_attr
            ind        = ">"
        else:
            base_attr  = curses.color_pair(C_DIM)
            price_attr = curses.color_pair(col) | curses.A_BOLD
            chg_attr   = curses.color_pair(col)
            spark_attr = curses.color_pair(C_SPARK_UP if pct >= 0 else C_SPARK_DN)
            ind        = " "

        line = (f"{ind} {sym_s:<{C_SYM}} {name:<{C_NAME}} {price_s:>{C_PRICE}} "
                f"{'':>{C_CHG}} {vol:>{C_VOL}}  {'':^{SPARK_W}}")
        ss(win, row, 0, line, base_attr)

        # Overlay coloured fields
        price_x = 2 + C_SYM + 1 + C_NAME + 1
        chg_x   = price_x + C_PRICE + 1
        vol_x   = chg_x + C_CHG + 1
        spark_x = vol_x + C_VOL + 2

        if not is_sel:
            ss(win, row, price_x, f"{price_s:>{C_PRICE}}", price_attr)
            ss(win, row, chg_x,   f"{chg_s:>{C_CHG}}",    chg_attr)
            ss(win, row, spark_x, spark[:SPARK_W],         spark_attr)

    if not symbols:
        ss(win, 3, 2, "Empty watchlist. Press 'a' to add a stock.", curses.color_pair(C_DIM))

    return scroll_offset

# ---------------------------------------------------------------------------
# Draw: chart view
# ---------------------------------------------------------------------------

def draw_chart(win, symbol, quote, prices, tf_key):
    win.erase()
    h, w = win.getmaxyx()
    if not prices:
        ss(win, h // 2, w // 2 - 10, "No price data available.", curses.color_pair(C_DIM))
        return

    q      = quote or {}
    name   = q.get("name", symbol)
    price  = q.get("price")
    pct    = q.get("pct", 0)
    chg    = q.get("change", 0)
    hi     = q.get("high")
    lo     = q.get("low")
    vol    = fmt_vol(q.get("volume"))
    mktcap = fmt_cap(q.get("mktcap"))
    pe     = q.get("pe")
    w52h   = q.get("52w_high")
    w52l   = q.get("52w_low")
    exch   = q.get("exchange", "NSE")
    sector = q.get("sector", "")
    sym_s  = symbol.replace(".NS", "").replace(".BO", "")
    tf_lbl = TIMEFRAMES[tf_key]["label"]
    col    = pct_color(pct)

    row = 0

    # Title row
    title  = f"{sym_s}  {name}"
    ss(win, row, 1, title, curses.color_pair(C_TITLE) | curses.A_BOLD)
    exch_s = f"[{exch}]"
    ss(win, row, w - len(exch_s) - 2, exch_s, curses.color_pair(C_LABEL))
    row += 1

    # Price + change
    price_s = f"INR {fmt_price(price).strip()}"
    chg_s   = fmt_chg(chg, pct)
    ss(win, row, 1, price_s, curses.color_pair(col) | curses.A_BOLD)
    ss(win, row, 1 + len(price_s) + 2, chg_s, curses.color_pair(col))
    ss(win, row, w - len(tf_lbl) - 3, f"[{tf_lbl}]", curses.color_pair(C_LABEL) | curses.A_BOLD)
    row += 1

    hl(win, row, 0, w - 1); row += 1

    # Chart area — leave space for y-axis labels and bottom labels
    YAXIS_W  = 12
    chart_w  = w - YAXIS_W - 3
    chart_h  = max(5, h - row - 7)

    chart_lines = build_chart(prices, chart_w, chart_h)

    mn  = min(prices)
    mx  = max(prices)
    rng = mx - mn or 1

    # Draw y-axis labels + chart
    for ci, line in enumerate(chart_lines):
        r = row + ci
        if r >= h - 6:
            break
        # Y-axis price label (at top, middle, bottom)
        label = ""
        if ci == 0:
            label = f"{mx:>9,.1f} |"
        elif ci == chart_h // 2:
            mid = mn + rng / 2
            label = f"{mid:>9,.1f} |"
        elif ci == chart_h - 1:
            label = f"{mn:>9,.1f} |"
        else:
            label = " " * 10 + "|"

        ss(win, r, 0, label, curses.color_pair(C_AXIS))

        # Chart line — colour based on price direction at that row
        line_attr = curses.color_pair(C_UP if pct >= 0 else C_DOWN)
        ss(win, r, YAXIS_W + 1, line, line_attr)

    # X-axis line
    xrow = row + chart_h
    if xrow < h - 5:
        ss(win, xrow, YAXIS_W, "+" + "-" * min(chart_w, w - YAXIS_W - 2),
           curses.color_pair(C_AXIS))
        xrow += 1

        # X-axis labels (start / mid / end)
        n = len(prices)
        if n >= 3:
            from_s = "start"
            mid_s  = "mid"
            now_s  = "now"
            lx     = YAXIS_W + 1
            mx_pos = lx + chart_w // 2 - len(mid_s) // 2
            rx     = lx + chart_w - len(now_s) - 1
            ss(win, xrow, lx,     from_s, curses.color_pair(C_AXIS))
            ss(win, xrow, mx_pos, mid_s,  curses.color_pair(C_AXIS))
            ss(win, xrow, rx,     now_s,  curses.color_pair(C_AXIS))
        xrow += 2

    # Stats panel (two rows)
    if xrow < h - 1:
        hl(win, xrow, 0, w - 1); xrow += 1
    stats_row = xrow
    stats = [
        ("Day Hi",  f"INR {hi:,.2f}" if hi else "-"),
        ("Day Lo",  f"INR {lo:,.2f}" if lo else "-"),
        ("Volume",  vol),
        ("Mkt Cap", mktcap),
        ("P/E",     f"{pe:.1f}" if pe else "-"),
        ("52W Hi",  f"INR {w52h:,.2f}" if w52h else "-"),
        ("52W Lo",  f"INR {w52l:,.2f}" if w52l else "-"),
        ("Sector",  sector or "-"),
    ]
    col_w = max(18, (w - 2) // 4)
    for si, (lbl, val) in enumerate(stats):
        sx = 1 + (si % 4) * col_w
        sy = stats_row + si // 4
        if sy >= h - 1:
            break
        ss(win, sy, sx, f"{lbl}: ", curses.color_pair(C_LABEL))
        ss(win, sy, sx + len(lbl) + 2, val, curses.color_pair(C_DIM) | curses.A_BOLD)

# ---------------------------------------------------------------------------
# Draw: controls bar
# ---------------------------------------------------------------------------

def draw_controls(win, view):
    h, w = win.getmaxyx()
    win.erase()
    hl(win, 0, 0, w - 1)
    if view == "watchlist":
        ctrl = "UP/DOWN:navigate  ENTER:chart  a:add stock  d:delete  n:new list  TAB:switch list  r:refresh  q:quit"
    else:
        ctrl = "b/ESC:back  1:1D  2:1W  3:1M  4:3M  5:1Y  r:refresh  q:quit"
    ss(win, 1, 1, ctrl, curses.color_pair(C_DIM))

# ---------------------------------------------------------------------------
# Draw: input prompt
# ---------------------------------------------------------------------------

def prompt(stdscr, message):
    """Simple single-line input at bottom of screen."""
    h, w = stdscr.getmaxyx()
    curses.curs_set(1)
    stdscr.addstr(h - 1, 0, " " * (w - 1))
    stdscr.addstr(h - 1, 0, message[:w - 1], curses.A_BOLD)
    stdscr.refresh()
    curses.echo()
    buf = stdscr.getstr(h - 1, len(message), 40)
    curses.noecho()
    curses.curs_set(0)
    return buf.decode("utf-8", errors="ignore").strip().upper()

# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def main(stdscr, demo):
    curses.curs_set(0)
    stdscr.timeout(300)
    init_colors()

    watchlists   = load_watchlists()
    wl_names     = list(watchlists.keys())
    current_wl   = wl_names[0]
    view         = "watchlist"
    selected_idx = 0
    scroll_off   = 0
    chart_sym    = None
    chart_tf     = DEFAULT_TF
    quotes       = {}       # symbol -> quote dict (also _hist_SYM for spark)
    fetch_set    = set()    # symbols currently being fetched
    fetch_lock2  = threading.Lock()
    last_refresh = 0.0
    REFRESH_INT  = 60

    def fetch_symbol(sym):
        with fetch_lock2:
            if sym in fetch_set:
                return
            fetch_set.add(sym)
        q = get_quote(sym, demo)
        h = get_history(sym, "2", demo)   # always fetch 1W for sparkline
        with _cache_lock:
            if q:
                quotes[sym] = q
            quotes[f"_hist_{sym}"] = h
        with fetch_lock2:
            fetch_set.discard(sym)

    def refresh_all():
        nonlocal last_refresh
        syms = watchlists.get(current_wl, [])
        for sym in syms:
            threading.Thread(target=fetch_symbol, args=(sym,), daemon=True).start()
        last_refresh = time.time()

    refresh_all()

    while True:
        # Sync watchlist names
        wl_names = list(watchlists.keys())
        if current_wl not in watchlists:
            current_wl = wl_names[0] if wl_names else "Default"

        h, w = stdscr.getmaxyx()
        nr   = max(0, int(REFRESH_INT - (time.time() - last_refresh)))

        TB = 1; TB2 = 1; CT = 2
        BH = max(4, h - TB - TB2 - CT)

        top_w = curses.newwin(TB,  w, 0,           0)
        tab_w = curses.newwin(TB2, w, TB,           0)
        bod_w = curses.newwin(BH,  w, TB + TB2,     0)
        ctl_w = curses.newwin(CT,  w, TB + TB2 + BH, 0)

        draw_header(top_w, current_wl, demo)
        draw_tabbar(tab_w, watchlists, current_wl)
        draw_controls(ctl_w, view)

        if view == "watchlist":
            scroll_off = draw_watchlist(
                bod_w, watchlists.get(current_wl, []),
                quotes, selected_idx, scroll_off, demo
            )
        elif view == "chart" and chart_sym:
            q      = quotes.get(chart_sym)
            prices = get_history(chart_sym, chart_tf, demo)
            draw_chart(bod_w, chart_sym, q, prices, chart_tf)

        top_w.noutrefresh(); tab_w.noutrefresh()
        bod_w.noutrefresh(); ctl_w.noutrefresh()
        curses.doupdate()

        if time.time() - last_refresh >= REFRESH_INT:
            refresh_all()

        key = stdscr.getch()
        if key == -1:
            continue

        syms = watchlists.get(current_wl, [])

        if key in (ord("q"), ord("Q")):
            break

        elif key in (ord("r"), ord("R")):
            with _cache_lock:
                _quote_cache.clear()
                _hist_cache.clear()
            refresh_all()
            if view == "chart" and chart_sym:
                threading.Thread(target=fetch_symbol, args=(chart_sym,), daemon=True).start()

        elif key in (ord("b"), 27):
            if view != "watchlist":
                view = "watchlist"

        elif view == "watchlist":
            if key == curses.KEY_UP:
                selected_idx = max(0, selected_idx - 1)
            elif key == curses.KEY_DOWN:
                selected_idx = min(len(syms) - 1, selected_idx + 1) if syms else 0
            elif key in (curses.KEY_ENTER, ord("\n"), ord("\r")):
                if syms and selected_idx < len(syms):
                    chart_sym = syms[selected_idx]
                    chart_tf  = DEFAULT_TF
                    view      = "chart"
                    threading.Thread(target=fetch_symbol, args=(chart_sym,), daemon=True).start()
            elif key == ord("\t"):
                # Cycle watchlists
                idx = wl_names.index(current_wl) if current_wl in wl_names else 0
                current_wl   = wl_names[(idx + 1) % len(wl_names)]
                selected_idx = 0; scroll_off = 0
                refresh_all()
            elif key in (ord("a"), ord("A")):
                sym = prompt(stdscr, "Add symbol (e.g. INFY.NS or INFY.BO): ")
                if sym:
                    if "." not in sym:
                        sym += ".NS"
                    if sym not in watchlists[current_wl]:
                        watchlists[current_wl].append(sym)
                        save_watchlists(watchlists)
                        threading.Thread(target=fetch_symbol, args=(sym,), daemon=True).start()
            elif key in (ord("d"), ord("D")):
                if syms and selected_idx < len(syms):
                    watchlists[current_wl].pop(selected_idx)
                    save_watchlists(watchlists)
                    selected_idx = max(0, selected_idx - 1)
            elif key in (ord("n"), ord("N")):
                name = prompt(stdscr, "New watchlist name: ")
                if name and name not in watchlists:
                    watchlists[name] = []
                    save_watchlists(watchlists)
                    current_wl   = name
                    selected_idx = 0
            else:
                for i, name in enumerate(wl_names[:9], 1):
                    if key == ord(str(i)):
                        current_wl   = name
                        selected_idx = 0; scroll_off = 0
                        refresh_all()
                        break

        elif view == "chart":
            for k, tf in TIMEFRAMES.items():
                if key == ord(k):
                    chart_tf = k
                    break

# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def run():
    parser = argparse.ArgumentParser(description="DALAL - Indian Stock Market Terminal")
    parser.add_argument("--demo", "-d", action="store_true",
                        help="Demo mode with simulated prices (no internet needed)")
    args = parser.parse_args()

    if not args.demo and not HAS_YFINANCE:
        print("yfinance not installed. Run:  pip install yfinance")
        print("Or use demo mode:             python3 dalal.py --demo")
        sys.exit(1)

    try:
        curses.wrapper(main, args.demo)
    except KeyboardInterrupt:
        pass
    print("Goodbye.")

if __name__ == "__main__":
    run()
