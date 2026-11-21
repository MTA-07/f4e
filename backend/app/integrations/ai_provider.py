"""
Yapay Zekâ Sağlayıcıları (Polimorfizm ve Adaptör Deseni).
Ön Rapor Bölüm 8'deki YapayZekaSaglayici soyut sınıfı, OpenRouterSaglayici ve GeminiSaglayici alt sınıfları.
OpenRouter API anahtarı (veya Gemini API anahtarı) tanımlıysa canlı LLM çağrısı yapar;
tanımlı değilse veya kota/ağ hatası oluşursa uygulama içi gerçek verilerden kural tabanlı akıllı yanıt üretir.
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
import httpx

from app.core.config import settings


class YapayZekaSaglayici(ABC):
    """Dil modeli çağrıları için ortak soyut arayüz."""

    @abstractmethod
    def metin_uret(self, prompt: str, language: str = "tr") -> str:
        """Verilen istem (prompt) için metin yanıtı üretir."""
        raise NotImplementedError


class OpenRouterSaglayici(YapayZekaSaglayici):
    """OpenRouter (https://openrouter.ai/api/v1/chat/completions) çoklu LLM adaptörü."""

    ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"

    def __init__(self, api_key: str = "", model: str = ""):
        self.api_key = (api_key or settings.OPENROUTER_API_KEY or "").strip()
        self.model = (model or settings.OPENROUTER_MODEL or "openrouter/auto").strip()

    def _call_model(self, model_name: str, system_prompt: str, user_prompt: str) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "HTTP-Referer": "http://localhost:8080",
            "X-Title": "F4E - Graham AI Finance Assistant",
            "Content-Type": "application/json",
        }
        payload: Dict[str, Any] = {
            "model": model_name,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.3,
            "max_tokens": 600,
        }
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(self.ENDPOINT, headers=headers, json=payload)
            if resp.status_code == 200:
                data = resp.json()
                choices = data.get("choices", [])
                if choices:
                    msg = choices[0].get("message", {})
                    content = (msg.get("content") or "").strip()
                    if content:
                        return content
        return ""

    def metin_uret(self, prompt: str, language: str = "tr") -> str:
        if not self.api_key:
            return ""
        system_prompt = (
            "Sen F4E kişisel finans ve yatırım takip uygulamasının yapay zekâ asistanı Graham AI'sın. "
            "Benjamin Graham'ın değer yatırımı, risk yönetimi ve çeşitlendirme ilkelerini temel alarak "
            "kullanıcının gerçek portföy, bütçe ve piyasa verilerini Türkçe, akıcı ve net biçimde analiz et. "
            "Verilen rakamları asla değiştirme. Yanıtının sonunda yatırım tavsiyesi olmadığını kısaca hatırlat."
            if language == "tr"
            else "You are Graham AI, the financial assistant of the F4E personal finance and investment app. "
            "Analyze the user's real portfolio, budget, and market data clearly and concisely in English based on "
            "Benjamin Graham's value investing and diversification principles. Do not alter provided numbers."
        )
        try:
            text = self._call_model(self.model, system_prompt, prompt)
            if text:
                return text
            if self.model != "openrouter/auto":
                return self._call_model("openrouter/auto", system_prompt, prompt)
        except Exception:
            pass
        return ""


class GeminiSaglayici(YapayZekaSaglayici):
    """Google Gemini API adaptörü."""

    def __init__(self, api_key: str = "", model: str = ""):
        self.api_key = (api_key or settings.GEMINI_API_KEY or "").strip()
        self.model = (model or settings.GEMINI_MODEL or "gemini-2.5-flash").strip()

    def metin_uret(self, prompt: str, language: str = "tr") -> str:
        if not self.api_key:
            return ""
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={self.api_key}"
        )
        lang_instruction = (
            "Lütfen Türkçe, anlaşılır ve kısa yanıt ver. Sonuna yatırım tavsiyesi olmadığını ekle."
            if language == "tr"
            else "Please respond clearly and concisely in English. Add a not-financial-advice disclaimer."
        )
        payload: Dict[str, Any] = {
            "contents": [
                {
                    "parts": [
                        {"text": f"{lang_instruction}\n\n{prompt}"}
                    ]
                }
            ],
            "generationConfig": {"temperature": 0.3, "maxOutputTokens": 450},
        }
        try:
            with httpx.Client(timeout=10.0) as client:
                resp = client.post(url, json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    candidates = data.get("candidates", [])
                    if candidates:
                        parts = candidates[0].get("content", {}).get("parts", [])
                        if parts:
                            return parts[0].get("text", "").strip()
        except Exception:
            pass
        return ""


def mask_api_key(key: str) -> str:
    """API anahtarını arayüzde güvenli göstermek için maskeler."""
    k = (key or "").strip()
    if not k:
        return ""
    if len(k) <= 10:
        return "********"
    return f"{k[:9]}...{k[-4:]}"


def ai_saglayici_sec(user: Optional[Any] = None) -> YapayZekaSaglayici:
    """
    Kullanıcının veya sistemin (.env) OpenRouter API anahtarı varsa OpenRouterSaglayici,
    yoksa GeminiSaglayici döndürür.
    """
    user_or_key = getattr(user, "openrouter_api_key", "") if user else ""
    user_or_model = getattr(user, "openrouter_model", "") if user else ""
    effective_or_key = (user_or_key or settings.OPENROUTER_API_KEY or "").strip()
    effective_or_model = (user_or_model or settings.OPENROUTER_MODEL or "openrouter/auto").strip()
    if effective_or_key:
        return OpenRouterSaglayici(api_key=effective_or_key, model=effective_or_model)
    return GeminiSaglayici()
