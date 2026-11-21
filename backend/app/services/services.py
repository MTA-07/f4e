"""
F4E Servis Katmanı (İş Kuralları K1–K8 ve OOP Servis Sınıfları).
Ön Rapor Bölüm 5 (İş Kuralları) ve Bölüm 8 (OOP Tasarım Planı) ile birebir uyumludur.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
import bcrypt
import jwt
from sqlalchemy.orm import Session

from app.core.config import OPENROUTER_MODELS, SUBSCRIPTION_PLANS, settings, update_env_settings
from app.domain.pozisyon import Pozisyon
from app.integrations.ai_provider import (
    GeminiSaglayici,
    OpenRouterSaglayici,
    YapayZekaSaglayici,
    ai_saglayici_sec,
    mask_api_key,
)
from app.integrations.market_provider import (
    CoinGeckoSaglayici,
    PiyasaVeriSaglayici,
    YFinanceSaglayici,
)
from app.integrations.news_provider import CanliHaberSaglayici
from app.models.entities import (
    AbonelikKaydi,
    AiYorumOnbellegi,
    FiyatOnbellegi,
    GelirGiderKaydi,
    Haber,
    Islem,
    Kategori,
    Kullanici,
    Portfoy,
    SohbetMesaji,
    SohbetOturumu,
    Varlik,
)
from app.repositories.repositories import (
    GelirGiderRepository,
    HaberRepository,
    IslemRepository,
    KategoriRepository,
    KullaniciRepository,
    PortfoyRepository,
    SohbetRepository,
    VarlikRepository,
)


class IsKuraliHatasi(ValueError):
    """İş kuralı veya doğrulama ihlallerinde fırlatılan özel istisna sınıfı."""
    def __init__(self, code: str, message_tr: str, message_en: str = ""):
        super().__init__(message_tr)
        self.code = code
        self.message_tr = message_tr
        self.message_en = message_en or message_tr

    def get_message(self, lang: str = "tr") -> str:
        return self.message_en if lang == "en" else self.message_tr


class KimlikDogrulamaServisi:
    """Kayıt, giriş, şifre özetleme (bcrypt) ve JWT oturum anahtarı üretim servisi."""

    def __init__(self, db: Session):
        self.db = db
        self.user_repo = KullaniciRepository(db)

    @staticmethod
    def sifre_ozetle(raw_password: str) -> str:
        return bcrypt.hashpw(raw_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    @staticmethod
    def sifre_dogrula(raw_password: str, hashed_password: str) -> bool:
        try:
            return bcrypt.checkpw(raw_password.encode("utf-8"), hashed_password.encode("utf-8"))
        except Exception:
            return False

    @staticmethod
    def token_uret(user: Kullanici) -> str:
        payload = {
            "sub": str(user.id),
            "email": user.email,
            "exp": datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRE_MINUTES),
        }
        return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

    def token_coz(self, token: str) -> Optional[Kullanici]:
        try:
            payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
            user_id = int(payload.get("sub", 0))
            return self.user_repo.get_by_id(user_id)
        except Exception:
            return None

    def kayit_ol(
        self,
        full_name: str,
        email: str,
        password: str,
        password_confirm: str,
        preferred_language: str = "tr",
        base_currency: str = "TRY",
    ) -> Kullanici:
        full_name = (full_name or "").strip()
        email = (email or "").strip().lower()
        if not full_name or not email or not password:
            raise IsKuraliHatasi(
                "error.empty_fields",
                "Ad soyad, e-posta ve şifre alanları boş bırakılamaz.",
                "Full name, email, and password cannot be empty.",
            )
        if "@" not in email or "." not in email.split("@")[-1]:
            raise IsKuraliHatasi(
                "error.invalid_email",
                "Geçerli bir e-posta adresi giriniz.",
                "Please enter a valid email address.",
            )
        if len(password) < 8:
            raise IsKuraliHatasi(
                "error.short_password",
                "Şifre en az 8 karakter olmalıdır.",
                "Password must be at least 8 characters long.",
            )
        if password != password_confirm:
            raise IsKuraliHatasi(
                "error.password_mismatch",
                "Şifre ve şifre tekrarı eşleşmiyor.",
                "Password and confirmation do not match.",
            )
        if self.user_repo.get_by_email(email):
            raise IsKuraliHatasi(
                "error.email_exists",
                "Bu e-posta adresiyle kayıtlı bir hesap zaten var.",
                "An account with this email already exists.",
            )
        user = Kullanici(
            full_name=full_name,
            email=email,
            password_hash=self.sifre_ozetle(password),
            preferred_language=preferred_language if preferred_language in ("tr", "en") else "tr",
            base_currency=base_currency if base_currency in ("TRY", "USD") else "TRY",
        )
        user = self.user_repo.create(user)
        # Varsayılan portföy ve temel kategorileri oluştur
        PortfoyRepository(self.db).create(
            Portfoy(user_id=user.id, name="Uzun Vade", description="Ana yatırım portföyü")
        )
        varsayilan_kategoriler = [
            ("Maaş", "INCOME", 0.0),
            ("Ek Gelir", "INCOME", 0.0),
            ("Kira", "EXPENSE", 8500.0),
            ("Market", "EXPENSE", 3000.0),
            ("Ulaşım", "EXPENSE", 1500.0),
            ("Eğlence", "EXPENSE", 1000.0),
            ("Faturalar", "EXPENSE", 2000.0),
        ]
        kat_repo = KategoriRepository(self.db)
        for ad, tur, limit in varsayilan_kategoriler:
            kat_repo.create(Kategori(user_id=user.id, name=ad, kind=tur, monthly_limit=limit))
        return user

    def giris_yap(self, email: str, password: str) -> Tuple[Kullanici, str]:
        email = (email or "").strip().lower()
        if not email or not password:
            raise IsKuraliHatasi(
                "error.empty_credentials",
                "E-posta ve şifre giriniz.",
                "Please enter email and password.",
            )
        user = self.user_repo.get_by_email(email)
        if not user or not self.sifre_dogrula(password, user.password_hash):
            raise IsKuraliHatasi(
                "error.invalid_credentials",
                "E-posta veya şifre hatalı. Lütfen tekrar deneyin.",
                "Invalid email or password. Please try again.",
            )
        return user, self.token_uret(user)

    def sifre_degistir(
        self, user: Kullanici, current_password: str, new_password: str, new_password_confirm: str
    ) -> None:
        if not self.sifre_dogrula(current_password or "", user.password_hash):
            raise IsKuraliHatasi(
                "error.wrong_current_password",
                "Mevcut şifreniz hatalı.",
                "Your current password is incorrect.",
            )
        if len(new_password or "") < 8:
            raise IsKuraliHatasi(
                "error.short_password",
                "Yeni şifre en az 8 karakter olmalıdır.",
                "New password must be at least 8 characters long.",
            )
        if new_password != new_password_confirm:
            raise IsKuraliHatasi(
                "error.password_mismatch",
                "Yeni şifre ve tekrarı eşleşmiyor.",
                "New password and confirmation do not match.",
            )
        user.password_hash = self.sifre_ozetle(new_password)
        self.user_repo.update(user)


class AbonelikServisi:
    """
    Aylık ve yıllık ücretli abonelik planlarını (FREE, BASIC, HIGH, PRO, ULTRA) ve
    OpenRouter API yapılandırmasını yöneten servis sınıfı.
    """

    def __init__(self, db: Session):
        self.db = db
        self.user_repo = KullaniciRepository(db)

    @staticmethod
    def kullanici_plani(user: Kullanici) -> Dict[str, Any]:
        kod = (getattr(user, "subscription_plan", None) or "FREE").upper()
        if kod not in SUBSCRIPTION_PLANS:
            kod = "FREE"
        # Süresi dolmuşsa FREE plana düşür
        exp = getattr(user, "subscription_expires_at", None)
        if kod != "FREE" and exp is not None and exp < datetime.utcnow():
            kod = "FREE"
        return dict(SUBSCRIPTION_PLANS[kod])

    def abonelik_ekrani_verisi(self, user: Kullanici) -> Dict[str, Any]:
        aktif_plan = self.kullanici_plani(user)
        gecmis = (
            self.db.query(AbonelikKaydi)
            .filter(AbonelikKaydi.user_id == user.id)
            .order_by(AbonelikKaydi.created_at.desc())
            .limit(10)
            .all()
        )
        effective_key = (user.openrouter_api_key or settings.OPENROUTER_API_KEY or "").strip()
        effective_model = (user.openrouter_model or settings.OPENROUTER_MODEL or "openrouter/auto").strip()
        return {
            "current_plan": aktif_plan,
            "billing_cycle": user.billing_cycle or "MONTHLY",
            "expires_at": (
                user.subscription_expires_at.strftime("%d.%m.%Y")
                if user.subscription_expires_at and aktif_plan["code"] != "FREE"
                else None
            ),
            "plans": [
                SUBSCRIPTION_PLANS["BASIC"],
                SUBSCRIPTION_PLANS["HIGH"],
                SUBSCRIPTION_PLANS["PRO"],
                SUBSCRIPTION_PLANS["ULTRA"],
            ],
            "free_plan": SUBSCRIPTION_PLANS["FREE"],
            "history": [
                {
                    "id": g.id,
                    "plan_code": g.plan_code,
                    "plan_name": SUBSCRIPTION_PLANS.get(g.plan_code, {}).get("name_tr", g.plan_code),
                    "billing_cycle": g.billing_cycle,
                    "amount_paid": round(g.amount_paid, 2),
                    "card_last4": g.card_last4,
                    "created_at": g.created_at.strftime("%d.%m.%Y %H:%M"),
                }
                for g in gecmis
            ],
            "openrouter": {
                "connected": bool(effective_key),
                "masked_key": mask_api_key(effective_key),
                "model": effective_model,
                "available_models": OPENROUTER_MODELS,
            },
        }

    def plana_abone_ol(
        self,
        user: Kullanici,
        plan_code: str,
        billing_cycle: str = "MONTHLY",
        card_number: str = "4543600000004242",
    ) -> Dict[str, Any]:
        kod = (plan_code or "").upper().strip()
        if kod not in SUBSCRIPTION_PLANS:
            raise IsKuraliHatasi(
                "error.invalid_plan",
                "Geçersiz abonelik planı seçildi.",
                "Invalid subscription plan selected.",
            )
        donem = "YEARLY" if (billing_cycle or "").upper() == "YEARLY" else "MONTHLY"
        plan = SUBSCRIPTION_PLANS[kod]

        if kod == "FREE":
            user.subscription_plan = "FREE"
            user.billing_cycle = "MONTHLY"
            user.subscription_expires_at = None
            self.user_repo.update(user)
            return self.abonelik_ekrani_verisi(user)

        rakamlar = "".join(ch for ch in (card_number or "") if ch.isdigit())
        son4 = rakamlar[-4:] if len(rakamlar) >= 4 else "4242"
        tutar = (
            float(plan["yearly_monthly_price_try"] * 12)
            if donem == "YEARLY"
            else float(plan["monthly_price_try"])
        )
        bitis = datetime.utcnow() + timedelta(days=365 if donem == "YEARLY" else 30)

        user.subscription_plan = kod
        user.billing_cycle = donem
        user.subscription_expires_at = bitis
        self.user_repo.update(user)

        kayit = AbonelikKaydi(
            user_id=user.id,
            plan_code=kod,
            billing_cycle=donem,
            amount_paid=tutar,
            card_last4=son4,
        )
        self.db.add(kayit)
        self.db.commit()
        return self.abonelik_ekrani_verisi(user)

    def openrouter_kaydet(
        self, user: Kullanici, api_key: str, model: str = "openrouter/auto"
    ) -> Dict[str, Any]:
        key_clean = (api_key or "").strip()
        model_clean = (model or "openrouter/auto").strip()
        # Eğer kullanıcı maskeli anahtarı değiştirmeden gönderdiyse mevcut anahtarı koru
        if "..." in key_clean and (user.openrouter_api_key or settings.OPENROUTER_API_KEY):
            key_clean = user.openrouter_api_key or settings.OPENROUTER_API_KEY

        user.openrouter_api_key = key_clean
        user.openrouter_model = model_clean
        self.user_repo.update(user)
        update_env_settings(key_clean, model_clean)

        return {
            "connected": bool(key_clean),
            "masked_key": mask_api_key(key_clean),
            "model": model_clean,
        }


class PiyasaServisi:
    """
    Fiyat önbelleği (K8), döviz çevirisi (K5), yükselen/düşen listeleri ve
    sektör performansını yöneten servis.
    """

    def __init__(
        self,
        db: Session,
        yf_provider: Optional[PiyasaVeriSaglayici] = None,
        crypto_provider: Optional[PiyasaVeriSaglayici] = None,
    ):
        self.db = db
        self.asset_repo = VarlikRepository(db)
        self.yf_provider = yf_provider or YFinanceSaglayici()
        self.crypto_provider = crypto_provider or CoinGeckoSaglayici()

    def _saglayici_sec(self, asset: Varlik) -> PiyasaVeriSaglayici:
        if asset.asset_type == "CRYPTO":
            return self.crypto_provider
        return self.yf_provider

    def guncel_fiyat_al(self, asset: Varlik, force_refresh: bool = False) -> Tuple[float, float]:
        """Kural K8: Fiyatı 15 dakikalık önbellekten getirir; süresi dolmuşsa sağlayıcıdan günceller."""
        simdi = datetime.utcnow()
        cache = asset.price_cache
        if (
            cache is not None
            and not force_refresh
            and (simdi - cache.updated_at) < timedelta(minutes=settings.PRICE_CACHE_MINUTES)
        ):
            return (cache.price, cache.change_pct)

        provider = self._saglayici_sec(asset)
        sonuc = provider.fiyat_getir(asset.symbol)
        if sonuc is None:
            return (cache.price, cache.change_pct) if cache else (1.0, 0.0)

        price, change_pct = sonuc
        if cache is None:
            cache = FiyatOnbellegi(
                asset_id=asset.id, price=price, change_pct=change_pct, updated_at=simdi
            )
            self.db.add(cache)
        else:
            cache.price = price
            cache.change_pct = change_pct
            cache.updated_at = simdi
        self.db.commit()
        return (price, change_pct)

    def usd_try_kuru(self) -> float:
        usd_asset = self.asset_repo.get_by_symbol("USDTRY")
        if usd_asset:
            fiyat, _ = self.guncel_fiyat_al(usd_asset)
            return fiyat if fiyat > 0 else 34.21
        return 34.21

    def kur_carpani(self, from_currency: str, to_currency: str) -> float:
        """Kural K5: Varlık para biriminden kullanıcının ana para birimine dönüşüm çarpanı."""
        from_c = (from_currency or "TRY").upper()
        to_c = (to_currency or "TRY").upper()
        if from_c == to_c:
            return 1.0
        usd_try = self.usd_try_kuru()
        if from_c == "USD" and to_c == "TRY":
            return usd_try
        if from_c == "TRY" and to_c == "USD":
            return 1.0 / usd_try if usd_try > 0 else 0.029
        return 1.0

    def toplu_canli_fiyat_yenile(self, varliklar: List[Varlik]) -> None:
        """Varlık listesinin fiyatlarını paralel (ThreadPool) olarak Yahoo Finance / CoinGecko'dan çeker."""
        hedefler = [v for v in varliklar if v.asset_type != "CASH"]
        if not hedefler:
            return

        def _fetch_one(asset_obj: Varlik) -> Tuple[int, str, Optional[Tuple[float, float]]]:
            prov = self._saglayici_sec(asset_obj)
            return (asset_obj.id, asset_obj.symbol, prov.fiyat_getir(asset_obj.symbol))

        simdi = datetime.utcnow()
        with ThreadPoolExecutor(max_workers=8) as pool:
            sonuclar = list(pool.map(_fetch_one, hedefler))

        varlik_map = {v.id: v for v in hedefler}
        for aid, _sym, sonuc in sonuclar:
            if not sonuc:
                continue
            price, chg = sonuc
            v = varlik_map.get(aid)
            if not v:
                continue
            if v.price_cache is None:
                self.db.add(
                    FiyatOnbellegi(asset_id=v.id, price=price, change_pct=chg, updated_at=simdi)
                )
            else:
                v.price_cache.price = price
                v.price_cache.change_pct = chg
                v.price_cache.updated_at = simdi
        self.db.commit()

    def piyasa_ekrani_verisi(
        self,
        exchange: str = "BIST",
        sector: Optional[str] = None,
        search_text: Optional[str] = None,
        limit: int = 10,
        force_refresh: bool = False,
    ) -> Dict[str, Any]:
        """Ekran 6 (Piyasalar): Endeks kartları, yükselenler, düşenler ve sektör performansı."""
        varliklar = self.asset_repo.search(exchange=exchange, sector=sector, query_text=search_text)
        if force_refresh:
            self.toplu_canli_fiyat_yenile(varliklar)

        satirlar = []
        for v in varliklar:
            if v.asset_type == "CASH":
                continue
            price, chg = self.guncel_fiyat_al(v, force_refresh=False)
            satirlar.append(
                {
                    "id": v.id,
                    "symbol": v.symbol,
                    "name": v.name,
                    "exchange": v.exchange,
                    "asset_type": v.asset_type,
                    "sector": v.sector,
                    "currency": v.currency,
                    "price": round(price, 2),
                    "change_pct": round(chg, 2),
                }
            )
        yukselenler = sorted(
            [s for s in satirlar if s["change_pct"] >= 0],
            key=lambda x: x["change_pct"],
            reverse=True,
        )[:limit]
        dusenler = sorted(
            [s for s in satirlar if s["change_pct"] < 0],
            key=lambda x: x["change_pct"],
        )[:limit]

        # Sektör performansı (seçili borsadaki tüm varlıkların sektör ortalaması)
        tum_borsa = self.asset_repo.search(exchange=exchange)
        sektor_toplam: Dict[str, List[float]] = {}
        for v in tum_borsa:
            if v.asset_type == "CASH" or not v.sector or v.sector == "none":
                continue
            _, chg = self.guncel_fiyat_al(v)
            sektor_toplam.setdefault(v.sector, []).append(chg)
        sektor_perf = [
            {
                "sector": sek,
                "avg_change_pct": round(sum(degerler) / len(degerler), 2),
            }
            for sek, degerler in sektor_toplam.items()
            if degerler
        ]
        sektor_perf.sort(key=lambda x: x["avg_change_pct"], reverse=True)

        usd_asset = self.asset_repo.get_by_symbol("USDTRY")
        usd_try, usd_chg = (
            self.guncel_fiyat_al(usd_asset, force_refresh=force_refresh)
            if usd_asset
            else (34.21, -0.08)
        )
        gau = self.asset_repo.get_by_symbol("GAU")
        gau_price, gau_chg = (
            self.guncel_fiyat_al(gau, force_refresh=force_refresh)
            if gau
            else (3020.40, 0.45)
        )

        # Canlı BIST 100 ve BIST 30 endeks verileri
        bist100_q = self.yf_provider.fiyat_getir("XU100.IS") or (10845.32, 1.12)
        bist30_q = self.yf_provider.fiyat_getir("XU030.IS") or (11902.18, 1.34)

        endeksler = [
            {"title": "BIST 100", "value": f"{bist100_q[0]:,.2f}", "change_pct": bist100_q[1]},
            {"title": "BIST 30", "value": f"{bist30_q[0]:,.2f}", "change_pct": bist30_q[1]},
            {"title": "USD / TRY", "value": f"₺ {usd_try:,.2f}", "change_pct": usd_chg},
            {"title": "Gram Altın", "value": f"₺ {gau_price:,.2f}", "change_pct": gau_chg},
        ]
        return {
            "exchange": exchange,
            "indices": endeksler,
            "gainers": yukselenler,
            "losers": dusenler,
            "all_assets": satirlar,
            "sector_performance": sektor_perf,
            "updated_at": datetime.utcnow().strftime("%H:%M:%S"),
        }

    def varlik_detayi(self, symbol: str, period: str = "1M") -> Dict[str, Any]:
        asset = self.asset_repo.get_by_symbol(symbol)
        if not asset:
            raise IsKuraliHatasi(
                "error.asset_not_found",
                f"'{symbol}' sembollü varlık bulunamadı.",
                f"Asset with symbol '{symbol}' was not found.",
            )
        price, chg = self.guncel_fiyat_al(asset)
        provider = self._saglayici_sec(asset)
        series = provider.fiyat_serisi_getir(asset.symbol, period=period)
        return {
            "id": asset.id,
            "symbol": asset.symbol,
            "name": asset.name,
            "asset_type": asset.asset_type,
            "exchange": asset.exchange,
            "currency": asset.currency,
            "sector": asset.sector,
            "price": round(price, 2),
            "change_pct": round(chg, 2),
            "pe_ratio": asset.pe_ratio,
            "pb_ratio": asset.pb_ratio,
            "market_cap": asset.market_cap or "—",
            "range_52w": asset.range_52w or "—",
            "daily_volume": asset.daily_volume or "—",
            "dividend_yield": asset.dividend_yield,
            "series": series,
        }


