"""
Canlı Finans ve Borsa Haber Sağlayıcısı (CanliHaberSaglayici).
Google News Finans/Ekonomi RSS ve Yahoo Finance RSS akışlarından
güncel Türkiye (BIST, Altın, Döviz) ve Küresel (ABD Borsaları, Kripto) haberlerini çeker.
"""
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Dict, List, Tuple
from urllib.parse import quote_plus
import xml.etree.ElementTree as ET
import httpx


HTTP_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
    ),
    "Accept": "application/rss+xml, application/xml, text/xml;q=0.9, */*;q=0.8",
}

# Haber başlığından otomatik varlık sembolü eşleştirme anahtar kelimeleri
SYMBOL_KEYWORDS: Dict[str, List[str]] = {
    "THYAO.IS": ["thyao", "türk hava yolları", "turk hava yollari", "thy ", "havacılık"],
    "ASELS.IS": ["asels", "aselsan", "savunma sanayi"],
    "SASA.IS": ["sasa", "polyester"],
    "AKBNK.IS": ["akbnk", "akbank", "bankacılık", "banka hisseleri"],
    "TUPRS.IS": ["tuprs", "tüpraş", "tupras", "rafineri", "petrol"],
    "YKBNK.IS": ["ykbnk", "yapı kredi", "yapi kredi"],
    "BIMAS.IS": ["bimas", "bim ", "perakende"],
    "EREGL.IS": ["eregl", "erdemir", "ereğli demir", "demir çelik"],
    "PGSUS.IS": ["pgsus", "pegasus"],
    "KCHOL.IS": ["kchol", "koç holding", "koc holding"],
    "ARCLK.IS": ["arclk", "arçelik", "arcelik"],
    "FROTO.IS": ["froto", "ford otosan", "otomotiv"],
    "AAPL": ["apple", "aapl", "iphone"],
    "NVDA": ["nvidia", "nvda", "çip", "yapay zeka çip"],
    "MSFT": ["microsoft", "msft"],
    "TSLA": ["tesla", "tsla", "elon musk"],
    "BTC": ["bitcoin", "btc", "kripto"],
    "ETH": ["ethereum", "eth ", "ether"],
    "SOL": ["solana"],
    "GAU": ["altın", "gram altın", "ons altın", "gold"],
    "USDTRY": ["dolar", "usd/try", "kur ", "merkez bankası", "tcmb", "faiz"],
    "EURTRY": ["euro", "avrupa merkez bankası"],
}

POSITIVE_WORDS = [
    "yükseliş", "yükseldi", "artış", "arttı", "rekor", "kâr", "ihracat", "büyüme",
    "kazandı", "pozitif", "ralli", "alıcılı", "güçlü", "temettü", "sözleşme", "onay",
    "gain", "surge", "rally", "record", "beat", "growth", "bull", "higher", "up ",
]

NEGATIVE_WORDS = [
    "düşüş", "düştü", "geriledi", "gerileme", "kayıp", "zarar", "satış baskısı",
    "negatif", "sert düştü", "endişe", "risk", "ceza", "enflasyon", "daralma",
    "drop", "fall", "decline", "loss", "down", "bear", "slump", "plunge",
]


def detect_symbols(text: str, default_symbols: List[str]) -> List[str]:
    low = text.lower()
    matched: List[str] = []
    for sym, words in SYMBOL_KEYWORDS.items():
        if any(w in low for w in words):
            matched.append(sym)
    if not matched:
        matched = list(default_symbols)
    return matched[:4]


def detect_impact(text: str) -> str:
    low = text.lower()
    pos_score = sum(1 for w in POSITIVE_WORDS if w in low)
    neg_score = sum(1 for w in NEGATIVE_WORDS if w in low)
    if pos_score > neg_score:
        return "POSITIVE"
    if neg_score > pos_score:
        return "NEGATIVE"
    return "NEUTRAL"


