"""Testes de autenticação JWT, proteção de rotas e fluxo principal da API."""

from fastapi.testclient import TestClient
import httpx
import pytest

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import Base, get_engine, reset_db_cache
from app.main import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_api.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite+pysqlite:///{db_file}")
    monkeypatch.setenv("JWT_SECRET", "segredo-de-teste-super-seguro-123456")
    monkeypatch.setenv("ADMIN_PASSWORD_HASH", hash_password("senha-teste-123"))

    get_settings.cache_clear()
    reset_db_cache()
    Base.metadata.create_all(bind=get_engine())

    with TestClient(app) as test_client:
        yield test_client

    reset_db_cache()
    get_settings.cache_clear()


def test_rotas_privadas_exigem_autenticacao(client: TestClient):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    assert client.get("/api/dashboard").status_code == 401
    assert client.get("/api/ativos").status_code == 401
    assert client.post("/api/auth/login", json={"password": "errada"}).status_code == 401


def test_fluxo_completo_carteira_e_cotacoes(client: TestClient, monkeypatch):
    login = client.post("/api/auth/login", json={"password": "senha-teste-123"})
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Cadastra um FII
    res_ativo = client.post(
        "/api/ativos",
        headers=headers,
        json={"ticker": "mxrf11", "nome": "Maxi Renda FII", "tipo": "FII", "preco_atual": 10.0},
    )
    assert res_ativo.status_code == 201
    ativo_id = res_ativo.json()["id"]
    assert res_ativo.json()["ticker"] == "MXRF11"

    # Compra 100 cotas a R$ 9,50
    res_mov = client.post(
        "/api/movimentacoes",
        headers=headers,
        json={
            "ativo_id": ativo_id,
            "tipo": "COMPRA",
            "quantidade": 100,
            "preco_unitario": 9.5,
            "taxas": 0,
            "data_operacao": "2026-02-01",
        },
    )
    assert res_mov.status_code == 201

    # Lança provento
    res_prov = client.post(
        "/api/proventos",
        headers=headers,
        json={
            "ativo_id": ativo_id,
            "tipo": "RENDIMENTO_FII",
            "valor_total": 11.0,
            "data_pagamento": "2026-02-15",
        },
    )
    assert res_prov.status_code == 201

    # Mock da API brapi.dev para atualização sob demanda
    async def fake_get(self, url, headers=None):
        return httpx.Response(
            200,
            request=httpx.Request("GET", url),
            json={"results": [{"regularMarketPrice": 10.25}]},
        )

    monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)
    res_quote = client.post("/api/ativos/atualizar-cotacoes", headers=headers)
    assert res_quote.status_code == 200
    assert res_quote.json()["atualizados"][0]["preco_atual"] == 10.25

    # Valida dashboard consolidado
    dash = client.get("/api/dashboard", headers=headers)
    assert dash.status_code == 200
    data = dash.json()
    assert data["resumo"]["patrimonio_total"] == 1025.0
    assert data["resumo"]["valor_investido"] == 950.0
    assert data["resumo"]["lucro_nao_realizado"] == 75.0
    assert data["resumo"]["proventos_total"] == 11.0

    # Valida exportação de backup
    backup = client.get("/api/backup/export", headers=headers)
    assert backup.status_code == 200
    assert len(backup.json()["ativos"]) == 1