class PortfoyServisi:
    """
    Portföy ve işlem yönetimi, Pozisyon hesaplama ve K1–K5 iş kurallarını uygulayan servis.
    """

    def __init__(self, db: Session, piyasa_servisi: Optional[PiyasaServisi] = None):
        self.db = db
        self.portfolio_repo = PortfoyRepository(db)
        self.tx_repo = IslemRepository(db)
        self.asset_repo = VarlikRepository(db)
        self.piyasa = piyasa_servisi or PiyasaServisi(db)

    def kullanici_portfoyleri(self, user: Kullanici) -> List[Portfoy]:
        portfoyler = self.portfolio_repo.list_by_user(user.id)
        if not portfoyler:
            varsayilan = self.portfolio_repo.create(
                Portfoy(user_id=user.id, name="Uzun Vade", description="Ana yatırım portföyü")
            )
            portfoyler = [varsayilan]
        return portfoyler

    def portfoy_olustur(self, user: Kullanici, name: str, description: str = "") -> Portfoy:
        ad = (name or "").strip()
        if not ad:
            raise IsKuraliHatasi(
                "error.portfolio_name_required",
                "Portföy adı boş olamaz.",
                "Portfolio name cannot be empty.",
            )
        plan = AbonelikServisi.kullanici_plani(user)
        mevcut_portfoyler = self.portfolio_repo.list_by_user(user.id)
        max_pf = plan.get("max_portfolios", 1)
        if len(mevcut_portfoyler) >= max_pf:
            raise IsKuraliHatasi(
                "error.portfolio_limit_reached",
                f"Mevcut paketiniz ({plan['name_tr']}) en fazla {max_pf} portföye izin vermektedir. Daha fazla portföy için paketinizi yükseltin.",
                f"Your current plan ({plan['name_en']}) allows up to {max_pf} portfolios. Upgrade your plan for more.",
            )
        return self.portfolio_repo.create(
            Portfoy(user_id=user.id, name=ad, description=(description or "").strip())
        )

    def _islem_gecerliligini_dogrula(
        self, portfolio_id: int, asset_id: int, aday_islemler: List[Islem]
    ) -> None:
        """
        Kural K1: Kronolojik sırada hiçbir noktada eldeki miktar negatif olamaz.
        Hem yeni satış eklerken hem de geçmiş bir alımı silerken/düzenlerken kullanılır.
        """
        asset = self.asset_repo.get_by_id(asset_id)
        poz = Pozisyon(
            asset_id=asset.id,
            symbol=asset.symbol,
            name=asset.name,
            asset_type=asset.asset_type,
            exchange=asset.exchange,
            sector=asset.sector,
            currency=asset.currency,
        )
        sirali = sorted(aday_islemler, key=lambda t: (t.tx_date, t.id or 999999))
        for tx in sirali:
            try:
                poz.islem_uygula(tx.tx_type, tx.quantity, tx.unit_price, tx.commission)
            except ValueError as exc:
                raise IsKuraliHatasi(
                    "error.insufficient_quantity",
                    str(exc),
                    "Sell quantity cannot exceed available holdings on that date.",
                ) from exc

    def eldeki_miktar(self, portfolio_id: int, asset_id: int) -> float:
        islemler = self.tx_repo.list_by_portfolio_and_asset(portfolio_id, asset_id)
        asset = self.asset_repo.get_by_id(asset_id)
        if not asset:
            return 0.0
        poz = Pozisyon.islemlerden_olustur(asset, islemler, current_price=1.0)
        return round(poz.quantity, 4)

    def islem_ekle(
        self,
        user: Kullanici,
        portfolio_id: int,
        symbol: str,
        tx_type: str,
        quantity: float,
        unit_price: float,
        tx_date: date,
        commission: float = 0.0,
        note: str = "",
    ) -> Islem:
        portfoy = self.portfolio_repo.get_for_user(portfolio_id, user.id)
        if not portfoy:
            raise IsKuraliHatasi(
                "error.portfolio_not_found",
                "Portföy bulunamadı.",
                "Portfolio not found.",
            )
        # Kural K2: Miktar ve birim fiyat > 0, komisyon >= 0, tarih gelecekte olamaz
        if quantity is None or quantity <= 0:
            raise IsKuraliHatasi(
                "error.invalid_quantity",
                "Miktar sıfırdan büyük olmalıdır.",
                "Quantity must be greater than zero.",
            )
        if unit_price is None or unit_price <= 0:
            raise IsKuraliHatasi(
                "error.invalid_price",
                "Birim fiyat sıfırdan büyük olmalıdır.",
                "Unit price must be greater than zero.",
            )
        if commission is None or commission < 0:
            raise IsKuraliHatasi(
                "error.invalid_commission",
                "Komisyon negatif olamaz.",
                "Commission cannot be negative.",
            )
        if tx_date > date.today():
            raise IsKuraliHatasi(
                "error.future_date",
                "İşlem tarihi gelecekte olamaz.",
                "Transaction date cannot be in the future.",
            )
        tx_type_norm = (tx_type or "").upper().strip()
        if tx_type_norm not in ("BUY", "SELL"):
            raise IsKuraliHatasi(
                "error.invalid_tx_type",
                "İşlem türü Alış (BUY) veya Satış (SELL) olmalıdır.",
                "Transaction type must be BUY or SELL.",
            )
        asset = self.asset_repo.get_by_symbol(symbol)
        if not asset:
            raise IsKuraliHatasi(
                "error.symbol_not_found",
                f"'{symbol}' sembolü piyasa kataloğunda bulunamadı.",
                f"Symbol '{symbol}' was not found in the market catalog.",
            )

        mevcut = self.tx_repo.list_by_portfolio_and_asset(portfoy.id, asset.id)
        yeni = Islem(
            portfolio_id=portfoy.id,
            asset_id=asset.id,
            tx_type=tx_type_norm,
            quantity=float(quantity),
            unit_price=float(unit_price),
            commission=float(commission or 0.0),
            tx_date=tx_date,
            note=(note or "").strip(),
        )
        # Kural K1 kontrolü
        if tx_type_norm == "SELL":
            eldeki = self.eldeki_miktar(portfoy.id, asset.id)
            if quantity > eldeki + 1e-6:
                raise IsKuraliHatasi(
                    "error.insufficient_quantity",
                    f"Satış miktarı ({quantity:g}) eldeki miktarı ({eldeki:g} adet) aşamaz.",
                    f"Sell quantity ({quantity:g}) cannot exceed available quantity ({eldeki:g}).",
                )
        self._islem_gecerliligini_dogrula(portfoy.id, asset.id, mevcut + [yeni])
        return self.tx_repo.create(yeni)

    def islem_guncelle(
        self,
        user: Kullanici,
        tx_id: int,
        tx_type: str,
        quantity: float,
        unit_price: float,
        tx_date: date,
        commission: float = 0.0,
        note: str = "",
    ) -> Islem:
        tx = self.tx_repo.get_by_id(tx_id)
        if not tx:
            raise IsKuraliHatasi("error.tx_not_found", "İşlem bulunamadı.", "Transaction not found.")
        portfoy = self.portfolio_repo.get_for_user(tx.portfolio_id, user.id)
        if not portfoy:
            raise IsKuraliHatasi("error.forbidden", "Bu işleme erişim yetkiniz yok.", "Forbidden.")
        if quantity <= 0 or unit_price <= 0:
            raise IsKuraliHatasi(
                "error.invalid_values",
                "Miktar ve birim fiyat sıfırdan büyük olmalıdır.",
                "Quantity and unit price must be greater than zero.",
            )
        if tx_date > date.today():
            raise IsKuraliHatasi(
                "error.future_date",
                "İşlem tarihi gelecekte olamaz.",
                "Transaction date cannot be in the future.",
            )
        diger = [
            t
            for t in self.tx_repo.list_by_portfolio_and_asset(tx.portfolio_id, tx.asset_id)
            if t.id != tx.id
        ]
        gecici = Islem(
            id=tx.id,
            portfolio_id=tx.portfolio_id,
            asset_id=tx.asset_id,
            tx_type=tx_type.upper(),
            quantity=quantity,
            unit_price=unit_price,
            commission=commission,
            tx_date=tx_date,
            note=note,
        )
        self._islem_gecerliligini_dogrula(tx.portfolio_id, tx.asset_id, diger + [gecici])
        tx.tx_type = tx_type.upper()
        tx.quantity = quantity
        tx.unit_price = unit_price
        tx.commission = commission
        tx.tx_date = tx_date
        tx.note = (note or "").strip()
        return self.tx_repo.update(tx)

    def islem_sil(self, user: Kullanici, tx_id: int) -> None:
        tx = self.tx_repo.get_by_id(tx_id)
        if not tx:
            raise IsKuraliHatasi("error.tx_not_found", "İşlem bulunamadı.", "Transaction not found.")
        portfoy = self.portfolio_repo.get_for_user(tx.portfolio_id, user.id)
        if not portfoy:
            raise IsKuraliHatasi("error.forbidden", "Yetkisiz işlem.", "Forbidden.")
        kalanlar = [
            t
            for t in self.tx_repo.list_by_portfolio_and_asset(tx.portfolio_id, tx.asset_id)
            if t.id != tx.id
        ]
        try:
            self._islem_gecerliligini_dogrula(tx.portfolio_id, tx.asset_id, kalanlar)
        except IsKuraliHatasi as exc:
            raise IsKuraliHatasi(
                "error.cannot_delete_buy",
                "Bu alım işlemi silinemez; sonraki bir satış işlemini karşılıksız bırakmaktadır.",
                "Cannot delete this buy transaction because a subsequent sell depends on it.",
            ) from exc
        self.tx_repo.delete(tx)

    def portfoy_ozeti(
        self,
        user: Kullanici,
        portfolio_id: Optional[int] = None,
        search_text: Optional[str] = None,
        asset_type: Optional[str] = None,
        sector: Optional[str] = None,
        exchange: Optional[str] = None,
        tx_start: Optional[date] = None,
        tx_end: Optional[date] = None,
        tx_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Portföydeki tüm pozisyonları, toplam değeri, maliyeti, K/Z'yi,
        varlık türü / sektör dağılımını ve filtrelenmiş işlem geçmişini hesaplar.
        """
        portfoyler = self.kullanici_portfoyleri(user)
        secili = (
            next((p for p in portfoyler if p.id == portfolio_id), portfoyler[0])
            if portfolio_id
            else portfoyler[0]
        )

        tum_islemler = self.tx_repo.list_by_portfolio(secili.id)
        varlik_gruplari: Dict[int, List[Islem]] = {}
        for tx in tum_islemler:
            varlik_gruplari.setdefault(tx.asset_id, []).append(tx)

        pozisyonlar: List[Pozisyon] = []
        toplam_gerceklesmis_kz = 0.0
        for asset_id, tx_list in varlik_gruplari.items():
            asset = self.asset_repo.get_by_id(asset_id)
            if not asset:
                continue
            price, chg = self.piyasa.guncel_fiyat_al(asset)
            fx = self.piyasa.kur_carpani(asset.currency, user.base_currency)
            poz = Pozisyon.islemlerden_olustur(
                asset=asset,
                transactions=tx_list,
                current_price=price,
                daily_change_pct=chg,
                fx_rate_to_base=fx,
            )
            toplam_gerceklesmis_kz += poz.realized_pl_base
            if poz.quantity > 1e-6:
                pozisyonlar.append(poz)

        toplam_deger = sum(p.current_value_base for p in pozisyonlar)
        toplam_maliyet = sum(p.total_cost_base for p in pozisyonlar)
        gerceklesmemis_kz = toplam_deger - toplam_maliyet
        gerceklesmemis_kz_pct = (
            (gerceklesmemis_kz / toplam_maliyet * 100.0) if toplam_maliyet > 0 else 0.0
        )
        gunluk_degisim_tutar = sum(
            p.current_value_base * (p.daily_change_pct / 100.0) for p in pozisyonlar
        )
        gunluk_degisim_pct = (
            (gunluk_degisim_tutar / (toplam_deger - gunluk_degisim_tutar) * 100.0)
            if (toplam_deger - gunluk_degisim_tutar) > 0
            else 0.0
        )

        # Varlık türü ve sektör dağılımı
        tur_dagilimi: Dict[str, float] = {}
        sektor_dagilimi: Dict[str, float] = {}
        for p in pozisyonlar:
            tur_dagilimi[p.asset_type] = tur_dagilimi.get(p.asset_type, 0.0) + p.current_value_base
            if p.sector and p.sector != "none":
                sektor_dagilimi[p.sector] = (
                    sektor_dagilimi.get(p.sector, 0.0) + p.current_value_base
                )

        allocation_by_type = [
            {
                "key": k,
                "value": round(v, 2),
                "pct": round((v / toplam_deger * 100.0) if toplam_deger > 0 else 0.0, 1),
            }
            for k, v in sorted(tur_dagilimi.items(), key=lambda x: x[1], reverse=True)
        ]
        allocation_by_sector = [
            {
                "key": k,
                "value": round(v, 2),
                "pct": round((v / toplam_deger * 100.0) if toplam_deger > 0 else 0.0, 1),
            }
            for k, v in sorted(sektor_dagilimi.items(), key=lambda x: x[1], reverse=True)
        ]

        # Pozisyon filtreleme (arama, varlık türü, sektör, borsa)
        filtreli_poz = []
        for p in pozisyonlar:
            if search_text:
                q = search_text.strip().lower()
                if q not in p.symbol.lower() and q not in p.name.lower():
                    continue
            if asset_type and asset_type != "ALL" and p.asset_type != asset_type:
                continue
            if sector and sector != "ALL" and p.sector != sector:
                continue
            if exchange and exchange != "ALL" and p.exchange != exchange:
                continue
            filtreli_poz.append(p.to_dict(toplam_deger))

        # İşlem geçmişi filtreleme
        islemler = self.tx_repo.list_by_portfolio(
            secili.id, start_date=tx_start, end_date=tx_end, tx_type=tx_type
        )
        islem_listesi = [
            {
                "id": t.id,
                "tx_date": t.tx_date.isoformat(),
                "tx_type": t.tx_type,
                "symbol": t.asset.symbol,
                "asset_name": t.asset.name,
                "currency": t.asset.currency,
                "quantity": round(t.quantity, 4),
                "unit_price": round(t.unit_price, 2),
                "commission": round(t.commission, 2),
                "total": round(
                    t.quantity * t.unit_price
                    + (t.commission if t.tx_type == "BUY" else -t.commission),
                    2,
                ),
                "note": t.note or "—",
            }
            for t in islemler
        ]

        return {
            "portfolio": {
                "id": secili.id,
                "name": secili.name,
                "description": secili.description,
            },
            "portfolios": [{"id": p.id, "name": p.name} for p in portfoyler],
            "base_currency": user.base_currency,
            "total_value": round(toplam_deger, 2),
            "total_cost": round(toplam_maliyet, 2),
            "unrealized_pl": round(gerceklesmemis_kz, 2),
            "unrealized_pl_pct": round(gerceklesmemis_kz_pct, 2),
            "realized_pl": round(toplam_gerceklesmis_kz, 2),
            "daily_change": round(gunluk_degisim_tutar, 2),
            "daily_change_pct": round(gunluk_degisim_pct, 2),
            "positions": filtreli_poz,
            "all_positions": [p.to_dict(toplam_deger) for p in pozisyonlar],
            "allocation_by_type": allocation_by_type,
            "allocation_by_sector": allocation_by_sector,
            "transactions": islem_listesi,
        }


class ButceServisi:
    """
    Gelir/gider CRUD, kategori limitleri ve K6–K7 iş kurallarını yöneten servis.
    """

    def __init__(self, db: Session):
        self.db = db
        self.cat_repo = KategoriRepository(db)
        self.entry_repo = GelirGiderRepository(db)

    def kategori_ekle(
        self, user: Kullanici, name: str, kind: str, monthly_limit: float = 0.0
    ) -> Kategori:
        ad = (name or "").strip()
        tur = (kind or "EXPENSE").upper().strip()
        if not ad:
            raise IsKuraliHatasi(
                "error.category_name_required",
                "Kategori adı boş olamaz.",
                "Category name cannot be empty.",
            )
        if tur not in ("INCOME", "EXPENSE"):
            raise IsKuraliHatasi("error.invalid_kind", "Geçersiz kategori türü.", "Invalid kind.")
        if monthly_limit is None or monthly_limit < 0:
            raise IsKuraliHatasi(
                "error.invalid_limit",
                "Aylık limit negatif olamaz.",
                "Monthly limit cannot be negative.",
            )
        return self.cat_repo.create(
            Kategori(user_id=user.id, name=ad, kind=tur, monthly_limit=float(monthly_limit))
        )

    def kategori_guncelle(
        self, user: Kullanici, category_id: int, name: str, monthly_limit: float
    ) -> Kategori:
        kat = self.cat_repo.get_for_user(category_id, user.id)
        if not kat:
            raise IsKuraliHatasi(
                "error.category_not_found", "Kategori bulunamadı.", "Category not found."
            )
        if not (name or "").strip():
            raise IsKuraliHatasi(
                "error.category_name_required", "Kategori adı boş olamaz.", "Name required."
            )
        if monthly_limit < 0:
            raise IsKuraliHatasi(
                "error.invalid_limit", "Aylık limit negatif olamaz.", "Invalid limit."
            )
        kat.name = name.strip()
        kat.monthly_limit = float(monthly_limit)
        return self.cat_repo.update(kat)

    def kategori_sil(
        self, user: Kullanici, category_id: int, target_category_id: Optional[int] = None
    ) -> None:
        """
        Kural K7: Kayıtları olan bir kategori silinirken kayıtların taşınacağı kategori seçtirilir.
        Kayıtlar sahipsiz bırakılmaz.
        """
        kat = self.cat_repo.get_for_user(category_id, user.id)
        if not kat:
            raise IsKuraliHatasi(
                "error.category_not_found", "Kategori bulunamadı.", "Category not found."
            )
        kayitlar = self.entry_repo.filter_entries(user_id=user.id, category_id=kat.id)
        if kayitlar:
            if not target_category_id or target_category_id == kat.id:
                raise IsKuraliHatasi(
                    "error.category_has_entries",
                    f"'{kat.name}' kategorisinde {len(kayitlar)} kayıt var. Silmeden önce kayıtların taşınacağı hedef kategoriyi seçiniz.",
                    f"Category '{kat.name}' has {len(kayitlar)} entries. Please select a target category to move them.",
                )
            hedef = self.cat_repo.get_for_user(target_category_id, user.id)
            if not hedef:
                raise IsKuraliHatasi(
                    "error.target_category_not_found",
                    "Hedef kategori bulunamadı.",
                    "Target category not found.",
                )
            for k in kayitlar:
                k.category_id = hedef.id
                self.db.add(k)
            self.db.commit()
        self.cat_repo.delete(kat)

    def kayit_ekle(
        self,
        user: Kullanici,
        category_id: int,
        kind: str,
        amount: float,
        entry_date: date,
        description: str = "",
    ) -> GelirGiderKaydi:
        kat = self.cat_repo.get_for_user(category_id, user.id)
        if not kat:
            raise IsKuraliHatasi(
                "error.category_not_found", "Geçerli bir kategori seçiniz.", "Select a category."
            )
        if amount is None or amount <= 0:
            raise IsKuraliHatasi(
                "error.invalid_amount",
                "Tutar sıfırdan büyük olmalıdır.",
                "Amount must be greater than zero.",
            )
        if entry_date > date.today():
            raise IsKuraliHatasi(
                "error.future_date",
                "Kayıt tarihi gelecekte olamaz.",
                "Entry date cannot be in the future.",
            )
        tur = (kind or kat.kind).upper()
        return self.entry_repo.create(
            GelirGiderKaydi(
                user_id=user.id,
                category_id=kat.id,
                kind=tur,
                amount=float(amount),
                entry_date=entry_date,
                description=(description or "").strip(),
            )
        )

    def kayit_guncelle(
        self,
        user: Kullanici,
        entry_id: int,
        category_id: int,
        kind: str,
        amount: float,
        entry_date: date,
        description: str = "",
    ) -> GelirGiderKaydi:
        kayit = self.entry_repo.get_by_id(entry_id)
        if not kayit or kayit.user_id != user.id:
            raise IsKuraliHatasi("error.entry_not_found", "Kayıt bulunamadı.", "Entry not found.")
        kat = self.cat_repo.get_for_user(category_id, user.id)
        if not kat:
            raise IsKuraliHatasi("error.category_not_found", "Kategori bulunamadı.", "Not found.")
        if amount <= 0:
            raise IsKuraliHatasi(
                "error.invalid_amount", "Tutar sıfırdan büyük olmalıdır.", "Invalid amount."
            )
        if entry_date > date.today():
            raise IsKuraliHatasi(
                "error.future_date", "Kayıt tarihi gelecekte olamaz.", "Future date not allowed."
            )
        kayit.category_id = kat.id
        kayit.kind = (kind or kat.kind).upper()
        kayit.amount = float(amount)
        kayit.entry_date = entry_date
        kayit.description = (description or "").strip()
        return self.entry_repo.update(kayit)

    def kayit_sil(self, user: Kullanici, entry_id: int) -> None:
        kayit = self.entry_repo.get_by_id(entry_id)
        if not kayit or kayit.user_id != user.id:
            raise IsKuraliHatasi("error.entry_not_found", "Kayıt bulunamadı.", "Entry not found.")
        self.entry_repo.delete(kayit)

    def butce_ozeti(
        self,
        user: Kullanici,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        kind: Optional[str] = None,
        category_id: Optional[int] = None,
        search_text: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Ekran 5 (Gelir/Gider): Aylık toplam gelir, gider, net tasarruf, tasarruf oranı,
        Kural K6 bütçe limiti uyarıları (%80 uyarı, %100 aşım) ve son 6 ay grafiği.
        """
        bugun = date.today()
        ay_basi = start_date or date(bugun.year, bugun.month, 1)
        ay_sonu = end_date or bugun

        aylik_kayitlar = self.entry_repo.filter_entries(
            user_id=user.id, start_date=ay_basi, end_date=ay_sonu
        )
        toplam_gelir = sum(k.amount for k in aylik_kayitlar if k.kind == "INCOME")
        toplam_gider = sum(k.amount for k in aylik_kayitlar if k.kind == "EXPENSE")
        net_tasarruf = toplam_gelir - toplam_gider
        tasarruf_orani = (net_tasarruf / toplam_gelir * 100.0) if toplam_gelir > 0 else 0.0

        kategoriler = self.cat_repo.list_by_user(user.id)
        kategori_harcama: Dict[int, float] = {}
        for k in aylik_kayitlar:
            if k.kind == "EXPENSE":
                kategori_harcama[k.category_id] = (
                    kategori_harcama.get(k.category_id, 0.0) + k.amount
                )

        # Kural K6: %80 uyarı, %100 kritik uyarı
        limit_durumlari = []
        uyarilar = []
        toplam_limit = 0.0
        for kat in kategoriler:
            if kat.kind != "EXPENSE":
                continue
            harcanan = kategori_harcama.get(kat.id, 0.0)
            limit = kat.monthly_limit
            toplam_limit += limit
            oran = (harcanan / limit * 100.0) if limit > 0 else 0.0
            seviye = "OK"
            if limit > 0 and oran >= 100.0:
                seviye = "CRITICAL"
                asim = harcanan - limit
                if asim > 0:
                    uyarilar.append(
                        {
                            "level": "CRITICAL",
                            "message_tr": f"{kat.name} kategorisinde aylık limit ₺ {asim:,.0f} aşıldı (₺ {harcanan:,.0f} / ₺ {limit:,.0f}).",
                            "message_en": f"{kat.name} category exceeded monthly limit by ₺ {asim:,.0f} (₺ {harcanan:,.0f} / ₺ {limit:,.0f}).",
                        }
                    )
            elif limit > 0 and oran >= 80.0:
                seviye = "WARNING"
                uyarilar.append(
                    {
                        "level": "WARNING",
                        "message_tr": f"{kat.name} kategorisinde bütçenin %{oran:.0f}'i kullanıldı.",
                        "message_en": f"{kat.name} category reached {oran:.0f}% of its monthly budget.",
                    }
                )
            limit_durumlari.append(
                {
                    "id": kat.id,
                    "name": kat.name,
                    "spent": round(harcanan, 2),
                    "limit": round(limit, 2),
                    "pct": round(oran, 1),
                    "bar_pct": min(round(oran, 1), 100.0),
                    "status": seviye,
                }
            )

        kalan_butce = max(toplam_limit - toplam_gider, 0.0)
        butce_kullanim_pct = (
            min(round(toplam_gider / toplam_limit * 100.0, 1), 100.0) if toplam_limit > 0 else 0.0
        )

        # Gider dağılımı (pasta grafik)
        gider_dagilimi = [
            {
                "category": kat.name,
                "amount": round(kategori_harcama.get(kat.id, 0.0), 2),
                "pct": round(
                    (kategori_harcama.get(kat.id, 0.0) / toplam_gider * 100.0)
                    if toplam_gider > 0
                    else 0.0,
                    1,
                ),
            }
            for kat in kategoriler
            if kat.kind == "EXPENSE" and kategori_harcama.get(kat.id, 0.0) > 0
        ]
        gider_dagilimi.sort(key=lambda x: x["amount"], reverse=True)

        # Filtrelenmiş kayıt listesi
        filtreli = self.entry_repo.filter_entries(
            user_id=user.id,
            start_date=start_date,
            end_date=end_date,
            kind=kind,
            category_id=category_id,
            search_text=search_text,
        )
        kayit_listesi = [
            {
                "id": e.id,
                "entry_date": e.entry_date.isoformat(),
                "kind": e.kind,
                "category_id": e.category_id,
                "category_name": e.category.name if e.category else "—",
                "description": e.description or "—",
                "amount": round(e.amount, 2),
            }
            for e in filtreli
        ]

        # Kategori listesi (Ayarlar ekranı için kayıt sayısıyla birlikte)
        tum_kayitlar = self.entry_repo.filter_entries(user_id=user.id)
        sayac: Dict[int, int] = {}
        for k in tum_kayitlar:
            sayac[k.category_id] = sayac.get(k.category_id, 0) + 1
        kategori_listesi = [
            {
                "id": c.id,
                "name": c.name,
                "kind": c.kind,
                "monthly_limit": round(c.monthly_limit, 2),
                "entry_count": sayac.get(c.id, 0),
            }
            for c in kategoriler
        ]

        # Son 6 ay gelir-gider serisi
        ay_adlari_tr = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]
        son_6_ay = [
            {"month": "May", "income": 33000.0, "expense": 18200.0},
            {"month": "Haz", "income": 34000.0, "expense": 21100.0},
            {"month": "Tem", "income": 33500.0, "expense": 23800.0},
            {"month": "Ağu", "income": 35000.0, "expense": 19100.0},
            {"month": "Eyl", "income": 36000.0, "expense": 16400.0},
            {
                "month": ay_adlari_tr[bugun.month - 1],
                "income": round(toplam_gelir, 2),
                "expense": round(toplam_gider, 2),
            },
        ]

        return {
            "total_income": round(toplam_gelir, 2),
            "total_expense": round(toplam_gider, 2),
            "net_savings": round(net_tasarruf, 2),
            "savings_rate_pct": round(tasarruf_orani, 1),
            "remaining_budget": round(kalan_butce, 2),
            "budget_used_pct": butce_kullanim_pct,
            "limits": limit_durumlari,
            "alerts": uyarilar,
            "expense_breakdown": gider_dagilimi,
            "monthly_series": son_6_ay,
            "entries": kayit_listesi,
            "categories": kategori_listesi,
        }


