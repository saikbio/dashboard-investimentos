"""Schema inicial de ativos, movimentacoes e proventos.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-07
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ativos",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("ticker", sa.String(length=16), nullable=False),
        sa.Column("nome", sa.String(length=120), nullable=False),
        sa.Column("tipo", sa.String(length=10), nullable=False),
        sa.Column("setor", sa.String(length=80), nullable=True),
        sa.Column("preco_atual", sa.Numeric(precision=18, scale=4), server_default="0", nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ativo", sa.Boolean(), server_default="true", nullable=False),
        sa.Column(
            "criado_em",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint("tipo IN ('ACAO', 'FII')", name="ck_ativos_tipo"),
        sa.CheckConstraint("preco_atual >= 0", name="ck_ativos_preco_atual"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("ticker"),
    )
    op.create_index("ix_ativos_ticker", "ativos", ["ticker"], unique=True)

    op.create_table(
        "movimentacoes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("ativo_id", sa.Integer(), nullable=False),
        sa.Column("tipo", sa.String(length=10), nullable=False),
        sa.Column("quantidade", sa.Numeric(precision=18, scale=8), nullable=False),
        sa.Column("preco_unitario", sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column("taxas", sa.Numeric(precision=18, scale=2), server_default="0", nullable=False),
        sa.Column("data_operacao", sa.Date(), nullable=False),
        sa.Column("observacao", sa.Text(), nullable=True),
        sa.Column(
            "criado_em",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint("tipo IN ('COMPRA', 'VENDA')", name="ck_movimentacoes_tipo"),
        sa.CheckConstraint("quantidade > 0", name="ck_movimentacoes_quantidade"),
        sa.CheckConstraint("preco_unitario >= 0", name="ck_movimentacoes_preco_unitario"),
        sa.CheckConstraint("taxas >= 0", name="ck_movimentacoes_taxas"),
        sa.ForeignKeyConstraint(["ativo_id"], ["ativos.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_movimentacoes_ativo_id", "movimentacoes", ["ativo_id"], unique=False)
    op.create_index("ix_movimentacoes_data_operacao", "movimentacoes", ["data_operacao"], unique=False)
    op.create_index(
        "ix_movimentacoes_ativo_data", "movimentacoes", ["ativo_id", "data_operacao"], unique=False
    )

    op.create_table(
        "proventos",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("ativo_id", sa.Integer(), nullable=False),
        sa.Column("tipo", sa.String(length=20), nullable=False),
        sa.Column("valor_total", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("data_pagamento", sa.Date(), nullable=False),
        sa.Column("observacao", sa.Text(), nullable=True),
        sa.Column(
            "criado_em",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "tipo IN ('DIVIDENDO', 'JCP', 'RENDIMENTO_FII')", name="ck_proventos_tipo"
        ),
        sa.CheckConstraint("valor_total > 0", name="ck_proventos_valor_total"),
        sa.ForeignKeyConstraint(["ativo_id"], ["ativos.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_proventos_ativo_id", "proventos", ["ativo_id"], unique=False)
    op.create_index("ix_proventos_data_pagamento", "proventos", ["data_pagamento"], unique=False)
    op.create_index(
        "ix_proventos_ativo_data", "proventos", ["ativo_id", "data_pagamento"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_proventos_ativo_data", table_name="proventos")
    op.drop_index("ix_proventos_data_pagamento", table_name="proventos")
    op.drop_index("ix_proventos_ativo_id", table_name="proventos")
    op.drop_table("proventos")

    op.drop_index("ix_movimentacoes_ativo_data", table_name="movimentacoes")
    op.drop_index("ix_movimentacoes_data_operacao", table_name="movimentacoes")
    op.drop_index("ix_movimentacoes_ativo_id", table_name="movimentacoes")
    op.drop_table("movimentacoes")

    op.drop_index("ix_ativos_ticker", table_name="ativos")
    op.drop_table("ativos")
