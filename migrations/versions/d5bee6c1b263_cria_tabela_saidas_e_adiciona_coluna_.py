"""cria tabela saidas e adiciona coluna descrição

Revision ID: d5bee6c1b263
Revises: 55b19c9e6142
Create Date: 2026-11-18 17:06:08.513889

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd5bee6c1b263'
down_revision: Union[str, Sequence[str], None] = '55b19c9e6142'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "saidas",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("categoria", sa.String(length=80), nullable=False),
        sa.Column("valor", sa.Numeric(precision=9, scale=2), nullable=False),
        sa.Column("data", sa.Date(), nullable=False),
        sa.Column("descricao", sa.String(length=300), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )

    op.add_column(
        "entradas",
        sa.Column("descricao", sa.String(length=300), nullable=True),
    )


def downgrade() -> None:
    with op.batch_alter_table("entradas") as batch_op:
        batch_op.drop_column("descricao")
    op.drop_table("saidas")