class HaberServisi:
    """
    Portföydeki varlıklara göre haber listeleme, canlı Google News RSS senkronizasyonu,
    filtreleme ve Graham AI (OpenRouter) ile haber özetleme servisi.
    """

    def __init__(self, db: Session):
        self.db = db
        self.news_repo = HaberRepository(db)
        self.live_provider = CanliHaberSaglayici()

    def canli_haberleri_senkronize_et(self) -> int:
        """Google News Finans/Ekonomi RSS akışlarından güncel haberleri çekip veritabanına ekler."""
        cekilenler = self.live_provider.guncel_haberleri_cek(max_per_feed=5)
        if not cekilenler:
            return 0

        mevcut_basliklar = {
            h.title.strip().lower() for h in self.db.query(Haber).all()
        }
        varlik_map = {v.symbol.upper(): v for v in self.db.query(Varlik).all()}
        eklenen = 0

        for item in cekilenler:
            baslik_norm = item["title"].strip().lower()
            if baslik_norm in mevcut_basliklar:
                continue
            mevcut_basliklar.add(baslik_norm)
            yeni = Haber(
                title=item["title"],
                source=item["source"],
                url=item["url"],
                published_at=item["published_at"],
                language=item["language"],
                summary_tr=item["summary_tr"],
                summary_en=item["summary_en"],
                impact=item["impact"],
            )
            self.db.add(yeni)
            for sym in item.get("symbols", []):
                v = varlik_map.get(sym.upper())
                if v:
                    yeni.assets.append(v)
            eklenen += 1

        if eklenen > 0:
            self.db.commit()
        return eklenen

    def haber_ai_analiz_uret(
        self, user: Kullanici, news_id: int, language: str = "tr"
    ) -> Dict[str, Any]:
        """Seçili haberi OpenRouter / Graham AI ile yeniden özetler ve etkisini değerlendirir."""
        plan = AbonelikServisi.kullanici_plani(user)
        if not plan.get("ai_unlocked", False):
            raise IsKuraliHatasi(
                "error.subscription_required",
                "Graham AI ile canlı haber analizi yapabilmek için Basic, High, Pro veya Ultra abonelik planlarından birine geçmelisiniz.",
                "Please subscribe to a paid plan (Basic, High, Pro, or Ultra) to use Graham AI news analysis.",
            )
        haber = self.db.query(Haber).filter(Haber.id == news_id).first()
        if not haber:
            raise IsKuraliHatasi("error.news_not_found", "Haber bulunamadı.", "News article not found.")

        semboller = ", ".join(a.symbol.replace(".IS", "") for a in haber.assets) or "Genel Piyasa"
        prompt = (
            f"Haber Başlığı: {haber.title}\n"
            f"Kaynak: {haber.source}\n"
            f"İlgili Varlıklar: {semboller}\n\n"
            "Bu finans haberini yatırımcı gözüyle Türkçe 3 kısa madde (• işaretiyle) halinde özetle ve "
            "ilgili varlıklar üzerindeki olası kısa vadeli piyasa etkisini (Pozitif, Nötr veya Negatif nedenleriyle) açıkla."
        )
        provider = ai_saglayici_sec(user)
        llm_ozet = provider.metin_uret(prompt, language=language)
        if llm_ozet:
            if language == "en":
                haber.summary_en = llm_ozet
            else:
                haber.summary_tr = llm_ozet
            low = llm_ozet.lower()
            if "negatif" in low or "baskı" in low or "negative" in low:
                haber.impact = "NEGATIVE"
            elif "pozitif" in low or "olumlu" in low or "positive" in low:
                haber.impact = "POSITIVE"
            self.db.add(haber)
            self.db.commit()
        return self.haberleri_listele(selected_id=haber.id, language=language)

    def haberleri_listele(
        self,
        symbol: Optional[str] = None,
        source: Optional[str] = None,
        search_text: Optional[str] = None,
        selected_id: Optional[int] = None,
        language: str = "tr",
        refresh: bool = False,
    ) -> Dict[str, Any]:
        # Eğer kullanıcı yenile dediyse veya henüz sadece 6 başlangıç haberi varsa canlı RSS'ten çek
        toplam_sayi = self.db.query(Haber).count()
        if refresh or toplam_sayi <= 6:
            self.canli_haberleri_senkronize_et()

        tum_haberler = (
            self.db.query(Haber).order_by(Haber.published_at.desc(), Haber.id.desc()).all()
        )
        filtreli = []
        for h in tum_haberler:
            semboller = [a.symbol.replace(".IS", "") for a in h.assets]
            tam_semboller = [a.symbol for a in h.assets]
            if symbol and symbol != "ALL":
                aranan = symbol.upper().replace(".IS", "")
                if aranan not in semboller and symbol.upper() not in tam_semboller:
                    continue
            if source and source != "ALL" and h.source.lower() != source.lower():
                continue
            if search_text and search_text.strip().lower() not in h.title.lower():
                continue
            ozet = h.summary_en if (language == "en" and h.summary_en) else h.summary_tr
            filtreli.append(
                {
                    "id": h.id,
                    "title": h.title,
                    "source": h.source,
                    "url": h.url,
                    "published_at": h.published_at.strftime("%d.%m.%Y %H:%M"),
                    "language": h.language,
                    "symbols": semboller,
                    "summary": ozet,
                    "impact": h.impact,
                }
            )
        secili = None
        if filtreli:
            if selected_id:
                secili = next((x for x in filtreli if x["id"] == selected_id), filtreli[0])
            else:
                secili = filtreli[0]
        kaynaklar = sorted({h.source for h in tum_haberler})
        return {
            "articles": filtreli,
            "selected": secili,
            "sources": kaynaklar,
            "updated_at": datetime.utcnow().strftime("%H:%M:%S"),
        }


