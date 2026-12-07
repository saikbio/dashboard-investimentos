"""Modelos relacionais com tipos NUMERIC para valores financeiros."""

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class TipoAtivo(StrEnum):
    """Classes de ativos suportadas."""

    ACAO = "ACAO"
    FII = "FII"


class TipoMovimentacao(StrEnum):
    """Tipos de operação em carteira."""

    COMPRA = "COMPRA"
    VENDA = "VENDA"


class TipoProvento(StrEnum):
    """Tipos de proventos recebidos."""

    DIVIDENDO = "DIVIDENDO"
    JCP = "JCP"
    RENDIMENTO_FII = "RENDIMENTO_FII"


class Ativo(Base):
    """Cadastro de ações e fundos imobiliários."""

    __tablename__ = "ativos"
    __table_args__ = (
        CheckConstraint("tipo IN ('ACAO', 'FII')", name="ck_ativos_tipo"),
        CheckConstraint("preco_atual >= 0", name="ck_ativos_preco_atual"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    ticker: Mapped[str] = mapped_column(String(16), unique=True, nullable=False, index=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    tipo: Mapped[str] = mapped_column(String(10), nullable=False)
    setor: Mapped[str | None] = mapped_column(String(80), nullable=True)
    preco_atual: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), nullable=False, default=Decimal("0.0000"), server_default="0"
    )
    atualizado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ativo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    movimentacoes: Mapped[list["Movimentacao"]] = relationship(
        back_populates="ativo_rel", passive_deletes=True
    )
    proventos: Mapped[list["Provento"]] = relationship(
        back_populates="ativo_rel", passive_deletes=True
    )


class Movimentacao(Base):
    """Registro histórico de compras e vendas de ativos."""

    __tablename__ = "movimentacoes"
    __table_args__ = (
        CheckConstraint("tipo IN ('COMPRA', 'VENDA')", name="ck_movimentacoes_tipo"),
        CheckConstraint("quantidade > 0", name="ck_movimentacoes_quantidade"),
        CheckConstraint("preco_unitario >= 0", name="ck_movimentacoes_preco_unitario"),
        CheckConstraint("taxas >= 0", name="ck_movimentacoes_taxas"),
        Index("ix_movimentacoes_ativo_data", "ativo_id", "data_operacao"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    ativo_id: Mapped[int] = mapped_column(
        ForeignKey("ativos.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    tipo: Mapped[str] = mapped_column(String(10), nullable=False)
    quantidade: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    preco_unitario: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    taxas: Mapped[Decimal] = mapped_column(
        Numeric(18, 2), nullable=False, default=Decimal("0.00"), server_default="0"
    )
    data_operacao: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    observacao: Mapped[str | None] = mapped_column(Text, nullable=True)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    ativo_rel: Mapped["Ativo"] = relationship(back_populates="movimentacoes")


class Provento(Base):
    """Registro de dividendos, JCP e rendimentos de FIIs."""

    __tablename__ = "proventos"
    __table_args__ = (
        CheckConstraint(
            "tipo IN ('DIVIDENDO', 'JCP', 'RENDIMENTO_FII')", name="ck_proventos_tipo"
        ),
        CheckConstraint("valor_total > 0", name="ck_proventos_valor_total"),
        Index("ix_proventos_ativo_data", "ativo_id", "data_pagamento"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    ativo_id: Mapped[int] = mapped_column(
        ForeignKey("ativos.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    tipo: Mapped[str] = mapped_column(String(20), nullable=False)
    valor_total: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    data_pagamento: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    observacao: Mapped[str | None] = mapped_column(Text, nullable=True)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    ativo_rel: Mapped["Ativo"] = relationship(back_populates="proventos")
