#!/usr/bin/env python3
"""
DALAL - Indian Stock Market Terminal
<<<<<<< HEAD
NSE (.NS) and BSE (.BO) via yfinance. Free, no API key.

    python3 dalal.py        live data
    python3 dalal.py --demo no internet needed

pip install yfinance feedparser
"""

import curses, os, sys, json, time, math, threading, argparse, random, re, html
import urllib.request, urllib.error, ssl, xml.etree.ElementTree as ET
=======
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
>>>>>>> b695b6188b147d4439f978c575a3e50d2769d66c
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    import yfinance as yf
<<<<<<< HEAD
    HAS_YF = True
except ImportError:
    HAS_YF = False

try:
    import feedparser
    HAS_FEEDPARSER = True
except ImportError:
    HAS_FEEDPARSER = False

random.seed(int(time.time()) // 60)

# ── paths ────────────────────────────────────────────────────────────────────
WL_FILE    = Path.home() / ".dalal_watchlists.json"
PORT_FILE  = Path.home() / ".dalal_portfolio.json"

# ── timeframes ───────────────────────────────────────────────────────────────
=======
    HAS_YFINANCE = True
except ImportError:
    HAS_YFINANCE = False

# ---------------------------------------------------------------------------
# Config & paths
# ---------------------------------------------------------------------------

DATA_FILE = Path.home() / ".dalal_watchlists.json"

>>>>>>> b695b6188b147d4439f978c575a3e50d2769d66c
TIMEFRAMES = {
    "1": {"label": "1D",  "period": "1d",  "interval": "5m"},
    "2": {"label": "1W",  "period": "7d",  "interval": "30m"},
    "3": {"label": "1M",  "period": "1mo", "interval": "1d"},
    "4": {"label": "3M",  "period": "3mo", "interval": "1d"},
    "5": {"label": "1Y",  "period": "1y",  "interval": "1wk"},
}
DEFAULT_TF = "2"

<<<<<<< HEAD
# ── default watchlists ───────────────────────────────────────────────────────
DEFAULT_WL = {
    "Nifty 50": ["RELIANCE.NS","TCS.NS","HDFCBANK.NS","INFY.NS","ICICIBANK.NS",
                 "HINDUNILVR.NS","ITC.NS","SBIN.NS","BAJFINANCE.NS","BHARTIARTL.NS"],
    "Tech":     ["TCS.NS","INFY.NS","WIPRO.NS","HCLTECH.NS","TECHM.NS",
                 "MPHASIS.NS","LTM.NS","PERSISTENT.NS"],  # Fixed LTIM to LTM.NS
    "Banking":  ["HDFCBANK.NS","ICICIBANK.NS","SBIN.NS","KOTAKBANK.NS",
                 "AXISBANK.NS","INDUSINDBK.NS","BANDHANBNK.NS"],
}

# ── news RSS feeds for per-stock news ────────────────────────────────────────
NEWS_FEEDS = [
    ("Google News - India Markets", "https://news.google.com/rss/search?q=india%20stock%20market%20when:2d&hl=en-IN&gl=IN&ceid=IN:en"),
    ("Economic Times Markets", "https://economictimes.indiatimes.com/markets/rss.cms"),
    ("Moneycontrol",           "https://www.moneycontrol.com/rss/marketreports.xml"),
    ("Business Standard",      "https://www.business-standard.com/rss/markets-106.rss"),
    ("LiveMint",               "https://www.livemint.com/rss/markets"),
]

SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode    = ssl.CERT_NONE
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"

# ════════════════════════════════════════════════════════════════════════════
# Demo data
# ════════════════════════════════════════════════════════════════════════════

DEMO_STOCKS = {
    "RELIANCE.NS": {"name":"Reliance Industries","base":2850.0, "sector":"Energy",   "industry":"Oil & Gas","eps":96.4, "rev":8.8e12,"debt":3.1e12,"div":9.0},
    "TCS.NS":      {"name":"Tata Consultancy",   "base":3920.0, "sector":"Tech",     "industry":"IT Services","eps":121.0,"rev":2.4e12,"debt":0.0,  "div":28.0},
    "HDFCBANK.NS": {"name":"HDFC Bank",          "base":1720.0, "sector":"Banking",  "industry":"Private Bank","eps":85.6,"rev":1.9e12,"debt":0.0,  "div":19.5},
    "INFY.NS":     {"name":"Infosys",            "base":1580.0, "sector":"Tech",     "industry":"IT Services","eps":66.2,"rev":1.54e12,"debt":0.0, "div":21.0},
    "ICICIBANK.NS":{"name":"ICICI Bank",         "base":1240.0, "sector":"Banking",  "industry":"Private Bank","eps":58.0,"rev":1.2e12,"debt":0.0,  "div":10.0},
    "ITC.NS":      {"name":"ITC Ltd",            "base":465.0,  "sector":"FMCG",     "industry":"Conglomerate","eps":15.3,"rev":0.7e12,"debt":0.0,  "div":7.5},
    "SBIN.NS":     {"name":"State Bank India",   "base":815.0,  "sector":"Banking",  "industry":"Public Bank","eps":68.2,"rev":4.1e12,"debt":0.0,  "div":13.7},
    "BAJFINANCE.NS":{"name":"Bajaj Finance",     "base":7200.0, "sector":"Finance",  "industry":"NBFC","eps":310.0,"rev":0.54e12,"debt":1.2e12,"div":36.0},
    "BHARTIARTL.NS":{"name":"Bharti Airtel",     "base":1680.0, "sector":"Telecom",  "industry":"Telecom","eps":35.4,"rev":1.6e12,"debt":1.9e12,"div":8.0},
    "WIPRO.NS":    {"name":"Wipro",              "base":520.0,  "sector":"Tech",     "industry":"IT Services","eps":22.4,"rev":0.9e12,"debt":0.04e12,"div":5.0},
    "HCLTECH.NS":  {"name":"HCL Technologies",  "base":1890.0, "sector":"Tech",     "industry":"IT Services","eps":72.0,"rev":1.1e12,"debt":0.0,  "div":18.0},
    "TECHM.NS":    {"name":"Tech Mahindra",      "base":1640.0, "sector":"Tech",     "industry":"IT Services","eps":48.0,"rev":0.52e12,"debt":0.04e12,"div":28.0},
    "KOTAKBANK.NS":{"name":"Kotak Mahindra Bank","base":1980.0, "sector":"Banking",  "industry":"Private Bank","eps":85.0,"rev":0.72e12,"debt":0.0,  "div":2.0},
    "AXISBANK.NS": {"name":"Axis Bank",          "base":1190.0, "sector":"Banking",  "industry":"Private Bank","eps":78.0,"rev":1.05e12,"debt":0.0, 'div':1.0},
    "MPHASIS.NS":  {"name":"Mphasis",            "base":2880.0, "sector":"Tech",     "industry":"IT Services","eps":98.0,"rev":0.16e12,"debt":0.0,  "div":55.0},
    "LTM.NS":      {"name":"LTIMindtree",        "base":5600.0, "sector":"Tech",     "industry":"IT Services","eps":198.0,"rev":0.38e12,"debt":0.0, "div":45.0},
    "PERSISTENT.NS":{"name":"Persistent Systems","base":5400.0, "sector":"Tech",     "industry":"IT Services","eps":148.0,"rev":0.26e12,"debt":0.0, "div":12.0},
    "HINDUNILVR.NS":{"name":"Hindustan Unilever","base":2320.0, "sector":"FMCG",     "industry":"FMCG","eps":45.0,"rev":0.6e12,"debt":0.0,   "div":24.0},
    "INDUSINDBK.NS":{"name":"IndusInd Bank",     "base":1050.0, "sector":"Banking",  "industry":"Private Bank","eps":102.0,"rev":0.51e12,"debt":0.0,"div":16.5},
    "BANDHANBNK.NS":{"name":"Bandhan Bank",      "base":195.0,  "sector":"Banking",  "industry":"Small Bank","eps":8.0,"rev":0.12e12,"debt":0.0,   "div":0.0},
}
=======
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
>>>>>>> b695b6188b147d4439f978c575a3e50d2769d66c

def _gen_prices(base, n, vol=0.012):
    prices = [base]
    for _ in range(n - 1):
<<<<<<< HEAD
        prices.append(round(prices[-1] * (1 + random.gauss(0.0002, vol)), 2))
    return prices

def demo_quote(sym):
    d     = DEMO_STOCKS.get(sym, {"name":sym,"base":1000.0,"sector":"?","industry":"?","eps":10,"rev":1e10,"debt":0,"div":0})
    base  = d["base"]
    price = round(base * (1 + random.gauss(0, 0.015)), 2)
    prev  = round(base * (1 + random.gauss(0, 0.01)), 2)
    eps   = d.get("eps", 0)
    return {
        "symbol":sym,"name":d["name"],"price":price,"prev":prev,
        "change":round(price-prev,2),"pct":round((price-prev)/prev*100,2),
        "high":round(max(price,prev)*(1+abs(random.gauss(0,0.005))),2),
        "low": round(min(price,prev)*(1-abs(random.gauss(0,0.005))),2),
        "volume":int(random.uniform(5e5,1e7)),
        "mktcap":int(price*random.uniform(1e9,5e12)),
        "sector":d["sector"],"industry":d.get("industry",""),
        "exchange":"NSE" if sym.endswith(".NS") else "BSE",
        "pe":round(price/eps,1) if eps else None,
        "eps":eps,"revenue":d.get("rev",0),"debt":d.get("debt",0),
        "dividend":d.get("div",0),
        "52w_high":round(price*random.uniform(1.05,1.40),2),
        "52w_low": round(price*random.uniform(0.60,0.95),2),
        "earnings_date":"2026-07-15",
    }

def demo_history(sym, tf_key):
    base = DEMO_STOCKS.get(sym,{}).get("base",1000.0)
    n    = {"1d":78,"7d":56,"1mo":22,"3mo":65,"1y":52}[TIMEFRAMES[tf_key]["period"]]
    return _gen_prices(base, n)

DEMO_NEWS = [
    "Sensex rallies 400 pts on strong FII inflows; IT stocks lead gains",
    "RBI holds repo rate steady at 6.5% amid easing inflation",
    "TCS bags $2B deal from European banking giant",
    "HDFC Bank Q4 net profit jumps 18% YoY to Rs 16,512 crore",
    "Reliance Jio crosses 500 million subscribers milestone",
    "Nifty 50 hits all-time high of 24,800 in intraday trade",
    "Infosys raises FY27 revenue guidance to 8-10% in constant currency",
    "Bajaj Finance sees surge in consumer lending demand in Q4",
    "SEBI tightens F&O rules to curb retail speculation",
    "India GDP growth revised up to 7.2% for FY26 by IMF",
]

# ════════════════════════════════════════════════════════════════════════════
# Data layer — quotes, history, news, fundamentals
# ════════════════════════════════════════════════════════════════════════════

_qcache, _hcache, _ncache = {}, {}, {}
_clock = threading.Lock()
QTTL, HTTL, NTTL = 60, 300, 600

def get_quote(sym, demo=False):
    now = time.time()
    with _clock:
        if sym in _qcache and now - _qcache[sym][1] < QTTL:
            return _qcache[sym][0]
    if demo:
        q = demo_quote(sym)
    else:
        q = _fetch_quote(sym)
    with _clock:
        _qcache[sym] = (q, now)
    return q

def _fetch_quote(sym):
    if not HAS_YF: return None
    try:
        t = yf.Ticker(sym)
        info = {}
        try:
            info = t.info or {}
        except:
            pass
            
        # Completely bypass fast_info to block terminal exceptions
        price = info.get("currentPrice") or info.get("regularMarketPrice") or info.get("regularMarketPreviousClose")
        prev = info.get("regularMarketPreviousClose") or info.get("previousClose") or price
        
        # Robust alternate path: If standard mapping is empty, pull raw dataframes
        if price is None:
            h = t.history(period="3d", interval="1d")
            if not h.empty:
                price = float(h["Close"].iloc[-1])
                prev = float(h["Close"].iloc[-2]) if len(h) > 1 else price
                
        if price is None: 
            return None
            
        prev = prev or price
        chg = round(price - prev, 2)
        pct = round(chg / prev * 100, 2) if prev else 0
        eps = info.get("trailingEps") or info.get("epsTrailingTwelveMonths")
        
        return {
            "symbol": sym,
            "name": info.get("longName") or info.get("shortName") or sym,
            "price": round(float(price), 2),
            "prev": round(float(prev), 2),
            "change": chg,
            "pct": pct,
            "high": round(float(info.get("dayHigh") or price), 2),
            "low": round(float(info.get("dayLow") or price), 2),
            "volume": int(info.get("volume") or info.get("regularMarketVolume") or 0),
            "mktcap": int(info.get("marketCap") or 0),
            "sector": info.get("sector", ""),
            "industry": info.get("industry", ""),
            "exchange": "NSE" if sym.endswith(".NS") else "BSE",
            "pe": info.get("trailingPE"),
            "eps": eps,
            "revenue": info.get("totalRevenue", 0),
            "debt": info.get("totalDebt", 0),
            "dividend": info.get("dividendRate", 0),
            "52w_high": round(float(info.get("fiftyTwoWeekHigh") or price), 2),
            "52w_low": round(float(info.get("fiftyTwoWeekLow") or price), 2),
            "earnings_date": "—",
=======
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
>>>>>>> b695b6188b147d4439f978c575a3e50d2769d66c
        }
    except Exception:
        return None

<<<<<<< HEAD
def get_history(sym, tf_key, demo=False):
    key = f"{sym}:{tf_key}"
    now = time.time()
    with _clock:
        if key in _hcache and now - _hcache[key][1] < HTTL:
            return _hcache[key][0]
    if demo:
        prices = demo_history(sym, tf_key)
    else:
        prices = []
        if HAS_YF:
            try:
                tf = TIMEFRAMES[tf_key]
                h  = yf.Ticker(sym).history(period=tf["period"],interval=tf["interval"])
                if not h.empty:
                    prices = [round(float(v),2) for v in h["Close"].dropna()]
            except: pass
    with _clock:
        _hcache[key] = (prices, now)
    return prices

def _parse_feed_feedparser(url):
    d = feedparser.parse(url, agent=UA)
    out = []
    for e in d.entries[:20]:
        title = re.sub(r"<[^>]+>", "", html.unescape(getattr(e, "title", "") or "")).strip()
        if title:
            out.append(title)
    return out

def _parse_feed_manual(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=8, context=SSL_CTX) as r:
        raw = r.read()
        if r.info().get("Content-Encoding") == "gzip":
            import gzip
            raw = gzip.decompress(raw)
    root = ET.fromstring(raw)
    out = []
    for item in root.findall(".//item")[:20]:
        t = item.find("title")
        title = (t.text if t is not None else "") or ""
        title = re.sub(r"<[^>]+>", "", html.unescape(title)).strip()
        if title:
            out.append(title)
    return out

def get_news(sym, demo=False):
    key = sym
    now = time.time()
    with _clock:
        if key in _ncache and now - _ncache[key][1] < NTTL:
            return _ncache[key][0]
    if demo:
        articles = [{"title":h,"source":"Demo","age":"just now"} for h in DEMO_NEWS]
        with _clock: _ncache[key] = (articles, now)
        return articles
    articles = []
    for src, url in NEWS_FEEDS:
        try:
            titles = _parse_feed_feedparser(url) if HAS_FEEDPARSER else _parse_feed_manual(url)
        except Exception:
            try:
                titles = _parse_feed_manual(url)
            except Exception:
                titles = []
        for title in titles:
            articles.append({"title":title,"source":src,"age":"recent"})
    if not articles:
        articles = [{"title":h,"source":"Fallback","age":"cached"} for h in DEMO_NEWS]
    with _clock: _ncache[key] = (articles, now)
    return articles

# ── Technical indicators ─────────────────────────────────────────────────────

def sma(prices, n):
    if len(prices) < n: return []
    return [round(sum(prices[i:i+n])/n, 2) for i in range(len(prices)-n+1)]

def ema(prices, n):
    if len(prices) < n: return []
    k, result = 2/(n+1), [sum(prices[:n])/n]
    for p in prices[n:]:
        result.append(round(p*k + result[-1]*(1-k), 2))
    return result

def rsi(prices, n=14):
    if len(prices) < n+1: return None
    deltas = [prices[i+1]-prices[i] for i in range(len(prices)-1)]
    gains  = [max(d,0) for d in deltas]
    losses = [abs(min(d,0)) for d in deltas]
    avg_g  = sum(gains[:n])/n
    avg_l  = sum(losses[:n])/n
    for i in range(n, len(gains)):
        avg_g = (avg_g*(n-1)+gains[i])/n
        avg_l = (avg_l*(n-1)+losses[i])/n
    if avg_l == 0: return 100.0
    return round(100 - 100/(1+avg_g/avg_l), 1)

def macd(prices):
    e12 = ema(prices, 12)
    e26 = ema(prices, 26)
    if not e12 or not e26: return None, None
    diff = len(e12)-len(e26)
    line = [round(e12[i+diff]-e26[i],2) for i in range(len(e26))]
    sig  = ema(line, 9)
    if not line or not sig: return None, None
    return line[-1], sig[-1]

def bollinger(prices, n=20):
    if len(prices) < n: return None, None, None
    s   = prices[-n:]
    mid = sum(s)/n
    std = math.sqrt(sum((x-mid)**2 for x in s)/n)
    return round(mid+2*std,2), round(mid,2), round(mid-2*std,2)

# ════════════════════════════════════════════════════════════════════════════
# Persistence — watchlists, portfolio, alerts
# ════════════════════════════════════════════════════════════════════════════

def load_json(path, default):
    if path.exists():
        try:
            d = json.loads(path.read_text())
            if d: return d
        except: pass
    return default

def save_json(path, data):
    try: path.write_text(json.dumps(data, indent=2))
    except: pass

def load_watchlists():  return load_json(WL_FILE,   {k:list(v) for k,v in DEFAULT_WL.items()})
def save_watchlists(d): save_json(WL_FILE, d)
def load_portfolio():   return load_json(PORT_FILE,  {})
def save_portfolio(d):  save_json(PORT_FILE, d)

# ════════════════════════════════════════════════════════════════════════════
# ASCII chart + sparkline
# ════════════════════════════════════════════════════════════════════════════

def build_chart(prices, width, height, overlay_sma=None, overlay_ema=None):
    if not prices or width < 4 or height < 3:
        return ["No data"] + [""]*(height-1)
    mn, mx = min(prices), max(prices)
    rng = mx - mn or 1

    def resample(arr, w):
        if not arr: return []
        if len(arr) >= w:
            step = len(arr)/w
            return [arr[int(i*step)] for i in range(w)]
        stretched = []
        for i in range(w):
            idx = int(i*len(arr)/w)
            stretched.append(arr[min(idx,len(arr)-1)])
        return stretched

    sample = resample(prices, width)

    def p2r(p): return int((mx-p)/rng*(height-1))

    grid = [[" "]*width for _ in range(height)]
    prev = p2r(sample[0])
    for col, p in enumerate(sample):
        row = p2r(p)
        for r in range(min(prev,row), max(prev,row)+1):
            if 0 <= r < height: grid[r][col] = "|"
        if 0 <= row < height: grid[row][col] = "*"
        prev = row

    if overlay_sma:
        sma_s = resample(overlay_sma, width)
        for col, p in enumerate(sma_s):
            r = p2r(p)
            if 0 <= r < height and grid[r][col] == " ":
                grid[r][col] = "s"

    if overlay_ema:
        ema_s = resample(overlay_ema, width)
        for col, p in enumerate(ema_s):
            r = p2r(p)
            if 0 <= r < height and grid[r][col] == " ":
                grid[r][col] = "e"
=======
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
>>>>>>> b695b6188b147d4439f978c575a3e50d2769d66c

    return ["".join(row) for row in grid]

def build_sparkline(prices, width=12):
<<<<<<< HEAD
    if not prices or width < 2: return "-"*width
    mn, mx = min(prices), max(prices)
    rng = mx - mn or 1
    chars = "_.-:=xX#"
    step  = max(1, len(prices)//width)
    sample = [prices[i] for i in range(0,len(prices),step)][:width]
    while len(sample) < width: sample.append(sample[-1])
    return "".join(chars[min(int((p-mn)/rng*(len(chars)-1)), len(chars)-1)] for p in sample[:width])

# ════════════════════════════════════════════════════════════════════════════
# Formatting
# ════════════════════════════════════════════════════════════════════════════

def fp(p):
    if p is None: return "      -"
    return f"{p:>10,.2f}"

def fc(chg, pct):
    if chg is None: return "        -"
    s = "+" if chg >= 0 else ""
    return f"{s}{chg:>8.2f} ({s}{pct:.2f}%)"

def fv(v):
    if not v: return "-"
    if v >= 1e7: return f"{v/1e7:.2f}Cr"
    if v >= 1e5: return f"{v/1e5:.2f}L"
    return str(int(v))

def fcap(c):
    if not c: return "-"
    if c >= 1e12: return f"{c/1e12:.2f}T"
    if c >= 1e9:  return f"{c/1e9:.1f}B"
    if c >= 1e7:  return f"{c/1e7:.0f}Cr"
    return str(int(c))

def market_status():
    ist = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
    if ist.weekday() >= 5: return "CLOSED (Weekend)", False
    from datetime import time as dt
    t = ist.time()
    if dt(9,15) <= t <= dt(15,30): return "OPEN", True
    if t < dt(9,15):  return f"Pre-open  opens 09:15", False
    return "After-hours  closed 15:30", False

# ════════════════════════════════════════════════════════════════════════════
# Colours
# ════════════════════════════════════════════════════════════════════════════

CH = 1; CS = 2; CD = 3; CU = 4; CDN = 5; CF = 6
CT = 7; CSU = 8; CSD = 9; CL = 10; CO = 11; CAX = 12; CW = 13

def init_colors():
    curses.start_color(); curses.use_default_colors()
    curses.init_pair(CH,  curses.COLOR_BLACK,  curses.COLOR_WHITE)
    curses.init_pair(CS,  curses.COLOR_BLACK,  curses.COLOR_CYAN)
    curses.init_pair(CD,  curses.COLOR_WHITE,  -1)
    curses.init_pair(CU,  curses.COLOR_GREEN,  -1)
    curses.init_pair(CDN, curses.COLOR_RED,    -1)
    curses.init_pair(CF,  curses.COLOR_YELLOW, -1)
    curses.init_pair(CT,  curses.COLOR_CYAN,   -1)
    curses.init_pair(CSU, curses.COLOR_GREEN,  -1)
    curses.init_pair(CSD, curses.COLOR_RED,    -1)
    curses.init_pair(CL,  curses.COLOR_CYAN,   -1)
    curses.init_pair(CO,  curses.COLOR_GREEN,  curses.COLOR_BLACK)
    curses.init_pair(CAX, curses.COLOR_YELLOW, -1)
    curses.init_pair(CW,  curses.COLOR_YELLOW, -1)

def pc(pct):
    if pct is None: return CF
    return CU if pct > 0 else CDN if pct < 0 else CF

# ════════════════════════════════════════════════════════════════════════════
# Curses helpers
# ════════════════════════════════════════════════════════════════════════════

def ss(win, y, x, text, attr=0):
    h, w = win.getmaxyx()
    if y < 0 or y >= h or x < 0 or x >= w-1: return
    try: win.addstr(y, x, str(text)[:w-x-1], attr)
    except curses.error: pass

def hl(win, y, x, n, ch="-"):
    h, w = win.getmaxyx()
    if y < 0 or y >= h: return
    n = min(n, w-x-1)
    if n > 0:
        try: win.hline(y, x, ord(ch), n)
        except curses.error: pass

def prompt(stdscr, msg):
    h, w = stdscr.getmaxyx()
    curses.curs_set(1); curses.echo()
    stdscr.addstr(h-1, 0, " "*(w-1))
    stdscr.addstr(h-1, 0, msg[:w-1], curses.A_BOLD)
    stdscr.refresh()
    stdscr.timeout(-1)
    try:
        buf = stdscr.getstr(h-1, len(msg), 50)
    finally:
        stdscr.timeout(300)
    curses.noecho(); curses.curs_set(0)
    return buf.decode("utf-8","ignore").strip().upper()

# ════════════════════════════════════════════════════════════════════════════
# ENTRY SCREEN — ASCII art + main menu
# ════════════════════════════════════════════════════════════════════════════

LOGO = [
    r" ██████╗  █████╗ ██╗      █████╗ ██╗",
    r" ██╔══██╗██╔══██╗██║     ██╔══██╗██║",
    r" ██║  ██║███████║██║     ███████║██║",
    r" ██║  ██║██╔══██║██║     ██╔══██║██║",
    r" ██████╔╝██║  ██║███████╗██║  ██║███████╗",
    r" ╚═════╝ ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝╚══════╝",
]

MENU_ITEMS = [
    ("W", "Watchlists",  "Track and follow stocks"),
    ("P", "Portfolio",   "Holdings, P&L, allocation"),
    ("N", "Market News", "Latest Indian market news"),
    ("Q", "Quit",        "Exit Dalal"),
]

def draw_entry(win, selected, demo):
    win.erase()
    h, w = win.getmaxyx()
    logo_w = max(len(l) for l in LOGO)
    lx     = max(0, w//2 - logo_w//2)

    row = max(1, h//2 - len(LOGO) - len(MENU_ITEMS)//2 - 3)
    for line in LOGO:
        ss(win, row, lx, line, curses.color_pair(CT) | curses.A_BOLD)
        row += 1

    tag = "Stocks, right in your terminal. |  NSE and BSE"
    if demo: tag += "  [DEMO]"
    ss(win, row, max(0, w//2 - len(tag)//2), tag, curses.color_pair(CD) | curses.A_DIM)
    row += 1

    status, is_open = market_status()
    attr = curses.color_pair(CU) | curses.A_BOLD if is_open else curses.color_pair(CF)
    ss(win, row, max(0, w//2 - len(status)//2), status, attr)
    row += 2

    hl(win, row, max(0, w//2 - 22), 44)
    row += 1

    for i, (key, label, desc) in enumerate(MENU_ITEMS):
        is_sel = (i == selected)
        mx     = max(0, w//2 - 20)
        if is_sel:
            ss(win, row, mx,    f"  [{key}] {label:<18} {desc}", curses.color_pair(CS) | curses.A_BOLD)
        else:
            ss(win, row, mx,    f"  [{key}] ", curses.color_pair(CL))
            ss(win, row, mx+6,  f"{label:<18} ", curses.color_pair(CD) | curses.A_BOLD)
            ss(win, row, mx+25, desc, curses.color_pair(CD) | curses.A_DIM)
        row += 1

    hl(win, row, max(0, w//2 - 22), 44)
    row += 1
    hint = "UP/DOWN or key letter to select   ENTER to open"
    ss(win, row, max(0, w//2 - len(hint)//2), hint, curses.color_pair(CD) | curses.A_DIM)

# ════════════════════════════════════════════════════════════════════════════
# SHARED header
# ════════════════════════════════════════════════════════════════════════════

def draw_header(win, title, demo):
    h, w = win.getmaxyx()
    win.bkgd(ord(" "), curses.color_pair(CH) | curses.A_BOLD)
    win.erase()
    now    = datetime.now().strftime("%H:%M:%S")
    status, is_open = market_status()
    right  = f"{'OPEN' if is_open else 'CLOSED'}  {now}"
    demo_s = "  [DEMO]" if demo else ""
    ss(win, 0, 1, f"DALAL  /  {title}{demo_s}", curses.color_pair(CH) | curses.A_BOLD)
    ss(win, 0, max(1, w-len(right)-2), right, curses.color_pair(CH))

def draw_controls(win, ctrl):
    h, w = win.getmaxyx()
    win.erase(); hl(win, 0, 0, w-1)
    ss(win, 1, 1, ctrl, curses.color_pair(CD))

# ════════════════════════════════════════════════════════════════════════════
# WATCHLIST view
# ════════════════════════════════════════════════════════════════════════════

def draw_tabbar(win, wl, current):
    win.erase(); h, w = win.getmaxyx(); x = 1
    for i, name in enumerate(wl.keys()):
        tag  = f"[{i+1}]{name}"
        attr = curses.A_BOLD | curses.color_pair(CH) if name==current else curses.color_pair(CD)|curses.A_DIM
        if x+len(tag)+2 >= w: ss(win, 0, x, "...", curses.color_pair(CD)); break
        ss(win, 0, x, tag, attr); x += len(tag)+3

def draw_watchlist(win, syms, quotes, sel, scroll):
    win.erase(); h, w = win.getmaxyx()
    SW=14; SN=20; SP=12; SC=20; SV=9
    hdr = f"  {'Symbol':<{SW}} {'Name':<{SN}} {'Price':>{SP}} {'Change':>{SC}} {'Vol':>{SV}}  {'7D':^14}"
    ss(win, 0, 0, hdr, curses.color_pair(CH)|curses.A_BOLD)
    hl(win, 1, 0, w-1)
    vis = h-2
    if sel < scroll: scroll = sel
    elif sel >= scroll+vis: scroll = sel-vis+1
    for i in range(vis):
        idx = i+scroll
        if idx >= len(syms): break
        row=i+2; sym=syms[idx]; q=quotes.get(sym); is_sel=(idx==sel)
        
        # UI LOCKUP FIX: If stock data is missing/loading, still draw the row cleanly so it remains selectable & deletable
        if q is None:
            ind  = ">" if is_sel else " "
            syms_ = sym.replace(".NS","").replace(".BO","")[:SW]
            ba   = curses.color_pair(CS)|curses.A_BOLD if is_sel else curses.color_pair(CD)
            line = f"{ind} {syms_:<{SW}} {'loading...':<{SN}}"
            ss(win, row, 0, line, ba)
            continue
            
        pct  = q.get("pct",0); chg = q.get("change",0)
        name = (q.get("name") or sym)[:SN]
        syms_ = sym.replace(".NS","").replace(".BO","")[:SW]
        spark = build_sparkline(quotes.get(f"_h_{sym}",[]), 14)
        col   = pc(pct)
        ind   = ">" if is_sel else " "
        line  = f"{ind} {syms_:<{SW}} {name:<{SN}} {fp(q.get('price')):>{SP}} {'':>{SC}} {fv(q.get('volume')):>{SV}}  {'':^14}"
        ba    = curses.color_pair(CS)|curses.A_BOLD if is_sel else curses.color_pair(CD)
        ss(win, row, 0, line, ba)
        if not is_sel:
            px = 2+SW+1+SN+1
            ss(win, row, px, f"{fp(q.get('price')):>{SP}}", curses.color_pair(col)|curses.A_BOLD)
            cx = px+SP+1
            ss(win, row, cx, f"{fc(chg,pct):>{SC}}", curses.color_pair(col))
            spx = cx+SC+1+SV+2
            ss(win, row, spx, spark, curses.color_pair(CSU if pct>=0 else CSD))
    if not syms:
        ss(win, 3, 2, "Empty watchlist. Press 'a' to add a stock.", curses.color_pair(CD))
    return scroll

# ════════════════════════════════════════════════════════════════════════════
# CHART / DETAIL view
# ════════════════════════════════════════════════════════════════════════════

def draw_chart(win, sym, q, prices, tf_key, show_overlay):
    win.erase(); h, w = win.getmaxyx()
    if not prices:
        ss(win, h//2, w//2-10, "No price data available.", curses.color_pair(CD))
        return
    q = q or {}
    name   = q.get("name", sym); pct = q.get("pct",0); chg = q.get("change",0)
    exch   = q.get("exchange","NSE"); tf_lbl = TIMEFRAMES[tf_key]["label"]
    sym_s  = sym.replace(".NS","").replace(".BO","")
    col    = pc(pct); row = 0

    ss(win, row, 1, f"{sym_s}  {name}", curses.color_pair(CT)|curses.A_BOLD)
    ss(win, row, w-len(exch)-3, f"[{exch}]", curses.color_pair(CL)); row += 1
    price_s = f"INR {fp(q.get('price')).strip()}"
    ss(win, row, 1, price_s, curses.color_pair(col)|curses.A_BOLD)
    ss(win, row, 2+len(price_s), f"  {fc(chg,pct)}", curses.color_pair(col))
    ss(win, row, w-len(tf_lbl)-3, f"[{tf_lbl}]", curses.color_pair(CL)|curses.A_BOLD)
    row += 1

    ov_hint = f"  [o] overlay: {'SMA+EMA ON' if show_overlay else 'OFF'}"
    ss(win, row, 1, ov_hint, curses.color_pair(CD)|curses.A_DIM); row += 1
    hl(win, row, 0, w-1); row += 1

    YAXIS = 12; cw = w-YAXIS-3; ch = max(5, h-row-9)
    sma20 = sma(prices, 20) if show_overlay and len(prices)>=20 else None
    ema9  = ema(prices,  9) if show_overlay and len(prices)>= 9 else None

    chart = build_chart(prices, cw, ch, sma20, ema9)
    mn, mx = min(prices), max(prices); rng = mx-mn or 1
    for ci, line in enumerate(chart):
        r = row+ci
        if r >= h-8: break
        if ci==0:         lbl = f"{mx:>9,.1f} |"
        elif ci==ch//2:   lbl = f"{mn+rng/2:>9,.1f} |"
        elif ci==ch-1:    lbl = f"{mn:>9,.1f} |"
        else:             lbl = " "*10+"|"
        ss(win, r, 0, lbl, curses.color_pair(CAX))
        for xi, ch_ in enumerate(line):
            cx = YAXIS+1+xi
            if cx >= w-1: break
            if ch_ in ("s",): a = curses.color_pair(CF)
            elif ch_ in ("e",): a = curses.color_pair(CW)
            elif ch_ in ("|","*"): a = curses.color_pair(col)
            else: a = curses.color_pair(CD)|curses.A_DIM
            try: win.addch(r, cx, ch_, a)
            except curses.error: pass

    xrow = row+ch
    if xrow < h-8:
        ss(win, xrow, YAXIS, "+"+"-"*min(cw, w-YAXIS-2), curses.color_pair(CAX))
        xrow += 1
        ss(win, xrow, YAXIS+1, "start", curses.color_pair(CAX))
        mid_s = "mid"
        ss(win, xrow, YAXIS+cw//2-1, mid_s, curses.color_pair(CAX))
        ss(win, xrow, YAXIS+cw-3, "now", curses.color_pair(CAX))
        xrow += 1
        if show_overlay:
            ss(win, xrow, YAXIS+1, "* price  s SMA-20  e EMA-9", curses.color_pair(CD)|curses.A_DIM)
        xrow += 1

    if xrow < h-5:
        hl(win, xrow, 0, w-1); xrow += 1
        rsi_v  = rsi(prices)
        macd_l, macd_s = macd(prices)
        bb_u, bb_m, bb_l_ = bollinger(prices)
        rsi_s  = f"RSI {rsi_v}" if rsi_v else "RSI -"
        macd_s2= f"MACD {macd_l:+.2f} / sig {macd_s:+.2f}" if macd_l else "MACD -"
        bb_s   = f"BB  {bb_l_:.0f} / {bb_m:.0f} / {bb_u:.0f}" if bb_u else "BB -"
        rsi_c  = CDN if rsi_v and rsi_v>70 else CU if rsi_v and rsi_v<30 else CD
        ss(win, xrow, 1, f"{rsi_s:<16}", curses.color_pair(rsi_c)|curses.A_BOLD)
        ss(win, xrow, 18, f"{macd_s2:<32}", curses.color_pair(CD))
        ss(win, xrow, 51, bb_s, curses.color_pair(CD))
        xrow += 1

    if xrow < h-3:
        hl(win, xrow, 0, w-1); xrow += 1
        stats = [
            ("Day Hi",   f"INR {q.get('high',0):,.2f}" if q.get('high') else "-"),
            ("Day Lo",   f"INR {q.get('low',0):,.2f}"  if q.get('low')  else "-"),
            ("Volume",   fv(q.get("volume"))),
            ("Mkt Cap",  fcap(q.get("mktcap"))),
            ("P/E",      f"{q.get('pe'):.1f}" if q.get("pe") else "-"),
            ("EPS",      f"{q.get('eps'):.2f}" if q.get("eps") else "-"),
            ("52W Hi",   f"INR {q.get('52w_high',0):,.2f}" if q.get('52w_high') else "-"),
            ("52W Lo",   f"INR {q.get('52w_low',0):,.2f}"  if q.get('52w_low')  else "-"),
            ("Dividend", f"INR {q.get('dividend'):.1f}/yr" if q.get("dividend") else "-"),
            ("Earnings", str(q.get("earnings_date","—"))[:12]),
            ("Sector",   (q.get("sector") or "-")[:16]),
            ("Industry", (q.get("industry") or "-")[:16]),
        ]
        cw2 = max(20, (w-2)//4)
        for si, (lbl, val) in enumerate(stats):
            sx = 1+(si%4)*cw2; sy = xrow+si//4
            if sy >= h-1: break
            ss(win, sy, sx, f"{lbl}: ", curses.color_pair(CL))
            ss(win, sy, sx+len(lbl)+2, val, curses.color_pair(CD)|curses.A_BOLD)

# ════════════════════════════════════════════════════════════════════════════
# PORTFOLIO view
# ════════════════════════════════════════════════════════════════════════════

def draw_portfolio(win, portfolio, quotes, sel, scroll):
    win.erase(); h, w = win.getmaxyx()
    syms = list(portfolio.keys())
    total_invested = sum(portfolio[s]["qty"]*portfolio[s]["avg"] for s in syms)
    total_value    = sum(portfolio[s]["qty"]*(quotes.get(s,{}).get("price") or portfolio[s]["avg"]) for s in syms)
    total_pnl      = total_value - total_invested
    total_pct      = (total_pnl/total_invested*100) if total_invested else 0

    pnl_c = CU if total_pnl >= 0 else CDN
    sign  = "+" if total_pnl >= 0 else ""
    ss(win, 0, 1, f"Portfolio Value: INR {total_value:>14,.2f}", curses.color_pair(CT)|curses.A_BOLD)
    pnl_s = f"P&L: {sign}INR {total_pnl:,.2f} ({sign}{total_pct:.2f}%)"
    ss(win, 0, w-len(pnl_s)-2, pnl_s, curses.color_pair(pnl_c)|curses.A_BOLD)
    hl(win, 1, 0, w-1)

    hdr = f"  {'Symbol':<14} {'Qty':>6} {'Avg Cost':>12} {'CMP':>12} {'Value':>14} {'P&L':>14} {'%':>8}"
    ss(win, 2, 0, hdr, curses.color_pair(CH)|curses.A_BOLD)
    hl(win, 3, 0, w-1)

    vis = h-5
    if sel < scroll: scroll = sel
    elif sel >= scroll+vis: scroll = sel-vis+1

    for i in range(vis):
        idx = i+scroll
        if idx >= len(syms): break
        row = i+4; s = syms[idx]; pos = portfolio[s]
        qty  = pos["qty"]; avg = pos["avg"]
        q    = quotes.get(s,{})
        cmp  = q.get("price") or avg
        val  = qty*cmp; cost = qty*avg
        pnl  = val-cost; ppct = (pnl/cost*100) if cost else 0
        c    = pc(ppct); is_sel = (idx==sel)
        sym_s = s.replace(".NS","").replace(".BO","")[:14]
        sign  = "+" if pnl >= 0 else ""
        line  = (f"{'>' if is_sel else ' '} {sym_s:<14} {qty:>6,.0f} {avg:>12,.2f} "
                 f"{cmp:>12,.2f} {val:>14,.2f} {sign}{pnl:>13,.2f} {sign}{ppct:>7.2f}%")
        ba = curses.color_pair(CS)|curses.A_BOLD if is_sel else curses.color_pair(CD)
        ss(win, row, 0, line, ba)
        if not is_sel:
            pnl_x = 2+14+1+6+1+12+1+12+1+14+1
            ss(win, row, pnl_x, f"{sign}{pnl:>13,.2f} {sign}{ppct:>7.2f}%", curses.color_pair(c)|curses.A_BOLD)

    if not syms:
        ss(win, 5, 2, "Portfolio empty. Press 'a' to add a position.", curses.color_pair(CD))
        ss(win, 6, 2, "Format: INFY.NS  qty  avg_price", curses.color_pair(CD)|curses.A_DIM)
    return scroll

# ════════════════════════════════════════════════════════════════════════════
# NEWS view
# ════════════════════════════════════════════════════════════════════════════

def draw_news(win, articles, sel, scroll):
    win.erase(); h, w = win.getmaxyx()
    ss(win, 0, 1, f"Market News  ({len(articles)} articles)", curses.color_pair(CT)|curses.A_BOLD)
    hl(win, 1, 0, w-1)
    vis = h-2
    if sel < scroll: scroll = sel
    elif sel >= scroll+vis: scroll = sel-vis+1
    for i in range(vis):
        idx = i+scroll
        if idx >= len(articles): break
        row = i+2; a = articles[idx]; is_sel = (idx==sel)
        ind  = ">" if is_sel else " "
        src  = a.get("source","")[:16]
        title= a.get("title","")
        line = f"{ind} [{src:<16}]  {title}"
        attr = curses.color_pair(CS)|curses.A_BOLD if is_sel else curses.color_pair(CD)
        ss(win, row, 0, line, attr)
    if not articles:
        ss(win, 3, 2, "No news loaded. Press r to fetch.", curses.color_pair(CD))
    return scroll

# ════════════════════════════════════════════════════════════════════════════
# MAIN LOOP
# ════════════════════════════════════════════════════════════════════════════

def main(stdscr, demo):
    curses.curs_set(0); stdscr.timeout(300); init_colors()

    watchlists  = load_watchlists()
    portfolio   = load_portfolio()
    quotes      = {}
    fetch_set   = set()
    flock       = threading.Lock()
    news_cache  = []

    section     = "menu"
    menu_sel    = 0
    wl_name     = list(watchlists.keys())[0]
    wl_sel      = wl_scroll = 0
    port_sel    = port_scroll = 0
    news_sel    = news_scroll = 0
    chart_sym   = None
    chart_tf    = DEFAULT_TF
    show_overlay= False
    last_refresh= 0.0
    RINT        = 60

    def fetch_sym(sym):
        with flock:
            if sym in fetch_set: return
            fetch_set.add(sym)
        q = get_quote(sym, demo)
        h = get_history(sym, "2", demo)
        with _clock:
            if q: quotes[sym] = q
            quotes[f"_h_{sym}"] = h
        with flock: fetch_set.discard(sym)

    def refresh_section():
        nonlocal last_refresh, news_cache
        syms = set()
        syms.update(watchlists.get(wl_name,[]))
        syms.update(portfolio.keys())
        for s in syms:
            threading.Thread(target=fetch_sym, args=(s,), daemon=True).start()
        if section == "news" and not news_cache:
            def _news():
                nonlocal news_cache
                news_cache = get_news("MARKET", demo)
            threading.Thread(target=_news, daemon=True).start()
        last_refresh = time.time()

    refresh_section()

    while True:
        h, w = stdscr.getmaxyx()
        TB=1; CT_H=2

        if section == "menu":
            stdscr.erase()
            draw_entry(stdscr, menu_sel, demo)
            stdscr.noutrefresh(); curses.doupdate()
        else:
            BH = max(4, h-TB-CT_H)
            top_w = curses.newwin(TB,  w, 0,       0)
            bod_w = curses.newwin(BH,  w, TB,       0)
            ctl_w = curses.newwin(CT_H,w, TB+BH,    0)

            if section == "watchlist":
                draw_header(top_w, f"Watchlists / {wl_name}", demo)
                if chart_sym:
                    q      = quotes.get(chart_sym)
                    prices = get_history(chart_sym, chart_tf, demo)
                    draw_chart(bod_w, chart_sym, q, prices, chart_tf, show_overlay)
                    draw_controls(ctl_w, "b/ESC:back  1-5:timeframe  o:overlay  r:refresh  q:quit")
                else:
                    draw_tabbar(top_w, watchlists, wl_name)
                    wl_scroll = draw_watchlist(bod_w, watchlists.get(wl_name,[]),
                                               quotes, wl_sel, wl_scroll)
                    draw_controls(ctl_w, "UP/DOWN:nav  ENTER:chart  a:add  d:del  n:new list  TAB:switch  r:refresh  b:menu  q:quit")

            elif section == "portfolio":
                draw_header(top_w, "Portfolio", demo)
                port_scroll = draw_portfolio(bod_w, portfolio, quotes, port_sel, port_scroll)
                draw_controls(ctl_w, "UP/DOWN:nav  a:add position  d:delete  r:refresh  b:menu  q:quit")

            elif section == "news":
                draw_header(top_w, "Market News", demo)
                if not news_cache:
                    ss(bod_w, 2, 2, "Fetching news...", curses.color_pair(CF)|curses.A_BOLD)
                else:
                    news_scroll = draw_news(bod_w, news_cache, news_sel, news_scroll)
                draw_controls(ctl_w, "UP/DOWN:nav  r:refresh news  b:menu  q:quit")

            top_w.noutrefresh(); bod_w.noutrefresh(); ctl_w.noutrefresh()
            curses.doupdate()

        if time.time()-last_refresh >= RINT:
            refresh_section()

        key = stdscr.getch()
        if key == -1: continue

        if key in (ord("q"), ord("Q")):
            break
        if key in (ord("r"), ord("R")):
            with _clock: _qcache.clear(); _hcache.clear()
            if section == "news": news_cache = []
            refresh_section()
            if chart_sym:
                threading.Thread(target=fetch_sym, args=(chart_sym,), daemon=True).start()

        elif section == "menu":
            if key == curses.KEY_UP:   menu_sel = (menu_sel-1) % len(MENU_ITEMS)
            elif key == curses.KEY_DOWN: menu_sel = (menu_sel+1) % len(MENU_ITEMS)
            elif key in (curses.KEY_ENTER, ord("\n"), ord("\r")):
                dest = MENU_ITEMS[menu_sel][0]
                if dest == "W": section = "watchlist"; refresh_section()
                elif dest == "P": section = "portfolio"; refresh_section()
                elif dest == "N":
                    section = "news"
                    if not news_cache:
                        def _n():
                            nonlocal news_cache
                            news_cache = get_news("MARKET", demo)
                        threading.Thread(target=_n, daemon=True).start()
                elif dest == "Q": break
            for k, label, _ in MENU_ITEMS:
                if key == ord(k) or key == ord(k.lower()):
                    if k == "W": section = "watchlist"; refresh_section()
                    elif k == "P": section = "portfolio"; refresh_section()
                    elif k == "N":
                        section = "news"
                        if not news_cache:
                            def _n2():
                                nonlocal news_cache
                                news_cache = get_news("MARKET", demo)
                            threading.Thread(target=_n2, daemon=True).start()
                    elif k == "Q": break

        elif section == "watchlist":
            if chart_sym:
                if key in (ord("b"), 27): chart_sym = None
                elif key in (ord("o"), ord("O")): show_overlay = not show_overlay
                else:
                    for k in TIMEFRAMES:
                        if key == ord(k): chart_tf = k; break
            else:
                syms = watchlists.get(wl_name, [])
                if key == curses.KEY_UP:   wl_sel = max(0, wl_sel-1)
                elif key == curses.KEY_DOWN: wl_sel = min(len(syms)-1, wl_sel+1) if syms else 0
                elif key in (curses.KEY_ENTER, ord("\n"), ord("\r")):
                    if syms and wl_sel < len(syms):
                        chart_sym = syms[wl_sel]; chart_tf = DEFAULT_TF; show_overlay = False
                        threading.Thread(target=fetch_sym, args=(chart_sym,), daemon=True).start()
                elif key == ord("\t"):
                    names = list(watchlists.keys())
                    wl_name = names[(names.index(wl_name)+1) % len(names)]
                    wl_sel = wl_scroll = 0; refresh_section()
                elif key in (ord("b"), 27): section = "menu"; chart_sym = None
                elif key in (ord("a"), ord("A")):
                    sym = prompt(stdscr, "Add symbol (e.g. INFY.NS): ")
                    if sym:
                        if "." not in sym: sym += ".NS"
                        if sym not in watchlists[wl_name]:
                            watchlists[wl_name].append(sym); save_watchlists(watchlists)
                            threading.Thread(target=fetch_sym, args=(sym,), daemon=True).start()
                elif key in (ord("d"), ord("D")):
                    if syms and wl_sel < len(syms):
                        watchlists[wl_name].pop(wl_sel); save_watchlists(watchlists)
                        wl_sel = max(0, wl_sel-1)
                elif key in (ord("n"), ord("N")):
                    name = prompt(stdscr, "New watchlist name: ")
                    if name and name not in watchlists:
                        watchlists[name] = []; save_watchlists(watchlists)
                        wl_name = name; wl_sel = wl_scroll = 0
                else:
                    for i, nm in enumerate(list(watchlists.keys())[:9], 1):
                        if key == ord(str(i)): wl_name = nm; wl_sel = wl_scroll = 0; refresh_section(); break

        elif section == "portfolio":
            syms = list(portfolio.keys())
            if key == curses.KEY_UP:   port_sel = max(0, port_sel-1)
            elif key == curses.KEY_DOWN: port_sel = min(len(syms)-1, port_sel+1) if syms else 0
            elif key in (ord("b"), 27): section = "menu"
            elif key in (ord("a"), ord("A")):
                raw = prompt(stdscr, "Add position (SYM QTY AVG_PRICE): ")
                parts = raw.split()
                if len(parts) == 3:
                    sym = parts[0]
                    if "." not in sym: sym += ".NS"
                    try:
                        qty = float(parts[1]); avg = float(parts[2])
                        portfolio[sym] = {"qty":qty,"avg":avg}
                        save_portfolio(portfolio)
                        threading.Thread(target=fetch_sym, args=(sym,), daemon=True).start()
                    except: pass
            elif key in (ord("d"), ord("D")):
                if syms and port_sel < len(syms):
                    del portfolio[syms[port_sel]]; save_portfolio(portfolio)
                    port_sel = max(0, port_sel-1)

        elif section == "news":
            if key == curses.KEY_UP:   news_sel = max(0, news_sel-1)
            elif key == curses.KEY_DOWN: news_sel = min(len(news_cache)-1, news_sel+1) if news_cache else 0
            elif key in (ord("b"), 27): section = "menu"

# ════════════════════════════════════════════════════════════════════════════
# Entry point
# ════════════════════════════════════════════════════════════════════════════

def run():
    parser = argparse.ArgumentParser(description="DALAL - Indian Stock Market Terminal")
    parser.add_argument("--demo","-d", action="store_true", help="Demo mode, no internet needed")
    args = parser.parse_args()
    if not args.demo and not HAS_YF:
        print("yfinance not installed.  pip install yfinance")
        print("Or run demo:             python3 dalal.py --demo")
        sys.exit(1)

    import logging
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)

    original_stdout = sys.stdout
    original_stderr = sys.stderr
    
    class DummyStream:
        def write(self, x): pass
        def flush(self): pass

    sys.stdout = DummyStream()
    sys.stderr = DummyStream()

=======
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

>>>>>>> b695b6188b147d4439f978c575a3e50d2769d66c
    try:
        curses.wrapper(main, args.demo)
    except KeyboardInterrupt:
        pass
<<<<<<< HEAD
    finally:
        sys.stdout = original_stdout
        sys.stderr = original_stderr
        
    print("Goodbye.")

if __name__ == "__main__":
    run()
=======
    print("Goodbye.")

if __name__ == "__main__":
    run()
>>>>>>> b695b6188b147d4439f978c575a3e50d2769d66c
