"""F4E Backend uygulama yapılandırması, .env yükleyici ve Abonelik Planları kataloğu."""
import os
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DB_PATH = BASE_DIR / "f4e.db"
ENV_PATH = BASE_DIR / ".env"


def load_dotenv_file(env_path: Path = ENV_PATH) -> None:
    """backend/.env dosyasındaki anahtar=değer çiftlerini os.environ'a yükler."""
    if not env_path.exists():
        return
    try:
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and (key not in os.environ or not os.environ[key]):
                os.environ[key] = val
    except Exception:
        pass


load_dotenv_file()


# Desteklenen popüler OpenRouter modelleri
OPENROUTER_MODELS: List[Dict[str, str]] = [
    {"id": "openrouter/auto", "name": "OpenRouter Auto (En Uygun Model — Önerilen)"},
    {"id": "google/gemini-2.0-flash-001", "name": "Google Gemini 2.0 Flash (Hızlı & Ekonomik)"},
    {"id": "google/gemini-2.0-flash-exp:free", "name": "Google Gemini 2.0 Flash (Ücretsiz / Free)"},
    {"id": "deepseek/deepseek-chat-v3-0324:free", "name": "DeepSeek V3 Chat (Ücretsiz / Free)"},
    {"id": "deepseek/deepseek-r1:free", "name": "DeepSeek R1 Reasoning (Ücretsiz / Free)"},
    {"id": "meta-llama/llama-3.3-70b-instruct:free", "name": "Meta Llama 3.3 70B (Ücretsiz / Free)"},
    {"id": "openai/gpt-4o-mini", "name": "OpenAI GPT-4o Mini"},
    {"id": "openai/gpt-4o", "name": "OpenAI GPT-4o (Pro / Ultra)"},
    {"id": "anthropic/claude-3.5-sonnet", "name": "Anthropic Claude 3.5 Sonnet (Pro / Ultra)"},
]


