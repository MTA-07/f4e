"""
TemelRepository Sınıfı.
Ön Rapor Bölüm 8'de tanımlanan, tüm varlıklar için ortak CRUD (ekleme, getirme,
güncelleme, silme ve listeleme) metotlarını içeren jenerik temel sınıftır.
Alt repository sınıfları bu sınıftan kalıtım alır.
"""
from typing import Generic, List, Optional, Type, TypeVar
from sqlalchemy.orm import Session

T = TypeVar("T")


class TemelRepository(Generic[T]):
    """Veritabanı CRUD işlemlerini kapsülleyen temel sınıf."""

    def __init__(self, db: Session, model: Type[T]):
        self.db = db
        self.model = model

    def get_by_id(self, entity_id: int) -> Optional[T]:
        return self.db.query(self.model).filter(self.model.id == entity_id).first()

    def list_all(self) -> List[T]:
        return self.db.query(self.model).all()

    def create(self, obj: T) -> T:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def update(self, obj: T) -> T:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, obj: T) -> None:
        self.db.delete(obj)
        self.db.commit()
