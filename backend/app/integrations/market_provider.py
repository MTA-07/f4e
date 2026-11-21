"""
Piyasa Veri Sağlayıcıları (Polimorfizm ve Adaptör Deseni).
Ön Rapor Bölüm 8'deki PiyasaVeriSaglayici soyut sınıfı ve alt sınıfları
(YFinanceSaglayici, CoinGeckoSaglayici).
Yahoo Finance v8 Chart JSON API ve CoinGecko üzerinden gerçek zamanlı fiyat,
endeks (BIST 100, BIST 30), döviz, Gram Altın ve gerçek geçmiş fiyat grafiği çeker.
"""
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
import math
import httpx


# Yalnızca internet bağlantısı tamamen kesik olduğunda devreye giren yedek referans tablo
FALLBACK_QUOTES: Dict[str, Tuple[float, float]] = {
    "THYAO.IS": (312.75, 2.64),
    "ASELS.IS": (58.30, 4.20),
    "SASA.IS": (42.18, 3.85),
    "AKBNK.IS": (61.40, 3.10),
    "TUPRS.IS": (168.90, 2.22),
    "YKBNK.IS": (29.84, 2.05),
    "BIMAS.IS": (512.00, -2.90),
    "EREGL.IS": (48.12, -2.41),
    "PGSUS.IS": (221.50, -1.95),
    "KCHOL.IS": (189.30, -1.62),
    "ARCLK.IS": (146.80, -1.30),
    "FROTO.IS": (1012.00, -1.04),
    "GARAN.IS": (118.50, 1.45),
    "SISE.IS": (44.60, -0.75),
    "AAPL": (228.40, 1.85),
    "NVDA": (138.60, 3.40),
    "MSFT": (425.10, 0.92),
    "AMZN": (192.30, 1.15),
    "TSLA": (248.50, -2.10),
    "META": (582.00, 1.60),
    "GOOGL": (176.40, -0.45),
    "JPM": (224.80, 1.20),
    "V": (288.90, 0.65),
    "KO": (68.40, -0.35),
    "DIS": (96.20, -1.10),
    "BTC": (67850.00, 2.80),
    "ETH": (2640.00, 1.95),
    "SOL": (158.20, 4.50),
    "AVAX": (28.40, -1.40),
    "GAU": (3020.40, 0.45),
    "USDTRY": (34.21, -0.08),
    "EURTRY": (37.18, 0.12),
    "XU100.IS": (10845.32, 1.12),
    "XU030.IS": (11902.18, 1.34),
    "TRY": (1.00, 0.00),
    "USD": (1.00, 0.00),
}

HTTP_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
}

TROY_OUNCE_GRAMS = 31.1034768


def map_to_yahoo_symbol(symbol: str) -> str:
    """Uygulama içi sembolü Yahoo Finance sembolüne dönüştürür."""
    sym = symbol.upper().strip()
    mapping = {
        "USDTRY": "USDTRY=X",
        "EURTRY": "EURTRY=X",
        "BTC": "BTC-USD",
        "ETH": "ETH-USD",
        "SOL": "SOL-USD",
        "AVAX": "AVAX-USD",
        "GAU": "GC=F",  # Ons altın (USD); Gram altın için USDTRY ile çarpılıp 31.1035'e bölünür
    }
    return mapping.get(sym, sym)


def fetch_yahoo_chart(yahoo_symbol: str, range_str: str = "5d", interval: str = "1d") -> Optional[Dict[str, Any]]:
    """Yahoo Finance v8 chart API'sinden canlı fiyat ve mum verisini çeker."""
    urls = [
        f"https://query1.finance.yahoo.com/v8/finance/chart/{yahoo_symbol}?range={range_str}&interval={interval}",
        f"https://query2.finance.yahoo.com/v8/finance/chart/{yahoo_symbol}?range={range_str}&interval={interval}",
    ]
    for url in urls:
        try:
            with httpx.Client(timeout=4.0, headers=HTTP_HEADERS, follow_redirects=True) as client:
                resp = client.get(url)
                if resp.status_code == 200:
                    data = resp.json()
                    result = data.get("chart", {}).get("result")
                    if result and len(result) > 0:
                        return result[0]
        except Exception:
            continue
    return None


