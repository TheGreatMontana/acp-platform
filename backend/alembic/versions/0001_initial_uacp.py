"""Initial UACP PostgreSQL/SQLAlchemy schema migration.

Revision ID: 0001_initial_uacp
Revises:
Create Date: 2026-12-15
"""
from alembic import op
from app.db.models import Base

revision = "0001_initial_uacp"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
