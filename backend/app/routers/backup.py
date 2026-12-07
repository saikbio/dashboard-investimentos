"""Rota autenticada para exportação de backup JSON dos dados financeiros."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import require_auth
from app.db.models import Ativo, Movimentacao, Provento
from app.db.session import get_db

router = APIRouter(prefix="/api/backup", tags=["backup"], dependencies=[Depends(require_auth)])


@router.get("/export")
def exportar_backup(db: Session = Depends(get_db)) -> JSONResponse:
    """Exporta ativos, movimentações e proventos em JSON para cópia de segurança."""
    ativos = db.scalars(select(Ativo).order_by(Ativo.id)).all()
    movs = db.scalars(select(Movimentacao).order_by(Movimentacao.id)).all()
    provs = db.scalars(select(Provento).order_by(Provento.id)).all()

    conteudo = {
        "exportado_em": datetime.now(timezone.utc).isoformat(),
        "ativos": [
            {
                "id": a.id,
                "ticker": a.ticker,
                "nome": a.nome,
                "tipo": a.tipo,
                "setor": a.setor,
                "preco_atual": str(a.preco_atual),
                "ativo": a.ativo,
            }
            for a in ativos
        ],
        "movimentacoes": [
            {
                "id": m.id,
                "ativo_id": m.ativo_id,
                "tipo": m.tipo,
                "quantidade": str(m.quantidade),
                "preco_unitario": str(m.preco_unitario),
                "taxas": str(m.taxas),
                "data_operacao": m.data_operacao.isoformat(),
                "observacao": m.observacao,
            }
            for m in movs
        ],
        "proventos": [
            {
                "id": p.id,
                "ativo_id": p.ativo_id,
                "tipo": p.tipo,
                "valor_total": str(p.valor_total),
                "data_pagamento": p.data_pagamento.isoformat(),
                "observacao": p.observacao,
            }
            for p in provs
        ],
    }

    nome_arquivo = f"backup_investimentos_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    return JSONResponse(
        content=conteudo,
        headers={"Content-Disposition": f'attachment; filename="{nome_arquivo}"'},
    )