# Aylık ve Yıllık Ücretli Abonelik Planları (FREE + BASIC, HIGH, PRO, ULTRA)
SUBSCRIPTION_PLANS: Dict[str, Dict[str, Any]] = {
    "FREE": {
        "code": "FREE",
        "name_tr": "Ücretsiz (Başlangıç)",
        "name_en": "Free (Starter)",
        "badge_tr": "Mevcut Başlangıç",
        "badge_en": "Starter",
        "monthly_price_try": 0,
        "yearly_monthly_price_try": 0,
        "daily_ai_limit": 0,
        "monthly_ai_limit": 0,
        "max_portfolios": 1,
        "ai_unlocked": False,
        "ai_portfolio_insight": False,
        "ai_news_summary": False,
        "ai_asset_analysis": False,
        "popular": False,
        "accent_color": "#64748b",
        "description_tr": "Temel portföy ve gelir/gider takibi. Graham AI özellikleri bu planda kilitlidir.",
        "description_en": "Basic portfolio and budget tracking. Graham AI features are locked on this plan.",
        "features_tr": [
            "1 adet yatırım portföyü yönetimi",
            "Gelir / Gider ve kategori bütçe takibi",
            "BIST, ABD, Kripto ve Döviz piyasa ekranı",
            "🔒 Graham AI Sohbet Asistanı (Kilitli)",
            "🔒 Graham AI Portföy ve Hisse Analizi (Kilitli)",
        ],
        "features_en": [
            "1 investment portfolio",
            "Income / Expense & category budget tracking",
            "BIST, US, Crypto, and FX market screen",
            "🔒 Graham AI Chat Assistant (Locked)",
            "🔒 Graham AI Portfolio & Asset Analysis (Locked)",
        ],
    },
    "BASIC": {
        "code": "BASIC",
        "name_tr": "Basic Plan",
        "name_en": "Basic Plan",
        "badge_tr": "Giriş Seviye AI",
        "badge_en": "Entry AI",
        "monthly_price_try": 99,
        "yearly_monthly_price_try": 79,
        "daily_ai_limit": 50,
        "monthly_ai_limit": 1500,
        "max_portfolios": 3,
        "ai_unlocked": True,
        "ai_portfolio_insight": False,
        "ai_news_summary": False,
        "ai_asset_analysis": False,
        "popular": False,
        "accent_color": "#2563eb",
        "description_tr": "Graham AI finans asistanına giriş yapmak isteyen bireysel yatırımcılar için.",
        "description_en": "For individual investors getting started with the Graham AI finance assistant.",
        "features_tr": [
            "✅ Graham AI Sohbet Asistanı aktif",
            "Günlük 50 AI soru hakkı (Ayda 1.500 soru)",
            "Portföy ve bütçe verileriyle kişisel soru-cevap",
            "3 ayrı yatırım portföyü oluşturma",
            "Standart hızlı OpenRouter dil modelleri",
        ],
        "features_en": [
            "✅ Graham AI Chat Assistant unlocked",
            "50 AI questions / day (1,500 / month)",
            "Personal Q&A with portfolio and budget context",
            "Up to 3 investment portfolios",
            "Standard fast OpenRouter language models",
        ],
    },
    "HIGH": {
        "code": "HIGH",
        "name_tr": "High Plan",
        "name_en": "High Plan",
        "badge_tr": "Aktif Yatırımcı",
        "badge_en": "Active Investor",
        "monthly_price_try": 199,
        "yearly_monthly_price_try": 159,
        "daily_ai_limit": 150,
        "monthly_ai_limit": 4500,
        "max_portfolios": 5,
        "ai_unlocked": True,
        "ai_portfolio_insight": True,
        "ai_news_summary": True,
        "ai_asset_analysis": False,
        "popular": False,
        "accent_color": "#0d9488",
        "description_tr": "Düzenli işlem yapan ve otomatik portföy/haber özetleri isteyen yatırımcılar için.",
        "description_en": "For active investors who want automatic portfolio insights and AI news summaries.",
        "features_tr": [
            "✅ Basic Plandaki tüm özellikler",
            "Günlük 150 AI soru hakkı (Ayda 4.500 soru)",
            "✅ Ana Panelde Otomatik Graham AI Portföy Yorumu",
            "✅ Haberler ekranında 3 Maddelik AI Haber Özeti & Etki Analizi",
            "5 ayrı yatırım portföyü oluşturma",
        ],
        "features_en": [
            "✅ Everything in Basic Plan",
            "150 AI questions / day (4,500 / month)",
            "✅ Automatic Graham AI Portfolio Insight on Dashboard",
            "✅ 3-Bullet AI News Summary & Sentiment Analysis",
            "Up to 5 investment portfolios",
        ],
    },
    "PRO": {
        "code": "PRO",
        "name_tr": "Pro Plan",
        "name_en": "Pro Plan",
        "badge_tr": "⭐ En Popüler",
        "badge_en": "⭐ Most Popular",
        "monthly_price_try": 349,
        "yearly_monthly_price_try": 279,
        "daily_ai_limit": 500,
        "monthly_ai_limit": 15000,
        "max_portfolios": 10,
        "ai_unlocked": True,
        "ai_portfolio_insight": True,
        "ai_news_summary": True,
        "ai_asset_analysis": True,
        "popular": True,
        "accent_color": "#4f46e5",
        "description_tr": "Derinlemesine hisse/kripto AI analizi ve yüksek soru kapasitesi arayan profesyoneller için.",
        "description_en": "For professionals seeking deep stock/crypto AI analysis and high question capacity.",
        "features_tr": [
            "✅ High Plandaki tüm özellikler",
            "Günlük 500 AI soru hakkı (Ayda 15.000 soru)",
            "✅ Varlık Detay ekranında Derinlemesine AI Hisse/Kripto Analizi",
            "✅ Gelişmiş OpenRouter modelleri (GPT-4o, Claude 3.5, Gemini 2.0, DeepSeek R1)",
            "10 ayrı yatırım portföyü oluşturma",
        ],
        "features_en": [
            "✅ Everything in High Plan",
            "500 AI questions / day (15,000 / month)",
            "✅ Deep AI Stock/Crypto Analysis on Asset Detail screen",
            "✅ Advanced OpenRouter models (GPT-4o, Claude 3.5, Gemini 2.0, DeepSeek R1)",
            "Up to 10 investment portfolios",
        ],
    },
    "ULTRA": {
        "code": "ULTRA",
        "name_tr": "Ultra Plan",
        "name_en": "Ultra Plan",
        "badge_tr": "👑 Sınırsız VIP",
        "badge_en": "👑 Unlimited VIP",
        "monthly_price_try": 599,
        "yearly_monthly_price_try": 479,
        "daily_ai_limit": 9999,
        "monthly_ai_limit": 300000,
        "max_portfolios": 99,
        "ai_unlocked": True,
        "ai_portfolio_insight": True,
        "ai_news_summary": True,
        "ai_asset_analysis": True,
        "popular": False,
        "accent_color": "#b45309",
        "description_tr": "Sınırsız Graham AI kullanımı, sınırsız portföy ve tam OpenRouter özelleştirmesi.",
        "description_en": "Unlimited Graham AI usage, unlimited portfolios, and full OpenRouter customization.",
        "features_tr": [
            "✅ Pro Plandaki tüm özellikler",
            "♾️ Sınırsız Günlük Graham AI Soru & Analiz Hakkı (9.999/gün)",
            "♾️ Sınırsız Yatırım Portföyü Oluşturma",
            "✅ Kendi Özel OpenRouter API Anahtarı & Modelini Bağlama",
            "✅ Benjamin Graham Değer Yatırımı VIP Strateji Simülasyonu",
        ],
        "features_en": [
            "✅ Everything in Pro Plan",
            "♾️ Unlimited Daily Graham AI Questions & Analysis (9,999/day)",
            "♾️ Unlimited Investment Portfolios",
            "✅ Custom OpenRouter API Key & Model Binding",
            "✅ Benjamin Graham Value Investing VIP Strategy Simulation",
        ],
    },
}