def parse_yahoo_quote(chart_result: Dict[str, Any]) -> Optional[Tuple[float, float]]:
    """Yahoo chart sonucundan (guncel_fiyat, gunluk_degisim_yuzdesi) çıkarır."""
    if not chart_result:
        return None
    meta = chart_result.get("meta", {})
    price = meta.get("regularMarketPrice")
    prev = meta.get("chartPreviousClose") or meta.get("previousClose")

    # Kapanış dizisinden son iki geçerli fiyatı kontrol et
    quotes = chart_result.get("indicators", {}).get("quote", [])
    closes = [c for c in (quotes[0].get("close", []) if quotes else []) if c is not None]
    if price is None and closes:
        price = closes[-1]
    if len(closes) >= 2:
        prev = closes[-2]

    if price is None or price <= 0 or math.isnan(float(price)):
        return None
    price_f = float(price)
    prev_f = float(prev) if (prev is not None and float(prev) > 0) else price_f
    change_pct = ((price_f - prev_f) / prev_f * 100.0) if prev_f > 0 else 0.0
    return (round(price_f, 2), round(change_pct, 2))


class PiyasaVeriSaglayici(ABC):
    """Piyasa fiyat ve geçmiş verisi sağlayan soyut temel sınıf (Polimorfizm)."""

    @abstractmethod
    def fiyat_getir(self, symbol: str) -> Optional[Tuple[float, float]]:
        """(son_fiyat, gunluk_degisim_yuzdesi) döndürür."""
        raise NotImplementedError

    @abstractmethod
    def fiyat_serisi_getir(self, symbol: str, period: str = "1M") -> List[Dict[str, Any]]:
        """Grafik gösterimi için [{step, price}, ...] listesi döndürür."""
        raise NotImplementedError