def build_auto_summary(title: str, source: str, symbols: List[str], impact: str) -> Tuple[str, str]:
    sym_str = ", ".join(s.replace(".IS", "") for s in symbols) if symbols else "Genel Piyasa"
    etki_tr = (
        "kısa vadeli fiyatlamalar üzerinde pozitif/destekleyici"
        if impact == "POSITIVE"
        else ("kısa vadede temkinli/baskılayıcı" if impact == "NEGATIVE" else "piyasa beklentileriyle dengeli/nötr")
    )
    etki_en = (
        "supportive/positive for short-term pricing"
        if impact == "POSITIVE"
        else ("cautious/pressuring in the near term" if impact == "NEGATIVE" else "neutral and in line with market expectations")
    )
    summary_tr = (
        f"• {source} kaynağı tarafından aktarılan habere göre: \"{title}\".\n"
        f"• Gelişme doğrudan {sym_str} varlık grubu ve sektörel görünümle ilişkilendirildi.\n"
        f"• Haberin olası piyasa etkisinin {etki_tr} olabileceği değerlendirilmektedir."
    )
    summary_en = (
        f"• Reported by {source}: \"{title}\".\n"
        f"• Directly linked to {sym_str} and sector dynamics.\n"
        f"• Market impact is assessed as {etki_en}."
    )
    return summary_tr, summary_en


class CanliHaberSaglayici:
    """Google News RSS üzerinden güncel ekonomi, BIST, altın, döviz ve kripto haberlerini çeker."""

    FEEDS = [
        (
            "Borsa İstanbul BIST 100 hisse THYAO ASELSAN Tüpraş",
            "tr",
            ["THYAO.IS", "ASELS.IS", "AKBNK.IS"],
        ),
        (
            "Gram Altın Dolar TL Merkez Bankası ekonomi",
            "tr",
            ["GAU", "USDTRY"],
        ),
        (
            "Bitcoin Ethereum kripto para piyasası",
            "tr",
            ["BTC", "ETH"],
        ),
        (
            "Apple NVIDIA Microsoft Tesla stock market",
            "en",
            ["AAPL", "NVDA", "MSFT"],
        ),
    ]

    def guncel_haberleri_cek(self, max_per_feed: int = 4) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        seen_titles = set()

        with httpx.Client(timeout=5.0, headers=HTTP_HEADERS, follow_redirects=True) as client:
            for query, lang, default_syms in self.FEEDS:
                hl = "tr" if lang == "tr" else "en-US"
                gl = "TR" if lang == "tr" else "US"
                ceid = "TR:tr" if lang == "tr" else "US:en"
                url = f"https://news.google.com/rss/search?q={quote_plus(query)}&hl={hl}&gl={gl}&ceid={ceid}"
                try:
                    resp = client.get(url)
                    if resp.status_code != 200:
                        continue
                    root = ET.fromstring(resp.text)
                    items = root.findall(".//item")
                    count = 0
                    for item in items:
                        if count >= max_per_feed:
                            break
                        raw_title = (item.findtext("title") or "").strip()
                        link = (item.findtext("link") or "https://news.google.com").strip()
                        pub_str = (item.findtext("pubDate") or "").strip()
                        source_el = item.find("source")
                        source_name = (
                            source_el.text.strip()
                            if (source_el is not None and source_el.text)
                            else ("Finans Gündemi" if lang == "tr" else "Market Wire")
                        )

                        # Google News başlıklarındaki " - Kaynak Adı" sonekini temizle
                        clean_title = raw_title
                        if " - " in raw_title:
                            parts = raw_title.rsplit(" - ", 1)
                            clean_title = parts[0].strip()
                            if source_name in ("Finans Gündemi", "Market Wire"):
                                source_name = parts[1].strip()

                        if not clean_title or clean_title.lower() in seen_titles:
                            continue
                        seen_titles.add(clean_title.lower())

                        pub_dt = datetime.utcnow()
                        if pub_str:
                            try:
                                dt_parsed = parsedate_to_datetime(pub_str)
                                pub_dt = dt_parsed.astimezone(timezone.utc).replace(tzinfo=None)
                            except Exception:
                                pass

                        syms = detect_symbols(clean_title, default_syms)
                        impact = detect_impact(clean_title)
                        sum_tr, sum_en = build_auto_summary(clean_title, source_name, syms, impact)

                        results.append(
                            {
                                "title": clean_title[:250],
                                "source": source_name[:75],
                                "url": link[:490],
                                "published_at": pub_dt,
                                "language": lang,
                                "summary_tr": sum_tr,
                                "summary_en": sum_en,
                                "impact": impact,
                                "symbols": syms,
                            }
                        )
                        count += 1
                except Exception:
                    continue

        results.sort(key=lambda x: x["published_at"], reverse=True)
        return results
