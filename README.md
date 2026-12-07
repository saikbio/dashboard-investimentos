# Dashboard de Investimentos (Ações & FIIs)

Sistema pessoal de gestão patrimonial em **Dark Mode** com React + TypeScript, FastAPI, SQLAlchemy, Alembic e PostgreSQL, pronto para hospedagem no **Render** (`onrender.com`).

## Como gerar a senha única

Antes de rodar localmente ou publicar no Render, gere o hash Argon2 da sua senha de acesso:

```bash
cd backend
python3 scripts/gerar_hash_senha.py
```

Copie o valor de `ADMIN_PASSWORD_HASH=...` para o seu `.env` local (nunca versionado) ou para as variáveis de ambiente no painel do Render.

## Deploy no Render (`onrender.com`)

1. Suba este projeto para um repositório Git (GitHub/GitLab).
2. No Render, crie um novo **Blueprint** apontando para o repositório (ele lerá automaticamente o `render.yaml`, criando o **PostgreSQL gerenciado** `dashboard-investimentos-db` e o **Web Service Docker** `dashboard-investimentos`).
3. Nas variáveis de ambiente do serviço no Render, preencha:
   - `ADMIN_PASSWORD_HASH`: hash gerado pelo script acima.
   - `BRAPI_TOKEN` *(opcional)*: token gratuito da [brapi.dev](https://brapi.dev) para maior limite na atualização sob demanda de cotações.
   - `DATABASE_URL` e `JWT_SECRET` são configurados automaticamente pelo `render.yaml`.

## Execução Local (Backend)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload
```

## Backup do Banco

Com `DATABASE_URL` definida no ambiente:

```bash
./scripts/fazer_backup.sh
./scripts/restaurar_backup.sh backups/backup_YYYYMMDD_HHMMSS.sql.gz
```
