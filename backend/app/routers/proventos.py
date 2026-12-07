"""Rotas para registro e histórico de proventos."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.security import require_auth
from app.db.models import Ativo, Provento
from app.db.session import get_db
from app.schemas import ProventoCreate, ProventoOut

router = APIRouter(
    prefix="/api/proventos",
    tags=["proventos"],
    dependencies=[Depends(require_auth)],
)


def _serializar_provento(prov: Provento) -> dict:
    """Converte modelo ORM de provento para resposta da API."""
    return {
        "id": prov.id,
        "ativo_id": prov.ativo_id,
        "ticker": prov.ativo_rel.ticker,
        "tipo_ativo": prov.ativo_rel.tipo,
        "tipo": prov.tipo,
        "valor_total": prov.valor_total,
        "data_pagamento": prov.data_pagamento,
        "observacao": prov.observacao,
    }


@router.get("", response_model=list[ProventoOut])
def listar_proventos(ativo_id: int | None = None, db: Session = Depends(get_db)) -> list[dict]:
    """Lista proventos ordenados por data de pagamento decrescente."""
    stmt = (
        select(Provento)
        .options(joinedload(Provento.ativo_rel))
        .order_by(Provento.data_pagamento.desc(), Provento.id.desc())
    )
    if ativo_id is not None:
        stmt = stmt.where(Provento.ativo_id == ativo_id)
    proventos = db.scalars(stmt).all()
    return [_serializar_provento(p) for p in proventos]


@router.post("", response_model=ProventoOut, status_code=status.HTTP_201_CREATED)
def criar_provento(payload: ProventoCreate, db: Session = Depends(get_db)) -> dict:
    """Registra dividendo, JCP ou rendimento de FII."""
    ativo = db.get(Ativo, payload.ativo_id)
    if not ativo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ativo não encontrado.")

    prov = Provento(
        ativo_id=payload.ativo_id,
        tipo=payload.tipo.value,
        valor_total=payload.valor_total,
        data_pagamento=payload.data_pagamento,
        observacao=payload.observacao.strip() if payload.observacao else None,
    )
    db.add(prov)
    db.commit()
    db.refresh(prov)
    prov.ativo_rel = ativo
    return _serializar_provento(prov)


@router.delete("/{provento_id}", status_code=status.HTTP_204_NO_CONTENT)
def remover_provento(provento_id: int, db: Session = Depends(get_db)) -> None:
    """Remove um lançamento de provento."""
    prov = db.get(Provento, provento_id)
    if not prov:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Provento não encontrado.")
    db.delete(prov)
    db.commit()
