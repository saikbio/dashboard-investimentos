"""Rotas CRUD de ativos e atualização sob demanda de cotações."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import require_auth
from app.db.models import Ativo
from app.db.session import get_db
from app.schemas import AtivoCreate, AtivoOut, AtivoUpdate, CotacoesUpdateOut
from app.services.quotes_service import atualizar_cotacoes_ativos

router = APIRouter(prefix="/api/ativos", tags=["ativos"], dependencies=[Depends(require_auth)])


@router.get("", response_model=list[AtivoOut])
def listar_ativos(db: Session = Depends(get_db)) -> list[Ativo]:
    """Lista ativos cadastrados ordenados por ticker."""
    return list(db.scalars(select(Ativo).order_by(Ativo.ticker)).all())


@router.post("", response_model=AtivoOut, status_code=status.HTTP_201_CREATED)
def criar_ativo(payload: AtivoCreate, db: Session = Depends(get_db)) -> Ativo:
    """Cadastra nova ação ou FII."""
    existente = db.scalar(select(Ativo).where(Ativo.ticker == payload.ticker))
    if existente:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ativo {payload.ticker} já está cadastrado.",
        )
    ativo = Ativo(
        ticker=payload.ticker,
        nome=payload.nome,
        tipo=payload.tipo.value,
        setor=payload.setor.strip() if payload.setor else None,
        preco_atual=payload.preco_atual,
        atualizado_em=datetime.now(timezone.utc) if payload.preco_atual > 0 else None,
    )
    db.add(ativo)
    db.commit()
    db.refresh(ativo)
    return ativo


@router.patch("/{ativo_id}", response_model=AtivoOut)
def atualizar_ativo(ativo_id: int, payload: AtivoUpdate, db: Session = Depends(get_db)) -> Ativo:
    """Atualiza metadados ou cotação manual de um ativo."""
    ativo = db.get(Ativo, ativo_id)
    if not ativo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ativo não encontrado.")

    dados = payload.model_dump(exclude_unset=True)
    if "nome" in dados and dados["nome"] is not None:
        ativo.nome = dados["nome"].strip()
    if "tipo" in dados and dados["tipo"] is not None:
        ativo.tipo = dados["tipo"].value
    if "setor" in dados:
        ativo.setor = dados["setor"].strip() if dados["setor"] else None
    if "preco_atual" in dados and dados["preco_atual"] is not None:
        ativo.preco_atual = dados["preco_atual"]
        ativo.atualizado_em = datetime.now(timezone.utc)
    if "ativo" in dados and dados["ativo"] is not None:
        ativo.ativo = dados["ativo"]

    db.commit()
    db.refresh(ativo)
    return ativo


@router.delete("/{ativo_id}", status_code=status.HTTP_204_NO_CONTENT)
def remover_ativo(ativo_id: int, db: Session = Depends(get_db)) -> None:
    """Remove um ativo apenas se não houver movimentações ou proventos vinculados."""
    ativo = db.get(Ativo, ativo_id)
    if not ativo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ativo não encontrado.")
    try:
        db.delete(ativo)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Não é possível excluir ativo com movimentações ou proventos registrados.",
        ) from exc


@router.post("/atualizar-cotacoes", response_model=CotacoesUpdateOut)
async def atualizar_cotacoes(db: Session = Depends(get_db)) -> dict:
    """Consulta sob demanda a API gratuita de cotações para os ativos ativos."""
    return await atualizar_cotacoes_ativos(db)
