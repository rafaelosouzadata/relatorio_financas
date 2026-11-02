"""normalizando membros

Revision ID: 55b19c9e6142
Revises: 42f7b42bef82
Create Date: 2026-11-02 19:33:32.316751

"""
from typing import Sequence, Union
"""normaliza membros"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '55b19c9e6142'
down_revision: Union[str, Sequence[str], None] = '42f7b42bef82'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    op.create_table(
        "membros",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nome", sa.String(80), nullable=False),
        sa.Column("cargo", sa.String(20), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_membros"),
    )

    op.execute("""
        INSERT INTO membros (nome, cargo)
        SELECT membro, cargo FROM (
            SELECT membro, cargo,
                   ROW_NUMBER() OVER (
                       PARTITION BY membro ORDER BY data DESC, id DESC
                   ) AS ordem
            FROM entradas
        )
        WHERE ordem = 1
    """)

    op.create_table(
        "entradas_temp",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("id_membro", sa.Integer(), nullable=True),
        sa.Column("valor", sa.Numeric(9, 2), nullable=False),
        sa.Column("data", sa.Date(), nullable=False),
        sa.Column("categoria", sa.String(20), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_entradas"),
        sa.ForeignKeyConstraint(
            ["id_membro"], ["membros.id"],
            name="fk_entradas_id_membro_membros",
            ondelete="SET NULL",
        ),
    )

    op.execute("""
        INSERT INTO entradas_temp (id, id_membro, valor, data, categoria)
        SELECT e.id, m.id, e.valor, e.data, e.categoria
        FROM entradas e
        LEFT JOIN membros m ON m.nome = e.membro
    """)

    op.drop_table("entradas")
    op.rename_table("entradas_temp", "entradas")


def downgrade():
    op.create_table(
        "entradas_antiga",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("membro", sa.String(80), nullable=False),
        sa.Column("cargo", sa.String(20), nullable=False),
        sa.Column("valor", sa.Numeric(9, 2), nullable=False),
        sa.Column("data", sa.Date(), nullable=False),
        sa.Column("categoria", sa.String(20), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_entradas"),
    )

    op.execute("""
        INSERT INTO entradas_antiga (id, membro, cargo, valor, data, categoria)
        SELECT e.id, m.nome, m.cargo, e.valor, e.data, e.categoria
        FROM entradas e
        JOIN membros m ON m.id = e.id_membro
    """)

    op.drop_table("entradas")
    op.rename_table("entradas_antiga", "entradas")
    op.drop_table("membros")