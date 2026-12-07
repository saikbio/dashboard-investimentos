"""Testes unitários dos cálculos financeiros em Decimal."""

from datetime import date
from decimal import Decimal

import pytest

from app.db.models import Ativo, Movimentacao, Provento, TipoAtivo, TipoMovimentacao, TipoProvento
from app.services.portfolio_service import calcular_posicao_ativo


def _ativo(ticker: str = "PETR4", preco_atual: str = "40.00") -> Ativo:
    return Ativo(
        id=1,
        ticker=ticker,
        nome="Petrobras PN",
        tipo=TipoAtivo.ACAO.value,
        preco_atual=Decimal(preco_atual),
    )


def test_preco_medio_e_venda_parcial_em_decimal():
    ativo = _ativo("PETR4", "40.00")
    movs = [
        Movimentacao(
            id=1,
            ativo_id=1,
            tipo=TipoMovimentacao.COMPRA.value,
            quantidade=Decimal("100"),
            preco_unitario=Decimal("30.00"),
            taxas=Decimal("10.00"),
            data_operacao=date(2026, 1, 10),
        ),
        Movimentacao(
            id=2,
            ativo_id=1,
            tipo=TipoMovimentacao.COMPRA.value,
            quantidade=Decimal("100"),
            preco_unitario=Decimal("35.00"),
            taxas=Decimal("10.00"),
            data_operacao=date(2026, 2, 10),
        ),
        Movimentacao(
            id=3,
            ativo_id=1,
            tipo=TipoMovimentacao.VENDA.value,
            quantidade=Decimal("50"),
            preco_unitario=Decimal("42.00"),
            taxas=Decimal("5.00"),
            data_operacao=date(2026, 3, 10),
        ),
    ]
    provs = [
        Provento(
            id=1,
            ativo_id=1,
            tipo=TipoProvento.DIVIDENDO.value,
            valor_total=Decimal("243.90"),
            data_pagamento=date(2026, 4, 5),
        )
    ]

    pos = calcular_posicao_ativo(ativo, movs, provs)

    # Custo total compras = 3010 + 3510 = 6520 para 200 un => PM = 32.60
    assert pos.quantidade == Decimal("150.00000000")
    assert pos.preco_medio == Decimal("32.6000")
    # Venda 50 un a 42 - 5 = 2095; custo baixado = 50 * 32.60 = 1630 => lucro = 465.00
    assert pos.lucro_realizado == Decimal("465.00")
    assert pos.valor_investido == Decimal("4890.00")
    assert pos.saldo_atual == Decimal("6000.00")
    assert pos.lucro_nao_realizado == Decimal("1110.00")
    assert pos.proventos_recebidos == Decimal("243.90")
    assert pos.yield_on_cost_pct == Decimal("4.99")


def test_bloqueia_venda_acima_do_saldo_cronologico():
    ativo = _ativo("MXRF11", "10.00")
    movs = [
        Movimentacao(
            id=1,
            ativo_id=1,
            tipo=TipoMovimentacao.VENDA.value,
            quantidade=Decimal("10"),
            preco_unitario=Decimal("10.00"),
            taxas=Decimal("0"),
            data_operacao=date(2026, 1, 5),
        ),
        Movimentacao(
            id=2,
            ativo_id=1,
            tipo=TipoMovimentacao.COMPRA.value,
            quantidade=Decimal("20"),
            preco_unitario=Decimal("10.00"),
            taxas=Decimal("0"),
            data_operacao=date(2026, 1, 10),
        ),
    ]

    with pytest.raises(ValueError, match="Saldo insuficiente"):
        calcular_posicao_ativo(ativo, movs, [])
