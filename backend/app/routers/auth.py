"""Rotas de autenticação por senha única."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import get_settings
from app.core.security import create_access_token, require_auth, verify_password
from app.schemas import LoginRequest, TokenResponse

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest) -> TokenResponse:
    """Valida a senha única administrativa e emite JWT."""
    settings = get_settings()
    if not settings.admin_password_hash:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="ADMIN_PASSWORD_HASH não configurado no servidor.",
        )
    if not verify_password(payload.password, settings.admin_password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Senha inválida.",
        )
    return TokenResponse(access_token=create_access_token())


@router.get("/me")
def verificar_sessao(_: str = Depends(require_auth)) -> dict[str, bool]:
    """Confirma se o token JWT atual é válido."""
    return {"autenticado": True}
