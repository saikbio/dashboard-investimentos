"""Schemas Pydantic v2 para validação de entrada e serialização da API."""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, field_validator

from app.db.models import TipoAtivo, TipoMovimentacao, TipoProvento

NumericOut = Annotated[Decimal, PlainSerializer(lambda v: float(v), return_type=float)]


class LoginRequest(BaseModel):
    """Payload de login por senha única."""

    password: str = Field(min_length=1, max_length=256)


class TokenResponse(BaseModel):
    """Resposta com token JWT."""

    access_token: str
    token_type: str = "bearer"


class AtivoBase(BaseModel):
    """Campos compartilhados de ativo."""

    ticker: str = Field(min_length=2, max_length=16)
    nome: str = Field(min_length=2, max_length=120)
    tipo: TipoAtivo
    setor: str | None = Field(default=None, max_length=80)
    preco_atual: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))

    @field_validator("ticker")
    @classmethod
    def normalize_ticker(cls, value: str) -> str:
        """Padroniza ticker em maiúsculas sem espaços."""
        return value.strip().upper()

    @field_validator("nome")
    @classmethod
    def normalize_nome(cls, value: str) -> str:
        """Remove espaços extras do nome."""
        return value.strip()


class AtivoCreate(AtivoBase):
    """Criação de ativo."""


class AtivoUpdate(BaseModel):
    """Atualização parcial de ativo ou cotação manual."""

    nome: str | None = Field(default=None, min_length=2, max_length=120)
    tipo: TipoAtivo | None = None
    setor: str | None = Field(default=None, max_length=80)
    preco_atual: Decimal | None = Field(default=None, ge=Decimal("0"))
    ativo: bool | None = None


class AtivoOut(BaseModel):
    """Representação de ativo retornada pela API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    ticker: str
    nome: str
    tipo: TipoAtivo
    setor: str | None
    preco_atual: NumericOut
    atualizado_em: datetime | None
    ativo: bool


class MovimentacaoCreate(BaseModel):
    """Lançamento de compra ou venda."""

    ativo_id: int
    tipo: TipoMovimentacao
    quantidade: Decimal = Field(gt=Decimal("0"))
    preco_unitario: Decimal = Field(ge=Decimal("0"))
    taxas: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))
    data_operacao: date
    observacao: str | None = Field(default=None, max_length=500)


class MovimentacaoOut(BaseModel):
    """Movimentação com ticker associado."""

    id: int
    ativo_id: int
    ticker: str
    tipo_ativo: TipoAtivo
    tipo: TipoMovimentacao
    quantidade: NumericOut
    preco_unitario: NumericOut
    taxas: NumericOut
    valor_total: NumericOut
    data_operacao: date
    observacao: str | None


class ProventoCreate(BaseModel):
    """Lançamento de dividendo, JCP ou rendimento de FII."""

    ativo_id: int
    tipo: TipoProvento
    valor_total: Decimal = Field(gt=Decimal("0"))
    data_pagamento: date
    observacao: str | None = Field(default=None, max_length=500)


class ProventoOut(BaseModel):
    """Provento com ticker associado."""

    id: int
    ativo_id: int
    ticker: str
    tipo_ativo: TipoAtivo
    tipo: TipoProvento
    valor_total: NumericOut
    data_pagamento: date
    observacao: str | None


class PosicaoOut(BaseModel):
    """Posição consolidada calculada no backend."""

    ativo_id: int
    ticker: str
    nome: str
    tipo: TipoAtivo
    setor: str | None
    quantidade: NumericOut
    preco_medio: NumericOut
    preco_atual: NumericOut
    valor_investido: NumericOut
    saldo_atual: NumericOut
    lucro_nao_realizado: NumericOut
    lucro_nao_realizado_pct: NumericOut
    lucro_realizado: NumericOut
    proventos_recebidos: NumericOut
    yield_on_cost_pct: NumericOut
    percentual_carteira: NumericOut
    atualizado_em: datetime | None


class AlocacaoOut(BaseModel):
    """Alocação por classe de ativo."""

    tipo: TipoAtivo
    valor_total: NumericOut
    percentual: NumericOut


class ProventoMensalOut(BaseModel):
    """Agregado mensal de proventos."""

    mes: str
    valor_total: NumericOut


class ResumoPortfolioOut(BaseModel):
    """KPIs consolidados da carteira."""

    patrimonio_total: NumericOut
    valor_investido: NumericOut
    lucro_nao_realizado: NumericOut
    lucro_nao_realizado_pct: NumericOut
    lucro_realizado_total: NumericOut
    proventos_total: NumericOut
    yield_on_cost_pct: NumericOut


class DashboardOut(BaseModel):
    """Resposta completa do dashboard."""

    resumo: ResumoPortfolioOut
    alocacao: list[AlocacaoOut]
    proventos_mensais: list[ProventoMensalOut]
    posicoes: list[PosicaoOut]


class CotacaoAtualizadaItem(BaseModel):
    """Item atualizado via API externa."""

    ticker: str
    preco_atual: NumericOut


class CotacaoFalhaItem(BaseModel):
    """Falha individual na atualização de cotação."""

    ticker: str
    motivo: str


class CotacoesUpdateOut(BaseModel):
    """Resultado da atualização sob demanda de cotações."""

    atualizados: list[CotacaoAtualizadaItem]
    falhas: list[CotacaoFalhaItem]
