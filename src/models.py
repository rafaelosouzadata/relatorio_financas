from decimal import Decimal
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    MetaData,
    Numeric,
    String,
    Table,
    Text,
    UniqueConstraint,
    Uuid,
    and_,
    asc,
    bindparam,
    case,
    cast,
    create_engine,
    delete,
    desc,
    event,
    exists,
    func,
    insert,
    inspect,
    literal,
    not_,
    or_,
    select,
    text,
    union_all,
    update,
)
from sqlalchemy.engine import URL, Engine
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    MappedAsDataclass,
    Session,
    aliased,
    contains_eager,
    defer,
    joinedload,
    load_only,
    lazyload,
    mapped_column,
    raiseload,
    relationship,
    scoped_session,
    selectinload,
    sessionmaker,
    subqueryload,
)

from datetime import datetime, date, time


convencao = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=convencao)

class Membros(Base):
    __tablename__ = "membros"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(80))
    cargo: Mapped[str] = mapped_column(String(20))

    entradas: Mapped[list["Entradas"]] = relationship(back_populates="membro")


class Entradas(Base):
    __tablename__ = "entradas"

    id: Mapped[int] = mapped_column(primary_key=True)
    id_membro: Mapped[int | None] = mapped_column(
        ForeignKey("membros.id", ondelete="SET NULL")
    )
    valor: Mapped[Decimal] = mapped_column(Numeric(9, 2), default=Decimal("0"))
    data: Mapped[date] = mapped_column(Date)
    categoria: Mapped[str] = mapped_column(String(20))
    descricao: Mapped[str] = mapped_column(String(300))

    membro: Mapped["Membros | None"] = relationship(back_populates="entradas")

class Saidas(Base):
    __tablename__ = "saidas"

    id: Mapped[int] = mapped_column(primary_key=True)
    categoria: Mapped[str] = mapped_column(String(80))
    valor: Mapped[Decimal] = mapped_column(Numeric(9, 2), default=Decimal("0"))
    data: Mapped[date] = mapped_column(Date)
    descricao: Mapped[str] = mapped_column(String(300))
