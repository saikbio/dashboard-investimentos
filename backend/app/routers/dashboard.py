"""Rota consolidada do dashboard patrimonial."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import require_auth
from app.db.session import get_db
from app.schemas import DashboardOut
from app.services.portfolio_service import obter_dashboard

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"], dependencies=[Depends(require_auth)])


@router.get("", response_model=DashboardOut)
def get_dashboard(db: Session = Depends(get_db)) -> dict:
    """Retorna KPIs, alocação, proventos mensais e posições calculadas."""
    return obter_dashboard(db)
