"""Ponto de entrada FastAPI: API REST, healthcheck e SPA React."""

from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.routers import ativos, auth, backup, dashboard, movimentacoes, proventos

settings = get_settings()

app = FastAPI(
    title="Dashboard de Investimentos API",
    version="1.0.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(ativos.router)
app.include_router(movimentacoes.router)
app.include_router(proventos.router)
app.include_router(backup.router)


@app.get("/api/health", tags=["health"])
def healthcheck(db: Session = Depends(get_db)) -> dict[str, str]:
    """Verifica conectividade com o banco de dados para o healthcheck do Render."""
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Banco de dados indisponível.",
        ) from exc
    return {"status": "ok"}


STATIC_DIR = Path(__file__).resolve().parents[1] / "static"
ASSETS_DIR = STATIC_DIR / "assets"

if ASSETS_DIR.is_dir():
    app.mount("/assets", StaticFiles(directory=str(ASSETS_DIR)), name="assets")


@app.get("/{full_path:path}", include_in_schema=False)
def servir_spa(full_path: str):
    """Serve o build React estático com fallback para rotas client-side."""
    if full_path.startswith("api/"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rota não encontrada.")
    index_file = STATIC_DIR / "index.html"
    if not index_file.is_file():
        return {"mensagem": "API ativa. Build do frontend ainda não gerado."}
    alvo = (STATIC_DIR / full_path).resolve()
    if full_path and alvo.is_file() and STATIC_DIR.resolve() in alvo.parents:
        return FileResponse(alvo)
    return FileResponse(index_file)