class YFinanceSaglayici(PiyasaVeriSaglayici):
    """Yahoo Finance canlı JSON API üzerinden BIST, ABD borsaları, altın ve döviz fiyatlarını çeken sağlayıcı."""

    def fiyat_getir(self, symbol: str) -> Optional[Tuple[float, float]]:
        sym = symbol.upper().strip()
        if sym in ("TRY", "USD"):
            return (1.0, 0.0)

        # Gram Altın (GAU) = (Ons Altın USD * USD/TRY) / 31.1034768
        if sym == "GAU":
            ons_res = fetch_yahoo_chart("GC=F", range_str="5d", interval="1d")
            usd_res = fetch_yahoo_chart("USDTRY=X", range_str="5d", interval="1d")
            ons_q = parse_yahoo_quote(ons_res) if ons_res else None
            usd_q = parse_yahoo_quote(usd_res) if usd_res else None
            if ons_q and usd_q:
                gram_try = (ons_q[0] * usd_q[0]) / TROY_OUNCE_GRAMS
                gram_chg = ons_q[1] + usd_q[1]
                return (round(gram_try, 2), round(gram_chg, 2))
            return FALLBACK_QUOTES.get("GAU")

        yf_sym = map_to_yahoo_symbol(sym)
        chart_res = fetch_yahoo_chart(yf_sym, range_str="5d", interval="1d")
        parsed = parse_yahoo_quote(chart_res) if chart_res else None
        if parsed:
            return parsed
        return FALLBACK_QUOTES.get(sym)

    def fiyat_serisi_getir(self, symbol: str, period: str = "1M") -> List[Dict[str, Any]]:
        sym = symbol.upper().strip()
        period_map = {
            "1D": ("5d", "1h"),
            "1W": ("5d", "1d"),
            "1M": ("1mo", "1d"),
            "3M": ("3mo", "1d"),
            "1Y": ("1y", "1wk"),
            "5Y": ("5y", "1mo"),
        }
        r_str, i_str = period_map.get(period.upper(), ("1mo", "1d"))

        yf_sym = map_to_yahoo_symbol(sym)
        chart_res = fetch_yahoo_chart(yf_sym, range_str=r_str, interval=i_str)
        if chart_res:
            timestamps = chart_res.get("timestamp", [])
            quotes = chart_res.get("indicators", {}).get("quote", [])
            closes = quotes[0].get("close", []) if quotes else []

            # Gram altın için USDTRY çarpanı
            multiplier = 1.0
            if sym == "GAU":
                usd_q = self.fiyat_getir("USDTRY")
                usd_rate = usd_q[0] if usd_q else 34.21
                multiplier = usd_rate / TROY_OUNCE_GRAMS

            series: List[Dict[str, Any]] = []
            for ts, close_val in zip(timestamps, closes):
                if close_val is None or math.isnan(float(close_val)):
                    continue
                dt = datetime.fromtimestamp(ts)
                label = dt.strftime("%H:%M") if period.upper() == "1D" else dt.strftime("%d.%m")
                series.append({"step": label, "price": round(float(close_val) * multiplier, 2)})

            if period.upper() == "1D" and len(series) > 24:
                series = series[-24:]
            if len(series) >= 2:
                return series

        # Yedek seri (yalnızca çevrimdışı durumda)
        base_price, change_pct = FALLBACK_QUOTES.get(sym, (100.0, 1.0))
        count = 15
        fallback_series = []
        for i in range(count):
            ratio = (i - (count - 1)) / max(count - 1, 1)
            wave = math.sin(i * 0.9) * 0.018
            val = base_price * (1.0 + ratio * (change_pct / 100.0 + 0.04) + wave)
            fallback_series.append({"step": f"G-{count - i}", "price": round(val, 2)})
        if fallback_series:
            fallback_series[-1]["price"] = round(base_price, 2)
        return fallback_series


class CoinGeckoSaglayici(PiyasaVeriSaglayici):
    """CoinGecko ve Yahoo Finance üzerinden canlı kripto para fiyatlarını çeken sağlayıcı."""

    COIN_IDS = {
        "BTC": "bitcoin",
        "ETH": "ethereum",
        "SOL": "solana",
        "AVAX": "avalanche-2",
    }

    def fiyat_getir(self, symbol: str) -> Optional[Tuple[float, float]]:
        sym = symbol.upper().strip()
        # Önce hızlı Yahoo Finance kripto çiftini (BTC-USD vb.) dene
        yf_sym = map_to_yahoo_symbol(sym)
        chart_res = fetch_yahoo_chart(yf_sym, range_str="5d", interval="1d")
        parsed = parse_yahoo_quote(chart_res) if chart_res else None
        if parsed:
            return parsed

        # İkinci kaynak: CoinGecko API
        coin_id = self.COIN_IDS.get(sym)
        if coin_id:
            try:
                url = (
                    f"https://api.coingecko.com/api/v3/simple/price"
                    f"?ids={coin_id}&vs_currencies=usd&include_24hr_change=true"
                )
                with httpx.Client(timeout=3.5, headers=HTTP_HEADERS) as client:
                    resp = client.get(url)
                    if resp.status_code == 200:
                        data = resp.json().get(coin_id, {})
                        price = float(data.get("usd", 0))
                        chg = float(data.get("usd_24h_change", 0))
                        if price > 0:
                            return (round(price, 2), round(chg, 2))
            except Exception:
                pass
        return FALLBACK_QUOTES.get(sym)

    def fiyat_serisi_getir(self, symbol: str, period: str = "1M") -> List[Dict[str, Any]]:
        return YFinanceSaglayici().fiyat_serisi_getir(symbol, period)