class Settings:
    APP_NAME: str = "F4E — Kişisel Finans ve Yatırım Takip API"
    VERSION: str = "1.1.0"
    ASSISTANT_NAME: str = os.getenv("F4E_ASSISTANT_NAME", "Graham AI")
    DATABASE_URL: str = os.getenv("F4E_DATABASE_URL", f"sqlite:///{DB_PATH.as_posix()}")
    JWT_SECRET: str = os.getenv("F4E_JWT_SECRET", "f4e-local-dev-secret-key-change-in-prod-2026")
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24  # 24 saat
    PRICE_CACHE_MINUTES: int = 15      # Kural K8: 15 dk fiyat önbelleği
    DAILY_AI_LIMIT: int = 50           # Varsayılan günlük AI soru limiti
    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")
    OPENROUTER_MODEL: str = os.getenv("OPENROUTER_MODEL", "openrouter/auto")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


settings = Settings()


def update_env_settings(openrouter_api_key: str, openrouter_model: str) -> None:
    """Ayarlar ekranından girilen OpenRouter anahtarını belleğe ve backend/.env dosyasına yazar."""
    key_clean = (openrouter_api_key or "").strip()
    model_clean = (openrouter_model or "openrouter/auto").strip()
    os.environ["OPENROUTER_API_KEY"] = key_clean
    os.environ["OPENROUTER_MODEL"] = model_clean
    settings.OPENROUTER_API_KEY = key_clean
    settings.OPENROUTER_MODEL = model_clean

    lines = [
        "# F4E Backend Ortam Değişkenleri (.env)",
        f"OPENROUTER_API_KEY={key_clean}",
        f"OPENROUTER_MODEL={model_clean}",
        f"GEMINI_API_KEY={settings.GEMINI_API_KEY}",
        f"GEMINI_MODEL={settings.GEMINI_MODEL}",
        "",
    ]
    try:
        ENV_PATH.write_text("\n".join(lines), encoding="utf-8")
    except Exception:
        pass
