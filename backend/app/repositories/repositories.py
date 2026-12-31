from datetime import date
from typing import List, Optional
from sqlalchemy.orm import Session

from app.models.entities import (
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
from app.repositories.base import TemelRepository


class KullaniciRepository(TemelRepository[Kullanici]):
    def __init__(self, db: Session):
        super().__init__(db, Kullanici)

    def get_by_email(self, email: str) -> Optional[Kullanici]:
        return self.db.query(Kullanici).filter(Kullanici.email == email.lower().strip()).first()


class PortfoyRepository(TemelRepository[Portfoy]):
    def __init__(self, db: Session):
        super().__init__(db, Portfoy)

    def list_by_user(self, user_id: int) -> List[Portfoy]:
        return (
            self.db.query(Portfoy)
            .filter(Portfoy.user_id == user_id)
            .order_by(Portfoy.id.asc())
            .all()
        )

    def get_for_user(self, portfolio_id: int, user_id: int) -> Optional[Portfoy]:
        return (
            self.db.query(Portfoy)
            .filter(Portfoy.id == portfolio_id, Portfoy.user_id == user_id)
            .first()
        )


def _arama_norm(metin: str) -> str:
    m = (metin or "").strip().replace("İ", "i").replace("I", "ı").lower()
    donusum = str.maketrans("çğıöşü", "cgiosu")
    return m + " " + m.translate(donusum)


class VarlikRepository(TemelRepository[Varlik]):
    def __init__(self, db: Session):
        super().__init__(db, Varlik)

    def get_by_symbol(self, symbol: str) -> Optional[Varlik]:
        s = (symbol or "").upper().strip()
        bulunan = self.db.query(Varlik).filter(Varlik.symbol == s).first()
        if not bulunan and s and "." not in s:
            bulunan = self.db.query(Varlik).filter(Varlik.symbol == f"{s}.IS").first()
        return bulunan

    def search(
        self,
        exchange: Optional[str] = None,
        sector: Optional[str] = None,
        query_text: Optional[str] = None,
    ) -> List[Varlik]:
        q = self.db.query(Varlik)
        if exchange and exchange != "ALL":
            if exchange == "COMMODITY":
                q = q.filter(Varlik.asset_type == "COMMODITY")
            else:
                q = q.filter(Varlik.exchange == exchange)
        if sector and sector != "ALL":
            q = q.filter(Varlik.sector == sector)
        kayitlar = q.order_by(Varlik.symbol.asc()).all()
        if query_text and query_text.strip():
            aranan = (
                query_text.strip()
                .replace("İ", "i")
                .replace("I", "ı")
                .lower()
                .translate(str.maketrans("çğıöşü", "cgiosu"))
            )
            kayitlar = [
                v
                for v in kayitlar
                if aranan in _arama_norm(v.symbol) or aranan in _arama_norm(v.name)
            ]
        return kayitlar


class IslemRepository(TemelRepository[Islem]):
    def __init__(self, db: Session):
        super().__init__(db, Islem)

    def list_by_portfolio(
        self,
        portfolio_id: int,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        tx_type: Optional[str] = None,
    ) -> List[Islem]:
        q = self.db.query(Islem).filter(Islem.portfolio_id == portfolio_id)
        if start_date:
            q = q.filter(Islem.tx_date >= start_date)
        if end_date:
            q = q.filter(Islem.tx_date <= end_date)
        if tx_type and tx_type in ("BUY", "SELL"):
            q = q.filter(Islem.tx_type == tx_type)
        return q.order_by(Islem.tx_date.desc(), Islem.id.desc()).all()

    def list_by_portfolio_and_asset(self, portfolio_id: int, asset_id: int) -> List[Islem]:
        return (
            self.db.query(Islem)
            .filter(Islem.portfolio_id == portfolio_id, Islem.asset_id == asset_id)
            .order_by(Islem.tx_date.asc(), Islem.id.asc())
            .all()
        )


class KategoriRepository(TemelRepository[Kategori]):
    def __init__(self, db: Session):
        super().__init__(db, Kategori)

    def list_by_user(self, user_id: int, kind: Optional[str] = None) -> List[Kategori]:
        q = self.db.query(Kategori).filter(Kategori.user_id == user_id)
        if kind in ("INCOME", "EXPENSE"):
            q = q.filter(Kategori.kind == kind)
        return q.order_by(Kategori.kind.asc(), Kategori.name.asc()).all()

    def get_for_user(self, category_id: int, user_id: int) -> Optional[Kategori]:
        return (
            self.db.query(Kategori)
            .filter(Kategori.id == category_id, Kategori.user_id == user_id)
            .first()
        )


class GelirGiderRepository(TemelRepository[GelirGiderKaydi]):
    def __init__(self, db: Session):
        super().__init__(db, GelirGiderKaydi)

    def filter_entries(
        self,
        user_id: int,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        kind: Optional[str] = None,
        category_id: Optional[int] = None,
        search_text: Optional[str] = None,
    ) -> List[GelirGiderKaydi]:
        q = self.db.query(GelirGiderKaydi).filter(GelirGiderKaydi.user_id == user_id)
        if start_date:
            q = q.filter(GelirGiderKaydi.entry_date >= start_date)
        if end_date:
            q = q.filter(GelirGiderKaydi.entry_date <= end_date)
        if kind in ("INCOME", "EXPENSE"):
            q = q.filter(GelirGiderKaydi.kind == kind)
        if category_id:
            q = q.filter(GelirGiderKaydi.category_id == category_id)
        if search_text:
            like = f"%{search_text.strip()}%"
            q = q.filter(GelirGiderKaydi.description.ilike(like))
        return q.order_by(GelirGiderKaydi.entry_date.desc(), GelirGiderKaydi.id.desc()).all()


class HaberRepository(TemelRepository[Haber]):
    def __init__(self, db: Session):
        super().__init__(db, Haber)


class SohbetRepository(TemelRepository[SohbetOturumu]):
    def __init__(self, db: Session):
        super().__init__(db, SohbetOturumu)

    def list_by_user(self, user_id: int) -> List[SohbetOturumu]:
        return (
            self.db.query(SohbetOturumu)
            .filter(SohbetOturumu.user_id == user_id)
            .order_by(SohbetOturumu.created_at.desc())
            .all()
        )

    def add_message(self, session_id: int, role: str, content: str, tools_used: str = "") -> SohbetMesaji:
        msg = SohbetMesaji(session_id=session_id, role=role, content=content, tools_used=tools_used)
        self.db.add(msg)
        self.db.commit()
        self.db.refresh(msg)
        return msg
