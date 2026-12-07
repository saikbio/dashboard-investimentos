"""Serviço de cálculos patrimoniais e consolidação de carteira em Decimal."""

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Ativo, Movimentacao, Provento, TipoAtivo, TipoMovimentacao

ZERO = Decimal("0")
CEM = Decimal("100")
Q2 = Decimal("0.01")
Q4 = Decimal("0.0001")
Q8 = Decimal("0.00000001")


def q2(value: Decimal) -> Decimal:
    """Arredonda valor monetário para 2 casas decimais."""
    return value.quantize(Q2, rounding=ROUND_HALF_UP)


def q4(value: Decimal) -> Decimal:
    """Arredonda preços unitários para 4 casas decimais."""
    return value.quantize(Q4, rounding=ROUND_HALF_UP)


def q8(value: Decimal) -> Decimal:
    """Normaliza quantidades para 8 casas decimais."""
    return value.quantize(Q8, rounding=ROUND_HALF_UP)


@dataclass
class PosicaoCalculada:
    """Resultado intermediário dos cálculos de um ativo em Decimal."""

    ativo: Ativo
    quantidade: Decimal
    preco_medio: Decimal
    valor_investido: Decimal
    saldo_atual: Decimal
    lucro_nao_realizado: Decimal
    lucro_nao_realizado_pct: Decimal
    lucro_realizado: Decimal
    proventos_recebidos: Decimal
    yield_on_cost_pct: Decimal


def calcular_posicao_ativo(
    ativo: Ativo,
    movimentacoes: Iterable[Movimentacao],
    proventos: Iterable[Provento],
) -> PosicaoCalculada:
    """Calcula preço médio, custódia e resultados de um ativo cronologicamente."""
    ordenadas = sorted(movimentacoes, key=lambda m: (m.data_operacao, m.id or 0))
    quantidade = ZERO
    custo_total = ZERO
    preco_medio = ZERO
    lucro_realizado = ZERO

    for mov in ordenadas:
        qtd = Decimal(mov.quantidade)
        preco = Decimal(mov.preco_unitario)
        taxas = Decimal(mov.taxas)

        if mov.tipo == TipoMovimentacao.COMPRA:
            custo_total += (qtd * preco) + taxas
            quantidade += qtd
            preco_medio = custo_total / quantidade
        elif mov.tipo == TipoMovimentacao.VENDA:
            if qtd > quantidade:
                raise ValueError(
                    f"Saldo insuficiente para venda de {ativo.ticker}: "
                    f"disponível {q8(quantidade)}, solicitado {q8(qtd)}."
                )
            custo_baixado = preco_medio * qtd
            receita_liquida = (qtd * preco) - taxas
            lucro_realizado += receita_liquida - custo_baixado
            quantidade -= qtd
            if quantidade == ZERO:
                custo_total = ZERO
                preco_medio = ZERO
            else:
                custo_total -= custo_baixado
                preco_medio = custo_total / quantidade

    proventos_total = sum((Decimal(p.valor_total) for p in proventos), ZERO)
    preco_atual = Decimal(ativo.preco_atual)
    saldo_atual = quantidade * preco_atual
    lucro_nao_realizado = saldo_atual - custo_total

    lucro_nao_realizado_pct = (
        (lucro_nao_realizado / custo_total) * CEM if custo_total > ZERO else ZERO
    )
    yield_on_cost_pct = (proventos_total / custo_total) * CEM if custo_total > ZERO else ZERO

    return PosicaoCalculada(
        ativo=ativo,
        quantidade=q8(quantidade),
        preco_medio=q4(preco_medio),
        valor_investido=q2(custo_total),
        saldo_atual=q2(saldo_atual),
        lucro_nao_realizado=q2(lucro_nao_realizado),
        lucro_nao_realizado_pct=q2(lucro_nao_realizado_pct),
        lucro_realizado=q2(lucro_realizado),
        proventos_recebidos=q2(proventos_total),
        yield_on_cost_pct=q2(yield_on_cost_pct),
    )


def validar_sequencia_movimentacoes(
    ativo: Ativo, movimentacoes: Iterable[Movimentacao]
) -> None:
    """Garante que a sequência cronológica não gere saldo negativo em custódia."""
    calcular_posicao_ativo(ativo, movimentacoes, [])


