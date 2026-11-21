"""
F4E REST API Uç Noktaları (FastAPI Router).
Java Web arayüzü (ve ileride mobil uygulama) bu uç noktaları çağırır.
"""
from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.entities import Kullanici
from app.repositories.repositories import KullaniciRepository, VarlikRepository
from app.services.seed import OrnekVeriServisi
from app.services.services import (
    AbonelikServisi,
    ButceServisi,
    HaberServisi,
    IsKuraliHatasi,
    KimlikDogrulamaServisi,
    PiyasaServisi,
    PortfoyServisi,
    WarrenAsistani,
    YapayZekaServisi,
)

router = APIRouter(prefix="/api/v1")


# -------------------- İstek Şemaları (Pydantic) --------------------
class LoginRequest(BaseModel):
    email: str
    password: str


class RegisterRequest(BaseModel):
    full_name: str
    email: str
    password: str
    password_confirm: str
    preferred_language: str = "tr"
    base_currency: str = "TRY"


class PortfolioCreateRequest(BaseModel):
    name: str
    description: str = ""


class TransactionRequest(BaseModel):
    portfolio_id: int
    symbol: str
    tx_type: str
    quantity: float
    unit_price: float
    tx_date: date
    commission: float = 0.0
    note: str = ""


class TransactionUpdateRequest(BaseModel):
    tx_type: str
    quantity: float
    unit_price: float
    tx_date: date
    commission: float = 0.0
    note: str = ""


class BudgetEntryRequest(BaseModel):
    category_id: int
    kind: str
    amount: float
    entry_date: date
    description: str = ""


class CategoryRequest(BaseModel):
    name: str
    kind: str = "EXPENSE"
    monthly_limit: float = 0.0


class ProfileUpdateRequest(BaseModel):
    full_name: str
    email: str
    preferred_language: str = "tr"
    base_currency: str = "TRY"


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str
    new_password_confirm: str


class ChatQuestionRequest(BaseModel):
    question: str
    session_id: Optional[int] = None


class SubscribePlanRequest(BaseModel):
    plan_code: str
    billing_cycle: str = "MONTHLY"
    card_number: str = "4543600000004242"


class OpenRouterSettingsRequest(BaseModel):
    api_key: str = ""
    model: str = "openrouter/auto"


def _serialize_user(user: Kullanici) -> dict:
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "preferred_language": user.preferred_language,
        "base_currency": user.base_currency,
        "subscription_plan": getattr(user, "subscription_plan", "FREE") or "FREE",
        "billing_cycle": getattr(user, "billing_cycle", "MONTHLY") or "MONTHLY",
    }


# -------------------- Yardımcı Kimlik Doğrulama --------------------
def _get_lang(accept_language: Optional[str] = Header(default="tr")) -> str:
    if accept_language and accept_language.lower().startswith("en"):
        return "en"
    return "tr"


def get_current_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> Kullanici:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail={"code": "error.unauthorized", "message": "Oturum açmanız gerekiyor."})
    token = authorization.replace("Bearer ", "").strip()
    user = KimlikDogrulamaServisi(db).token_coz(token)
    if not user:
        raise HTTPException(status_code=401, detail={"code": "error.invalid_token", "message": "Geçersiz veya süresi dolmuş oturum."})
    return user


def _raise_rule_error(exc: IsKuraliHatasi, lang: str = "tr"):
    raise HTTPException(
        status_code=400,
        detail={"code": exc.code, "message": exc.get_message(lang)},
    )


# -------------------- 1. Kimlik Doğrulama (Ekran 1) --------------------
@router.post("/auth/login")
def login(req: LoginRequest, db: Session = Depends(get_db), lang: str = Depends(_get_lang)):
    try:
        user, token = KimlikDogrulamaServisi(db).giris_yap(req.email, req.password)
        return {
            "token": token,
            "user": _serialize_user(user),
        }
    except IsKuraliHatasi as exc:
        _raise_rule_error(exc, lang)


