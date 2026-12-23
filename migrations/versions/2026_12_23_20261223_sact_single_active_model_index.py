"""Enforce single active ML model at the database layer.

Adds a partial unique index on ml_models(status) WHERE status = 'active'
(supported by both SQLite >= 3.8 and PostgreSQL) so concurrent promotions
cannot leave two models simultaneously active.

Revision ID: 20261223_sact
Revises: 20261106_bthr
Create Date: 2026-12-23
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "20261223_sact"
down_revision: Union[str, None] = "20261106_bthr"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_INDEX_NAME = "ux_ml_models_single_active"


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    if "ml_models" not in inspector.get_table_names():
        return
    existing_indexes = {idx["name"] for idx in inspector.get_indexes("ml_models")}
    if _INDEX_NAME in existing_indexes:
        return
    op.create_index(
        _INDEX_NAME,
        "ml_models",
        ["status"],
        unique=True,
        sqlite_where=sa.text("status = 'active'"),
        postgresql_where=sa.text("status = 'active'"),
    )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    if "ml_models" not in inspector.get_table_names():
        return
    existing_indexes = {idx["name"] for idx in inspector.get_indexes("ml_models")}
    if _INDEX_NAME not in existing_indexes:
        return
    op.drop_index(_INDEX_NAME, table_name="ml_models")