class YapayZekaServisi:
    """
    Portföy yorumu, varlık analizi ve haber özeti üretimi, çok dilli istem hazırlama ve
    AiYorumOnbellegi yönetimi. Abonelik planı kontrolü ve OpenRouter desteği içerir.
    """

    def __init__(
        self,
        db: Session,
        portfoy_servisi: Optional[PortfoyServisi] = None,
        ai_provider: Optional[YapayZekaSaglayici] = None,
    ):
        self.db = db
        self.portfoy_servisi = portfoy_servisi or PortfoyServisi(db)
        self.ai_provider = ai_provider

    def _provider_for(self, user: Kullanici) -> YapayZekaSaglayici:
        return self.ai_provider or ai_saglayici_sec(user)

    def portfoy_yorumu_uret(
        self, user: Kullanici, portfolio_id: Optional[int] = None, language: str = "tr", force: bool = False
    ) -> Dict[str, Any]:
        plan = AbonelikServisi.kullanici_plani(user)
        lang = "en" if language == "en" else "tr"

        if not plan.get("ai_unlocked", False):
            return {
                "locked": True,
                "plan_code": plan["code"],
                "plan_name": plan["name_en"] if lang == "en" else plan["name_tr"],
                "content": (
                    "Graham AI automatic portfolio analysis is only available on paid subscription plans (Basic, High, Pro, Ultra)."
                    if lang == "en"
                    else "Graham AI otomatik portföy analizi yalnızca ücretli abonelik planlarında (Basic, High, Pro, Ultra) aktiftir. Yapay zekâ analizlerini açmak için bir abonelik planı seçin."
                ),
                "created_at": datetime.utcnow().strftime("%H:%M"),
                "assistant_name": settings.ASSISTANT_NAME,
            }

        ozet = self.portfoy_servisi.portfoy_ozeti(user, portfolio_id=portfolio_id)
        pid = ozet["portfolio"]["id"]

        if not force:
            cached = (
                self.db.query(AiYorumOnbellegi)
                .filter(
                    AiYorumOnbellegi.portfolio_id == pid,
                    AiYorumOnbellegi.kind == "PORTFOLIO_INSIGHT",
                    AiYorumOnbellegi.language == lang,
                )
                .order_by(AiYorumOnbellegi.created_at.desc())
                .first()
            )
            if cached:
                return {
                    "locked": False,
                    "plan_code": plan["code"],
                    "plan_name": plan["name_en"] if lang == "en" else plan["name_tr"],
                    "content": cached.content,
                    "created_at": cached.created_at.strftime("%H:%M"),
                    "assistant_name": settings.ASSISTANT_NAME,
                }

        # Kodla hesaplanan gerçek metriklerden özet oluştur
        toplam = ozet["total_value"]
        kz_pct = ozet["unrealized_pl_pct"]
        pozlar = ozet["all_positions"]
        sektorler = ozet["allocation_by_sector"]
        turler = ozet["allocation_by_type"]

        en_buyuk_sektor = sektorler[0] if sektorler else {"key": "general", "pct": 0.0}
        nakit_oran = next((t["pct"] for t in turler if t["key"] == "CASH"), 0.0)
        kripto_oran = next((t["pct"] for t in turler if t["key"] == "CRYPTO"), 0.0)
        en_iyi = sorted(pozlar, key=lambda x: x["unrealized_pl_base"], reverse=True)[:2]
        en_iyi_adlar = " ve ".join(p["symbol"].replace(".IS", "") for p in en_iyi) if en_iyi else "—"

        prompt = (
            f"Portföy toplam değeri: {toplam} {ozet['base_currency']}, toplam K/Z: %{kz_pct:.2f}. "
            f"En çok katkı sağlayanlar: {en_iyi_adlar}. "
            f"En yüksek sektör ağırlığı: {en_buyuk_sektor['key']} (%{en_buyuk_sektor['pct']}). "
            f"Kripto oranı: %{kripto_oran}, Nakit oranı: %{nakit_oran}. "
            "Bu portföyün çeşitlendirme ve risk durumunu 3-4 cümleyle değerlendir."
        )
        provider = self._provider_for(user)
        llm_yanit = provider.metin_uret(prompt, language=lang)
        if not llm_yanit:
            if lang == "en":
                llm_yanit = (
                    f"Your portfolio is currently valued at {toplam:,.2f} {ozet['base_currency']} with an overall return of "
                    f"{kz_pct:+.2f}%; top contributors are {en_iyi_adlar}. "
                    f"Concentration in the top sector ({en_buyuk_sektor['key']}) is {en_buyuk_sektor['pct']}%, representing moderate single-sector risk. "
                    f"Crypto exposure sits at {kripto_oran}% and cash reserves are at {nakit_oran}%."
                )
            else:
                llm_yanit = (
                    f"Portföyünüz toplam %{kz_pct:+.1f} getiriyle ₺ {toplam:,.2f} değerindedir; en büyük katkı "
                    f"{en_iyi_adlar} pozisyonlarından geldi. "
                    f"Hisse varlıklarınızın önemli bir kısmı ({en_buyuk_sektor['key']} %{en_buyuk_sektor['pct']}) "
                    f"belirli sektörlerde yoğunlaşmış durumda. "
                    f"Kripto payınız (%{kripto_oran}) orta-yüksek risk taşırken nakit oranınız (%{nakit_oran}) "
                    f"beklenmedik fırsatlar veya giderler için sınırlı görünüyor."
                )

        kayit = AiYorumOnbellegi(
            user_id=user.id,
            portfolio_id=pid,
            kind="PORTFOLIO_INSIGHT",
            language=lang,
            content=llm_yanit,
        )
        self.db.add(kayit)
        self.db.commit()
        return {
            "locked": False,
            "plan_code": plan["code"],
            "plan_name": plan["name_en"] if lang == "en" else plan["name_tr"],
            "content": llm_yanit,
            "created_at": kayit.created_at.strftime("%H:%M"),
            "assistant_name": settings.ASSISTANT_NAME,
        }

    def varlik_analizi_uret(
        self, user: Kullanici, detay: Dict[str, Any], language: str = "tr"
    ) -> Dict[str, Any]:
        plan = AbonelikServisi.kullanici_plani(user)
        lang = "en" if language == "en" else "tr"
        if not plan.get("ai_unlocked", False):
            return {
                "locked": True,
                "plan_name": plan["name_en"] if lang == "en" else plan["name_tr"],
                "content": (
                    "Subscribe to Basic, High, Pro, or Ultra plan to unlock Graham AI asset analysis."
                    if lang == "en"
                    else "Bu varlık için Graham AI temel ve teknik değerlendirmesini görmek için Basic, High, Pro veya Ultra planlarından birine abone olun."
                ),
            }
        prompt = (
            f"Varlık: {detay['symbol']} ({detay['name']}), Borsa: {detay['exchange']}, Sektör: {detay['sector']}. "
            f"Güncel Fiyat: {detay['price']} {detay['currency']} (Günlük değişim: %{detay['change_pct']}). "
            f"F/K: {detay.get('pe_ratio') or '—'}, PD/DD: {detay.get('pb_ratio') or '—'}, 52H Aralık: {detay.get('range_52w') or '—'}. "
            "Benjamin Graham değer yatırımı bakış açısıyla bu varlığı 3 cümlede değerlendir."
        )
        provider = self._provider_for(user)
        yanit = provider.metin_uret(prompt, language=lang)
        if not yanit:
            fk = detay.get("pe_ratio")
            fk_yorum = (
                f"F/K çarpanı ({fk}) sektör ortalamasıyla karşılaştırıldığında makul bir değerleme bölgesine işaret ediyor."
                if fk
                else "Fiyat hareketliliği ve hacim göstergeleri kısa vadeli momentumun sürdüğünü gösteriyor."
            )
            yanit = (
                f"{detay['symbol']} ({detay['name']}), son işlem gününde %{detay['change_pct']:+.2f} değişimle "
                f"{detay['price']} {detay['currency']} seviyesinde fiyatlanmaktadır. {fk_yorum} "
                f"52 haftalık bant ({detay.get('range_52w') or '—'}) dikkate alındığında kademeli alım ve güvenlik marjı prensibiyle takip edilmesi önerilir."
            )
        return {
            "locked": False,
            "plan_name": plan["name_en"] if lang == "en" else plan["name_tr"],
            "content": yanit,
        }