@router.post("/auth/register")
def register(req: RegisterRequest, db: Session = Depends(get_db), lang: str = Depends(_get_lang)):
    try:
        auth = KimlikDogrulamaServisi(db)
        user = auth.kayit_ol(
            full_name=req.full_name,
            email=req.email,
            password=req.password,
            password_confirm=req.password_confirm,
            preferred_language=req.preferred_language,
            base_currency=req.base_currency,
        )
        token = auth.token_uret(user)
        return {
            "token": token,
            "user": _serialize_user(user),
        }
    except IsKuraliHatasi as exc:
        _raise_rule_error(exc, lang)


@router.get("/auth/me")
def me(user: Kullanici = Depends(get_current_user)):
    return _serialize_user(user)


# -------------------- 2. Ana Panel (Ekran 2) --------------------
@router.get("/dashboard")
def dashboard(
    portfolio_id: Optional[int] = None,
    refresh_ai: bool = False,
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(_get_lang),
):
    port_srv = PortfoyServisi(db)
    butce_srv = ButceServisi(db)
    ai_srv = YapayZekaServisi(db, portfoy_servisi=port_srv)

    port_ozet = port_srv.portfoy_ozeti(user, portfolio_id=portfolio_id)
    butce_ozet = butce_srv.butce_ozeti(user)
    ai_yorum = ai_srv.portfoy_yorumu_uret(
        user, portfolio_id=port_ozet["portfolio"]["id"], language=lang, force=refresh_ai
    )

    # Ana panel uyarıları (bütçe + piyasa + yoğunlaşma)
    uyarilar = list(butce_ozet["alerts"])
    for p in port_ozet["all_positions"]:
        if abs(p["daily_change_pct"]) >= 3.0:
            yon_tr = "yükseldi" if p["daily_change_pct"] > 0 else "geriledi"
            yon_en = "gained" if p["daily_change_pct"] > 0 else "dropped"
            uyarilar.append(
                {
                    "level": "POSITIVE" if p["daily_change_pct"] > 0 else "WARNING",
                    "message_tr": f"{p['symbol'].replace('.IS', '')} bugün %{abs(p['daily_change_pct']):.1f} {yon_tr}.",
                    "message_en": f"{p['symbol'].replace('.IS', '')} {yon_en} {abs(p['daily_change_pct']):.1f}% today.",
                }
            )
    if port_ozet["allocation_by_sector"]:
        en_yo = port_ozet["allocation_by_sector"][0]
        if en_yo["pct"] >= 30.0:
            uyarilar.append(
                {
                    "level": "WARNING",
                    "message_tr": f"Portföyün %{en_yo['pct']:.0f}'i tek sektörde ({en_yo['key']}).",
                    "message_en": f"{en_yo['pct']:.0f}% of the portfolio is concentrated in {en_yo['key']}.",
                }
            )

    # Portföy değer grafiği serisi
    baz = max(port_ozet["total_value"], 10000.0)
    deger_serisi = [
        {"label": "Tem", "value": round(baz * 0.86, 0)},
        {"label": "Ağu", "value": round(baz * 0.91, 0)},
        {"label": "Eyl", "value": round(baz * 0.96, 0)},
        {"label": "Eki", "value": round(baz, 0)},
    ]

    return {
        "portfolio_summary": port_ozet,
        "budget_summary": {
            "remaining_budget": butce_ozet["remaining_budget"],
            "budget_used_pct": butce_ozet["budget_used_pct"],
            "savings_rate_pct": butce_ozet["savings_rate_pct"],
        },
        "ai_insight": ai_yorum,
        "alerts": uyarilar[:6],
        "value_series": deger_serisi,
    }