def obter_dashboard(db: Session) -> dict:
    """Agrega posições, KPIs globais, alocação e proventos mensais no backend."""
    ativos = db.scalars(select(Ativo).where(Ativo.ativo.is_(True)).order_by(Ativo.ticker)).all()
    movimentacoes = db.scalars(
        select(Movimentacao).order_by(Movimentacao.data_operacao, Movimentacao.id)
    ).all()
    proventos = db.scalars(
        select(Provento).order_by(Provento.data_pagamento, Provento.id)
    ).all()

    movs_por_ativo: dict[int, list[Movimentacao]] = defaultdict(list)
    for mov in movimentacoes:
        movs_por_ativo[mov.ativo_id].append(mov)

    provs_por_ativo: dict[int, list[Provento]] = defaultdict(list)
    provs_por_mes: dict[str, Decimal] = defaultdict(lambda: ZERO)
    for prov in proventos:
        provs_por_ativo[prov.ativo_id].append(prov)
        chave_mes = prov.data_pagamento.strftime("%Y-%m")
        provs_por_mes[chave_mes] += Decimal(prov.valor_total)

    calculadas = [
        calcular_posicao_ativo(ativo, movs_por_ativo[ativo.id], provs_por_ativo[ativo.id])
        for ativo in ativos
    ]

    patrimonio_total = sum((p.saldo_atual for p in calculadas), ZERO)
    valor_investido = sum((p.valor_investido for p in calculadas), ZERO)
    lucro_nao_realizado = patrimonio_total - valor_investido
    lucro_nao_realizado_pct = (
        (lucro_nao_realizado / valor_investido) * CEM if valor_investido > ZERO else ZERO
    )
    lucro_realizado_total = sum((p.lucro_realizado for p in calculadas), ZERO)
    proventos_total = sum((p.proventos_recebidos for p in calculadas), ZERO)
    yield_on_cost_pct = (
        (proventos_total / valor_investido) * CEM if valor_investido > ZERO else ZERO
    )

    totais_classe: dict[str, Decimal] = {TipoAtivo.ACAO: ZERO, TipoAtivo.FII: ZERO}
    for pos in calculadas:
        totais_classe[pos.ativo.tipo] = totais_classe.get(pos.ativo.tipo, ZERO) + pos.saldo_atual

    alocacao = [
        {
            "tipo": tipo,
            "valor_total": q2(valor),
            "percentual": q2((valor / patrimonio_total) * CEM) if patrimonio_total > ZERO else ZERO,
        }
        for tipo, valor in totais_classe.items()
    ]

    posicoes = []
    for pos in calculadas:
        pct_carteira = (
            (pos.saldo_atual / patrimonio_total) * CEM if patrimonio_total > ZERO else ZERO
        )
        posicoes.append(
            {
                "ativo_id": pos.ativo.id,
                "ticker": pos.ativo.ticker,
                "nome": pos.ativo.nome,
                "tipo": pos.ativo.tipo,
                "setor": pos.ativo.setor,
                "quantidade": pos.quantidade,
                "preco_medio": pos.preco_medio,
                "preco_atual": q4(Decimal(pos.ativo.preco_atual)),
                "valor_investido": pos.valor_investido,
                "saldo_atual": pos.saldo_atual,
                "lucro_nao_realizado": pos.lucro_nao_realizado,
                "lucro_nao_realizado_pct": pos.lucro_nao_realizado_pct,
                "lucro_realizado": pos.lucro_realizado,
                "proventos_recebidos": pos.proventos_recebidos,
                "yield_on_cost_pct": pos.yield_on_cost_pct,
                "percentual_carteira": q2(pct_carteira),
                "atualizado_em": pos.ativo.atualizado_em,
            }
        )

    proventos_mensais = [
        {"mes": mes, "valor_total": q2(valor)}
        for mes, valor in sorted(provs_por_mes.items())
    ][-12:]

    return {
        "resumo": {
            "patrimonio_total": q2(patrimonio_total),
            "valor_investido": q2(valor_investido),
            "lucro_nao_realizado": q2(lucro_nao_realizado),
            "lucro_nao_realizado_pct": q2(lucro_nao_realizado_pct),
            "lucro_realizado_total": q2(lucro_realizado_total),
            "proventos_total": q2(proventos_total),
            "yield_on_cost_pct": q2(yield_on_cost_pct),
        },
        "alocacao": alocacao,
        "proventos_mensais": proventos_mensais,
        "posicoes": posicoes,
    }
