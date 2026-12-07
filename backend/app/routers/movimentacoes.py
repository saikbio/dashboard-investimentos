"""Rotas para lançamento e histórico de compras e vendas."""

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.security import require_auth
from app.db.models import Ativo, Movimentacao, TipoMovimentacao
from app.db.session import get_db
from app.schemas import MovimentacaoCreate, MovimentacaoOut
from app.services.portfolio_service import q2, validar_sequencia_movimentacoes

router = APIRouter(
    prefix="/api/movimentacoes",
    tags=["movimentacoes"],
    dependencies=[Depends(require_auth)],
)


def _serializar_movimentacao(mov: Movimentacao) -> dict:
    """Converte modelo ORM de movimentação para resposta da API."""
    valor_bruto = Decimal(mov.quantidade) * Decimal(mov.preco_unitario)
    taxas = Decimal(mov.taxas)
    total = valor_bruto + taxas if mov.tipo == TipoMovimentacao.COMPRA else valor_bruto - taxas
    return {
        "id": mov.id,
        "ativo_id": mov.ativo_id,
        "ticker": mov.ativo_rel.ticker,
        "tipo_ativo": mov.ativo_rel.tipo,
        "tipo": mov.tipo,
        "quantidade": mov.quantidade,
        "preco_unitario": mov.preco_unitario,
        "taxas": mov.taxas,
        "valor_total": q2(total),
        "data_operacao": mov.data_operacao,
        "observacao": mov.observacao,
    }


@router.get("", response_model=list[MovimentacaoOut])
def listar_movimentacoes(
    ativo_id: int | None = None, db: Session = Depends(get_db)
) -> list[dict]:
    """Lista movimentações da mais recente para a mais antiga."""
    stmt = (
        select(Movimentacao)
        .options(joinedload(Movimentacao.ativo_rel))
        .order_by(Movimentacao.data_operacao.desc(), Movimentacao.id.desc())
    )
    if ativo_id is not None:
        stmt = stmt.where(Movimentacao.ativo_id == ativo_id)
    movs = db.scalars(stmt).all()
    return [_serializar_movimentacao(m) for m in movs]


@router.post("", response_model=MovimentacaoOut, status_code=status.HTTP_201_CREATED)
def criar_movimentacao(payload: MovimentacaoCreate, db: Session = Depends(get_db)) -> dict:
    """Registra compra ou venda validando saldo cronológico em custódia."""
    ativo = db.get(Ativo, payload.ativo_id)
    if not ativo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ativo não encontrado.")

    nova = Movimentacao(
        ativo_id=payload.ativo_id,
        tipo=payload.tipo.value,
        quantidade=payload.quantidade,
        preco_unitario=payload.preco_unitario,
        taxas=payload.taxas,
        data_operacao=payload.data_operacao,
        observacao=payload.observacao.strip() if payload.observacao else None,
    )

    existentes = list(
        db.scalars(select(Movimentacao).where(Movimentacao.ativo_id == payload.ativo_id)).all()
    )
    try:
        validar_sequencia_movimentacoes(ativo, [*existentes, nova])
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    db.add(nova)
    db.commit()
    db.refresh(nova)
    nova.ativo_rel = ativo
    return _serializar_movimentacao(nova)


@router.delete("/{mov_id}", status_code=status.HTTP_204_NO_CONTENT)
def remover_movimentacao(mov_id: int, db: Session = Depends(get_db)) -> None:
    """Remove movimentação preservando consistência cronológica das vendas."""
    mov = db.get(Movimentacao, mov_id)
    if not mov:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Movimentação não encontrada."
        )
    ativo = db.get(Ativo, mov.ativo_id)
    restantes = list(
        db.scalars(
            select(Movimentacao).where(
                Movimentacao.ativo_id == mov.ativo_id, Movimentacao.id != mov_id
            )
        ).all()
    )
    try:
        if ativo is not None:
            validar_sequencia_movimentacoes(ativo, restantes)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Exclusão invalidaria vendas posteriores: {exc}",
        ) from exc

    db.delete(mov)
    db.commit()