# -------------------- 3 & 4. Portföyüm ve İşlemler (Ekran 3 & 4) --------------------
@router.get("/portfolios")
def get_portfolio_view(
    portfolio_id: Optional[int] = None,
    q: Optional[str] = None,
    asset_type: Optional[str] = None,
    sector: Optional[str] = None,
    exchange: Optional[str] = None,
    tx_start: Optional[date] = None,
    tx_end: Optional[date] = None,
    tx_type: Optional[str] = None,
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    srv = PortfoyServisi(db)
    data = srv.portfoy_ozeti(
        user=user,
        portfolio_id=portfolio_id,
        search_text=q,
        asset_type=asset_type,
        sector=sector,
        exchange=exchange,
        tx_start=tx_start,
        tx_end=tx_end,
        tx_type=tx_type,
    )
    katalog = VarlikRepository(db).list_all()
    data["catalog"] = [
        {
            "symbol": a.symbol,
            "name": a.name,
            "exchange": a.exchange,
            "sector": a.sector,
            "currency": a.currency,
            "price": a.price_cache.price if a.price_cache else 1.0,
        }
        for a in katalog
    ]
    return data


@router.post("/portfolios")
def create_portfolio(
    req: PortfolioCreateRequest,
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(_get_lang),
):
    try:
        p = PortfoyServisi(db).portfoy_olustur(user, req.name, req.description)
        return {"id": p.id, "name": p.name, "description": p.description}
    except IsKuraliHatasi as exc:
        _raise_rule_error(exc, lang)


@router.get("/portfolios/transactions/{tx_id}")
def get_transaction(
    tx_id: int,
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    srv = PortfoyServisi(db)
    tx = srv.tx_repo.get_by_id(tx_id)
    if not tx or not srv.portfolio_repo.get_for_user(tx.portfolio_id, user.id):
        raise HTTPException(status_code=404, detail={"code": "error.tx_not_found", "message": "İşlem bulunamadı."})
    eldeki = srv.eldeki_miktar(tx.portfolio_id, tx.asset_id)
    return {
        "id": tx.id,
        "portfolio_id": tx.portfolio_id,
        "symbol": tx.asset.symbol,
        "asset_name": tx.asset.name,
        "exchange": tx.asset.exchange,
        "sector": tx.asset.sector,
        "currency": tx.asset.currency,
        "available_qty": eldeki,
        "tx_type": tx.tx_type,
        "quantity": tx.quantity,
        "unit_price": tx.unit_price,
        "commission": tx.commission,
        "tx_date": tx.tx_date.isoformat(),
        "note": tx.note,
    }


@router.post("/portfolios/transactions")
def add_transaction(
    req: TransactionRequest,
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(_get_lang),
):
    try:
        tx = PortfoyServisi(db).islem_ekle(
            user=user,
            portfolio_id=req.portfolio_id,
            symbol=req.symbol,
            tx_type=req.tx_type,
            quantity=req.quantity,
            unit_price=req.unit_price,
            tx_date=req.tx_date,
            commission=req.commission,
            note=req.note,
        )
        return {"id": tx.id, "status": "created"}
    except IsKuraliHatasi as exc:
        _raise_rule_error(exc, lang)


@router.put("/portfolios/transactions/{tx_id}")
def update_transaction(
    tx_id: int,
    req: TransactionUpdateRequest,
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(_get_lang),
):
    try:
        tx = PortfoyServisi(db).islem_guncelle(
            user=user,
            tx_id=tx_id,
            tx_type=req.tx_type,
            quantity=req.quantity,
            unit_price=req.unit_price,
            tx_date=req.tx_date,
            commission=req.commission,
            note=req.note,
        )
        return {"id": tx.id, "status": "updated"}
    except IsKuraliHatasi as exc:
        _raise_rule_error(exc, lang)


@router.delete("/portfolios/transactions/{tx_id}")
def delete_transaction(
    tx_id: int,
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(_get_lang),
):
    try:
        PortfoyServisi(db).islem_sil(user, tx_id)
        return {"status": "deleted"}
    except IsKuraliHatasi as exc:
        _raise_rule_error(exc, lang)


# -------------------- 5. Gelir / Gider (Ekran 5) --------------------
@router.get("/budget")
def get_budget(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    kind: Optional[str] = None,
    category_id: Optional[int] = None,
    q: Optional[str] = None,
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return ButceServisi(db).butce_ozeti(
        user=user,
        start_date=start_date,
        end_date=end_date,
        kind=kind,
        category_id=category_id,
        search_text=q,
    )


@router.post("/budget/entries")
def add_budget_entry(
    req: BudgetEntryRequest,
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(_get_lang),
):
    try:
        e = ButceServisi(db).kayit_ekle(
            user=user,
            category_id=req.category_id,
            kind=req.kind,
            amount=req.amount,
            entry_date=req.entry_date,
            description=req.description,
        )
        return {"id": e.id, "status": "created"}
    except IsKuraliHatasi as exc:
        _raise_rule_error(exc, lang)


@router.put("/budget/entries/{entry_id}")
def update_budget_entry(
    entry_id: int,
    req: BudgetEntryRequest,
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(_get_lang),
):
    try:
        e = ButceServisi(db).kayit_guncelle(
            user=user,
            entry_id=entry_id,
            category_id=req.category_id,
            kind=req.kind,
            amount=req.amount,
            entry_date=req.entry_date,
            description=req.description,
        )
        return {"id": e.id, "status": "updated"}
    except IsKuraliHatasi as exc:
        _raise_rule_error(exc, lang)


@router.delete("/budget/entries/{entry_id}")
def delete_budget_entry(
    entry_id: int,
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(_get_lang),
):
    try:
        ButceServisi(db).kayit_sil(user, entry_id)
        return {"status": "deleted"}
    except IsKuraliHatasi as exc:
        _raise_rule_error(exc, lang)


# -------------------- 6 & 7. Piyasalar ve Varlık Detayı (Ekran 6 & 7) --------------------
@router.get("/markets")
def get_markets(
    exchange: str = "BIST",
    sector: Optional[str] = None,
    q: Optional[str] = None,
    limit: int = Query(default=10, ge=3, le=50),
    refresh: bool = False,
    db: Session = Depends(get_db),
):
    return PiyasaServisi(db).piyasa_ekrani_verisi(
        exchange=exchange, sector=sector, search_text=q, limit=limit, force_refresh=refresh
    )


@router.get("/assets/{symbol}")
def get_asset_detail(
    symbol: str,
    period: str = "1M",
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(_get_lang),
):
    try:
        piyasa = PiyasaServisi(db)
        detay = piyasa.varlik_detayi(symbol, period=period)
        # Kullanıcının portföylerindeki bu varlığa ait pozisyonlar
        port_srv = PortfoyServisi(db, piyasa_servisi=piyasa)
        portfoylerdeki_durum = []
        for p in port_srv.kullanici_portfoyleri(user):
            ozet = port_srv.portfoy_ozeti(user, portfolio_id=p.id)
            for poz in ozet["all_positions"]:
                if poz["symbol"].upper() == detay["symbol"].upper():
                    portfoylerdeki_durum.append(
                        {
                            "portfolio_id": p.id,
                            "portfolio_name": p.name,
                            "quantity": poz["quantity"],
                            "avg_cost": poz["avg_cost"],
                            "current_value": poz["current_value_base"],
                            "unrealized_pl": poz["unrealized_pl_base"],
                        }
                    )
        detay["holdings"] = portfoylerdeki_durum
        detay["news"] = HaberServisi(db).haberleri_listele(symbol=symbol, language=lang)["articles"][:4]
        detay["ai_analysis"] = YapayZekaServisi(db, portfoy_servisi=port_srv).varlik_analizi_uret(
            user=user, detay=detay, language=lang
        )
        return detay
    except IsKuraliHatasi as exc:
        _raise_rule_error(exc, lang)


# -------------------- 8. Haberler (Ekran 8) --------------------
@router.get("/news")
def get_news(
    symbol: Optional[str] = None,
    source: Optional[str] = None,
    q: Optional[str] = None,
    selected_id: Optional[int] = None,
    refresh: bool = False,
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(_get_lang),
):
    data = HaberServisi(db).haberleri_listele(
        symbol=symbol,
        source=source,
        search_text=q,
        selected_id=selected_id,
        language=lang,
        refresh=refresh,
    )
    port_ozet = PortfoyServisi(db).portfoy_ozeti(user)
    data["portfolio_symbols"] = [p["symbol"] for p in port_ozet["all_positions"]]
    data["current_plan"] = AbonelikServisi.kullanici_plani(user)
    return data


@router.post("/news/{news_id}/analyze")
def analyze_news_article(
    news_id: int,
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(_get_lang),
):
    try:
        return HaberServisi(db).haber_ai_analiz_uret(user=user, news_id=news_id, language=lang)
    except IsKuraliHatasi as exc:
        _raise_rule_error(exc, lang)


# -------------------- 9. Finans Asistanı / Warren-Graham AI (Ekran 9) --------------------
@router.get("/chat")
def get_chat(
    session_id: Optional[int] = None,
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return WarrenAsistani(db).sohbet_ekrani_verisi(user, session_id=session_id)


@router.post("/chat/sessions")
def create_chat_session(
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    s = WarrenAsistani(db).yeni_oturum(user)
    return {"id": s.id, "title": s.title}


@router.post("/chat/ask")
def ask_chat(
    req: ChatQuestionRequest,
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(_get_lang),
):
    try:
        return WarrenAsistani(db).soru_sor(
            user=user, question=req.question, session_id=req.session_id, language=lang
        )
    except IsKuraliHatasi as exc:
        _raise_rule_error(exc, lang)


# -------------------- 10. Ayarlar ve Kategori Yönetimi (Ekran 10) --------------------
@router.put("/settings/profile")
def update_profile(
    req: ProfileUpdateRequest,
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(_get_lang),
):
    if not (req.full_name or "").strip() or not (req.email or "").strip():
        _raise_rule_error(
            IsKuraliHatasi(
                "error.empty_fields",
                "Ad soyad ve e-posta boş bırakılamaz.",
                "Full name and email cannot be empty.",
            ),
            lang,
        )
    user.full_name = req.full_name.strip()
    user.email = req.email.strip().lower()
    if req.preferred_language in ("tr", "en"):
        user.preferred_language = req.preferred_language
    if req.base_currency in ("TRY", "USD"):
        user.base_currency = req.base_currency
    KullaniciRepository(db).update(user)
    return _serialize_user(user)


@router.get("/plans")
def get_subscription_plans(
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return AbonelikServisi(db).abonelik_ekrani_verisi(user)


@router.post("/plans/subscribe")
def subscribe_plan(
    req: SubscribePlanRequest,
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(_get_lang),
):
    try:
        data = AbonelikServisi(db).plana_abone_ol(
            user=user,
            plan_code=req.plan_code,
            billing_cycle=req.billing_cycle,
            card_number=req.card_number,
        )
        data["user"] = _serialize_user(user)
        return data
    except IsKuraliHatasi as exc:
        _raise_rule_error(exc, lang)


@router.post("/settings/openrouter")
def save_openrouter_settings(
    req: OpenRouterSettingsRequest,
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return AbonelikServisi(db).openrouter_kaydet(
        user=user, api_key=req.api_key, model=req.model
    )


@router.post("/settings/password")
def change_password(
    req: PasswordChangeRequest,
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(_get_lang),
):
    try:
        KimlikDogrulamaServisi(db).sifre_degistir(
            user, req.current_password, req.new_password, req.new_password_confirm
        )
        return {"status": "password_updated"}
    except IsKuraliHatasi as exc:
        _raise_rule_error(exc, lang)


@router.post("/settings/categories")
def create_category(
    req: CategoryRequest,
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(_get_lang),
):
    try:
        c = ButceServisi(db).kategori_ekle(user, req.name, req.kind, req.monthly_limit)
        return {"id": c.id, "name": c.name}
    except IsKuraliHatasi as exc:
        _raise_rule_error(exc, lang)


@router.put("/settings/categories/{category_id}")
def update_category(
    category_id: int,
    req: CategoryRequest,
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(_get_lang),
):
    try:
        c = ButceServisi(db).kategori_guncelle(user, category_id, req.name, req.monthly_limit)
        return {"id": c.id, "name": c.name}
    except IsKuraliHatasi as exc:
        _raise_rule_error(exc, lang)


@router.delete("/settings/categories/{category_id}")
def delete_category(
    category_id: int,
    target_category_id: Optional[int] = None,
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: str = Depends(_get_lang),
):
    try:
        ButceServisi(db).kategori_sil(user, category_id, target_category_id=target_category_id)
        return {"status": "deleted"}
    except IsKuraliHatasi as exc:
        _raise_rule_error(exc, lang)


@router.post("/settings/seed")
def load_sample_data(
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    OrnekVeriServisi(db).kullanici_icin_ornek_veri_yukle(user)
    return {"status": "sample_data_loaded"}


@router.delete("/settings/account")
def delete_account(
    user: Kullanici = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    KullaniciRepository(db).delete(user)
    return {"status": "account_deleted"}
