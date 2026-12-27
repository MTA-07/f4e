from dataclasses import dataclass
from typing import Iterable


@dataclass
class Pozisyon:
    asset_id: int
    symbol: str
    name: str
    asset_type: str
    exchange: str
    sector: str
    currency: str
    quantity: float = 0.0
    avg_cost: float = 0.0
    realized_pl: float = 0.0
    current_price: float = 0.0
    daily_change_pct: float = 0.0
    fx_rate_to_base: float = 1.0

    def islem_uygula(self, tx_type: str, qty: float, unit_price: float, commission: float = 0.0) -> None:
        if tx_type == "BUY":
            yeni_toplam_maliyet = (self.quantity * self.avg_cost) + (qty * unit_price) + commission
            self.quantity = round(self.quantity + qty, 8)
            self.avg_cost = yeni_toplam_maliyet / self.quantity if self.quantity > 0 else 0.0
        elif tx_type == "SELL":
            if qty > self.quantity + 1e-6:
                raise ValueError(
                    f"Satış miktarı ({qty:g}) eldeki miktarı ({self.quantity:g}) aşamaz."
                )
            net_satis_tutari = (qty * unit_price) - commission
            satilanin_maliyeti = qty * self.avg_cost
            self.realized_pl += (net_satis_tutari - satilanin_maliyeti)
            self.quantity = round(self.quantity - qty, 8)
            if self.quantity <= 1e-8:
                self.quantity = 0.0
                self.avg_cost = 0.0

    @classmethod
    def islemlerden_olustur(
        cls,
        asset,
        transactions: Iterable,
        current_price: float,
        daily_change_pct: float = 0.0,
        fx_rate_to_base: float = 1.0,
    ) -> "Pozisyon":
        poz = cls(
            asset_id=asset.id,
            symbol=asset.symbol,
            name=asset.name,
            asset_type=asset.asset_type,
            exchange=asset.exchange,
            sector=asset.sector,
            currency=asset.currency,
            current_price=current_price,
            daily_change_pct=daily_change_pct,
            fx_rate_to_base=fx_rate_to_base,
        )
        sirali = sorted(transactions, key=lambda t: (t.tx_date, t.id or 0))
        for tx in sirali:
            poz.islem_uygula(tx.tx_type, tx.quantity, tx.unit_price, tx.commission)
        return poz

    @property
    def total_cost_native(self) -> float:
        return self.quantity * self.avg_cost

    @property
    def current_value_native(self) -> float:
        return self.quantity * self.current_price

    @property
    def total_cost_base(self) -> float:
        return self.total_cost_native * self.fx_rate_to_base

    @property
    def current_value_base(self) -> float:
        return self.current_value_native * self.fx_rate_to_base

    @property
    def unrealized_pl_base(self) -> float:
        return self.current_value_base - self.total_cost_base

    @property
    def unrealized_pl_pct(self) -> float:
        if self.total_cost_native <= 0:
            return 0.0
        return ((self.current_value_native - self.total_cost_native) / self.total_cost_native) * 100.0

    @property
    def realized_pl_base(self) -> float:
        return self.realized_pl * self.fx_rate_to_base

    def to_dict(self, portfolio_total_base: float = 0.0) -> dict:
        weight_pct = (
            (self.current_value_base / portfolio_total_base) * 100.0
            if portfolio_total_base > 0
            else 0.0
        )
        return {
            "asset_id": self.asset_id,
            "symbol": self.symbol,
            "name": self.name,
            "asset_type": self.asset_type,
            "exchange": self.exchange,
            "sector": self.sector,
            "currency": self.currency,
            "quantity": round(self.quantity, 4),
            "avg_cost": round(self.avg_cost, 2),
            "current_price": round(self.current_price, 2),
            "daily_change_pct": round(self.daily_change_pct, 2),
            "total_cost_base": round(self.total_cost_base, 2),
            "current_value_base": round(self.current_value_base, 2),
            "unrealized_pl_base": round(self.unrealized_pl_base, 2),
            "unrealized_pl_pct": round(self.unrealized_pl_pct, 2),
            "realized_pl_base": round(self.realized_pl_base, 2),
            "weight_pct": round(weight_pct, 1),
        }
