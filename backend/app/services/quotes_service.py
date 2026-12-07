"""Serviço de consulta sob demanda de cotações B3 via API gratuita (brapi.dev)."""

import asyncio
from datetime import datetime, timezone
from decimal import Decimal

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import Ativo

BRAPI_URL = "https://brapi.dev/api/quote/{ticker}"


async def _buscar_cotacao_individual(
    client: httpx.AsyncClient,
    ticker: str,
    headers: dict[str, str],
    semaphore: asyncio.Semaphore,
) -> tuple[str, Decimal | None, str | None]:
    """Busca a cotação mais recente de um único ticker na API brapi.dev."""
    async with semaphore:
        try:
            response = await client.get(BRAPI_URL.format(ticker=ticker), headers=headers)
            if response.status_code != 200:
                return ticker, None, f"HTTP {response.status_code}"
            data = response.json()
            results = data.get("results") or []
            if not results:
                return ticker, None, "Ticker sem retorno na API"
            price = results[0].get("regularMarketPrice")
            if price is None:
                return ticker, None, "Cotação indisponível"
            return ticker, Decimal(str(price)).quantize(Decimal("0.0001")), None
        except httpx.HTTPError as exc:
            return ticker, None, f"Erro de conexão: {exc.__class__.__name__}"


async def atualizar_cotacoes_ativos(
    db: Session, tickers: list[str] | None = None
) -> dict[str, list[dict]]:
    """Atualiza sob demanda o preço atual dos ativos cadastrados."""
    stmt = select(Ativo).where(Ativo.ativo.is_(True)).order_by(Ativo.ticker)
    if tickers:
        normalizados = [t.strip().upper() for t in tickers if t.strip()]
        stmt = stmt.where(Ativo.ticker.in_(normalizados))

    ativos = db.scalars(stmt).all()
    if not ativos:
        return {"atualizados": [], "falhas": []}

    settings = get_settings()
    headers: dict[str, str] = {}
    if settings.brapi_token:
        headers["Authorization"] = f"Bearer {settings.brapi_token}"

    semaphore = asyncio.Semaphore(3)
    async with httpx.AsyncClient(timeout=10.0) as client:
        resultados = await asyncio.gather(
            *[
                _buscar_cotacao_individual(client, ativo.ticker, headers, semaphore)
                for ativo in ativos
            ]
        )

    mapa_ativos = {ativo.ticker: ativo for ativo in ativos}
    agora = datetime.now(timezone.utc)
    atualizados: list[dict] = []
    falhas: list[dict] = []

    for ticker, preco, erro in resultados:
        if preco is not None:
            ativo = mapa_ativos[ticker]
            ativo.preco_atual = preco
            ativo.atualizado_em = agora
            atualizados.append({"ticker": ticker, "preco_atual": preco})
        else:
            falhas.append({"ticker": ticker, "motivo": erro or "Falha desconhecida"})

    if atualizados:
        db.commit()

    return {"atualizados": atualizados, "falhas": falhas}