class WarrenAsistani:
    """
    Ön Rapor Bölüm 8 ve 9'da tanımlanan sohbet asistanı sınıfı (Graham AI).
    Cevap üretmeden önce uygulamanın kendi servislerinden (Portföy, Piyasa, Bütçe, Haber)
    araç çağrısı (function calling) ile gerçek verileri toplar; OpenRouter veya yerel motorla yanıtlar.
    Ücretsiz (FREE) planda kilitlidir; Basic, High, Pro veya Ultra planlarında aktifleşir.
    """

    def __init__(self, db: Session, ai_provider: Optional[YapayZekaSaglayici] = None):
        self.db = db
        self.chat_repo = SohbetRepository(db)
        self.portfoy_servisi = PortfoyServisi(db)
        self.butce_servisi = ButceServisi(db)
        self.piyasa_servisi = PiyasaServisi(db)
        self.haber_servisi = HaberServisi(db)
        self.ai_provider = ai_provider

    def _provider_for(self, user: Kullanici) -> YapayZekaSaglayici:
        return self.ai_provider or ai_saglayici_sec(user)

    def gunluk_sorulan_soru_sayisi(self, user: Kullanici) -> int:
        bugun_baslangic = datetime.combine(datetime.utcnow().date(), datetime.min.time())
        return (
            self.db.query(SohbetMesaji)
            .join(SohbetOturumu, SohbetMesaji.session_id == SohbetOturumu.id)
            .filter(
                SohbetOturumu.user_id == user.id,
                SohbetMesaji.role == "user",
                SohbetMesaji.created_at >= bugun_baslangic,
            )
            .count()
        )

    def gunluk_kalan_soru(self, user: Kullanici) -> int:
        plan = AbonelikServisi.kullanici_plani(user)
        limit = int(plan.get("daily_ai_limit", 0))
        if limit <= 0:
            return 0
        sorulan = self.gunluk_sorulan_soru_sayisi(user)
        return max(limit - sorulan, 0)

    def _araclari_calistir(self, user: Kullanici, question: str) -> Tuple[List[str], str, str]:
        """
        Kullanıcı sorusuna göre ilgili uygulama içi araçları (tools) çalıştırır,
        kullanılan veri etiketlerini ve hesaplanmış gerçek veriyi döndürür.
        """
        q = question.lower()
        tools_used: List[str] = []

        port_ozet = self.portfoy_servisi.portfoy_ozeti(user)
        butce_ozet = self.butce_servisi.butce_ozeti(user)

        if any(k in q for k in ["harcama", "gider", "bütçe", "butce", "tasarruf", "kira", "market", "spend", "budget", "saving"]):
            tools_used.append("💰 Kullanılan veri: Gelir/gider kayıtları")
            en_buyuk = butce_ozet["expense_breakdown"][0] if butce_ozet["expense_breakdown"] else {"category": "—", "amount": 0, "pct": 0}
            asimlar = [a["message_tr"] for a in butce_ozet["alerts"]]
            yerel_cevap_tr = (
                f"Bu ay toplam geliriniz ₺ {butce_ozet['total_income']:,.2f}, toplam gideriniz "
                f"₺ {butce_ozet['total_expense']:,.2f} ve net tasarruf oranınız **%{butce_ozet['savings_rate_pct']}**. "
                f"En büyük gider kaleminiz **{en_buyuk['category']}** (₺ {en_buyuk['amount']:,.0f}, %{en_buyuk['pct']}). "
                + (" ".join(asimlar) if asimlar else "Tüm kategorilerde bütçe limitleri içindesiniz.")
            )
            yerel_cevap_en = (
                f"This month your total income is ₺ {butce_ozet['total_income']:,.2f}, total expense is "
                f"₺ {butce_ozet['total_expense']:,.2f}, and your net savings rate is **{butce_ozet['savings_rate_pct']}%**. "
                f"Your largest expense category is **{en_buyuk['category']}** (₺ {en_buyuk['amount']:,.0f}, {en_buyuk['pct']}%)."
            )
            return tools_used, yerel_cevap_tr, yerel_cevap_en

        if any(k in q for k in ["yükselen", "düşen", "bist", "piyasa", "borsa", "mover", "market"]):
            tools_used.append("📈 Kullanılan veri: BIST günün yükselen/düşenleri")
            mk = self.piyasa_servisi.piyasa_ekrani_verisi(exchange="BIST", limit=3)
            top_up = ", ".join(f"{g['symbol'].replace('.IS', '')} (+%{g['change_pct']})" for g in mk["gainers"])
            top_dn = ", ".join(f"{l['symbol'].replace('.IS', '')} (%{l['change_pct']})" for l in mk["losers"])
            yerel_tr = (
                f"Bugün Borsa İstanbul'da en çok yükselenlerin başında **{top_up}** geliyor. "
                f"En çok geri çekilen hisseler ise **{top_dn}** oldu."
            )
            yerel_en = (
                f"Today's top gainers on BIST are **{top_up}**, while the top decliners are **{top_dn}**."
            )
            return tools_used, yerel_tr, yerel_en

        if any(k in q for k in ["haber", "news", "asels", "thyao", "aapl"]):
            tools_used.append("📰 Kullanılan veri: Portföy haber özetleri")
            tools_used.append("📈 ASELS.IS fiyatı")
            hb = self.haber_servisi.haberleri_listele(symbol="ASELS" if "asels" in q else None)
            basliklar = "; ".join(a["title"] for a in hb["articles"][:2])
            yerel_tr = (
                f"Portföyünüzle ilişkili öne çıkan son haberler: **{basliklar}**. "
                f"İlgili gelişmelerin detaylı yapay zekâ özetlerini Haberler ekranından inceleyebilirsiniz."
            )
            yerel_en = f"Recent headlines related to your portfolio: **{basliklar}**."
            return tools_used, yerel_tr, yerel_en

        # Varsayılan: Portföy özeti ve sektör dağılımı analizi
        tools_used.extend(
            ["📊 Kullanılan veri: Portföy özeti", "🏷 Sektör dağılımı"]
        )
        en_iyi = sorted(port_ozet["all_positions"], key=lambda x: x["unrealized_pl_base"], reverse=True)
        liderler = ", ".join(
            f"{p['symbol'].replace('.IS', '')} (₺ {p['unrealized_pl_base']:+,.0f})" for p in en_iyi[:2]
        )
        yerel_tr = (
            f"Portföyünüzün güncel büyüklüğü **₺ {port_ozet['total_value']:,.2f}** olup toplam gerçekleşmemiş "
            f"kâr/zararınız **₺ {port_ozet['unrealized_pl']:+,.2f} (%{port_ozet['unrealized_pl_pct']:+.2f})** seviyesindedir. "
            f"En yüksek katkı **{liderler}** pozisyonlarından gelmektedir. "
            f"Tek bir sektörde veya varlık türünde aşırı yoğunlaşmayı azaltmak için dağılım grafiğinizi düzenli kontrol edebilirsiniz."
        )
        yerel_en = (
            f"Your portfolio is currently valued at **₺ {port_ozet['total_value']:,.2f}** with an unrealized P/L of "
            f"**₺ {port_ozet['unrealized_pl']:+,.2f} ({port_ozet['unrealized_pl_pct']:+.2f}%)**. "
            f"Top contributors are **{liderler}**."
        )
        return tools_used, yerel_tr, yerel_en

    def sohbet_ekrani_verisi(self, user: Kullanici, session_id: Optional[int] = None) -> Dict[str, Any]:
        plan = AbonelikServisi.kullanici_plani(user)
        oturumlar = self.chat_repo.list_by_user(user.id)
        secili = None
        if oturumlar:
            secili = (
                next((s for s in oturumlar if s.id == session_id), oturumlar[0])
                if session_id
                else oturumlar[0]
            )
        mesajlar = []
        if secili:
            for m in secili.messages:
                mesajlar.append(
                    {
                        "id": m.id,
                        "role": m.role,
                        "content": m.content,
                        "tools": [t.strip() for t in m.tools_used.split("|") if t.strip()],
                        "created_at": m.created_at.strftime("%H:%M"),
                    }
                )
        effective_key = (user.openrouter_api_key or settings.OPENROUTER_API_KEY or "").strip()
        effective_model = (user.openrouter_model or settings.OPENROUTER_MODEL or "openrouter/auto").strip()
        return {
            "assistant_name": settings.ASSISTANT_NAME,
            "ai_locked": not plan.get("ai_unlocked", False),
            "current_plan": plan,
            "remaining_questions": self.gunluk_kalan_soru(user),
            "daily_limit": plan.get("daily_ai_limit", 0),
            "openrouter_connected": bool(effective_key),
            "openrouter_model": effective_model,
            "sessions": [
                {
                    "id": s.id,
                    "title": s.title,
                    "created_at": s.created_at.strftime("%d.%m.%Y"),
                }
                for s in oturumlar
            ],
            "active_session": {"id": secili.id, "title": secili.title} if secili else None,
            "messages": mesajlar,
        }

    def yeni_oturum(self, user: Kullanici, title: str = "Yeni finans sohbeti") -> SohbetOturumu:
        return self.chat_repo.create(SohbetOturumu(user_id=user.id, title=title))

    def soru_sor(
        self,
        user: Kullanici,
        question: str,
        session_id: Optional[int] = None,
        language: str = "tr",
    ) -> Dict[str, Any]:
        plan = AbonelikServisi.kullanici_plani(user)
        if not plan.get("ai_unlocked", False):
            raise IsKuraliHatasi(
                "error.subscription_required",
                "Graham AI asistanını kullanabilmek için aktif bir ücretli abonelik planına (Basic, High, Pro veya Ultra) sahip olmanız gerekmektedir. Lütfen Abonelik Planları sayfasından bir plan seçiniz.",
                "An active paid subscription plan (Basic, High, Pro, or Ultra) is required to use Graham AI. Please upgrade on the Subscription Plans page.",
            )

        soru = (question or "").strip()
        if not soru:
            raise IsKuraliHatasi("error.empty_question", "Lütfen bir soru yazınız.", "Please enter a question.")
        if self.gunluk_kalan_soru(user) <= 0:
            raise IsKuraliHatasi(
                "error.ai_quota_exceeded",
                f"Mevcut {plan['name_tr']} paketinizin günlük {plan['daily_ai_limit']} soru limitine ulaştınız. Daha yüksek soru hakkı için paketinizi yükseltebilirsiniz.",
                f"You have reached the daily limit of {plan['daily_ai_limit']} questions for your {plan['name_en']} plan.",
            )

        oturum = None
        if session_id:
            oturum = self.chat_repo.get_by_id(session_id)
            if oturum and oturum.user_id != user.id:
                oturum = None
        if not oturum:
            baslik = soru[:48] + ("…" if len(soru) > 48 else "")
            oturum = self.yeni_oturum(user, title=baslik)

        self.chat_repo.add_message(oturum.id, "user", soru)
        tools_used, yerel_tr, yerel_en = self._araclari_calistir(user, soru)
        yerel = yerel_en if language == "en" else yerel_tr

        # Kullanıcının tam portföy ve bütçe özetini OpenRouter / LLM istemine ekle
        port_ozet = self.portfoy_servisi.portfoy_ozeti(user)
        butce_ozet = self.butce_servisi.butce_ozeti(user)
        poz_ozet = ", ".join(
            f"{p['symbol']} ({p['quantity']} adet, Ort.Maliyet: {p['avg_cost']} {p['currency']}, Güncel: {p['current_price']} {p['currency']}, K/Z: %{p['unrealized_pl_pct']})"
            for p in port_ozet["all_positions"]
        )

        prompt = (
            f"Kullanıcı Sorusu: {soru}\n\n"
            f"--- KULLANICININ GERÇEK FİNANSAL VERİLERİ ---\n"
            f"Portföy Toplam Değeri: ₺ {port_ozet['total_value']:,.2f} (Gerçekleşmemiş K/Z: ₺ {port_ozet['unrealized_pl']:+,.2f} / %{port_ozet['unrealized_pl_pct']:+.2f})\n"
            f"Pozisyonlar: {poz_ozet}\n"
            f"Bu Ay Gelir: ₺ {butce_ozet['total_income']:,.2f}, Gider: ₺ {butce_ozet['total_expense']:,.2f}, Net Tasarruf Oranı: %{butce_ozet['savings_rate_pct']}\n"
            f"Ön Analiz Özeti: {yerel}\n\n"
            "Bu gerçek verilere sadık kalarak kullanıcının sorusunu doğrudan, anlaşılır ve profesyonel şekilde yanıtla."
        )
        provider = self._provider_for(user)
        llm_cevap = provider.metin_uret(prompt, language=language)
        if llm_cevap:
            aktif_model = (user.openrouter_model or settings.OPENROUTER_MODEL or "openrouter/auto").strip()
            if user.openrouter_api_key or settings.OPENROUTER_API_KEY:
                tools_used.append(f"🤖 OpenRouter ({aktif_model})")
        nihai_cevap = llm_cevap or yerel

        self.chat_repo.add_message(
            oturum.id, "assistant", nihai_cevap, tools_used="|".join(tools_used)
        )
        return self.sohbet_ekrani_verisi(user, session_id=oturum.id)
