"""Add email_verified_at and token_version to users.

Revision ID: 0009_email_verification_token_version
Revises: 0008_add_tx_ref_idx
Create Date: 2026-11-29 00:00:00.000000
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009_email_verification_token_version"
down_revision: str | None = "0008_add_tx_ref_idx"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("token_version", sa.Integer(), nullable=False, server_default="0"))
    # Akun yang sudah ada dianggap terverifikasi agar tidak terkunci setelah migrasi.
    op.execute("UPDATE users SET email_verified_at = now() WHERE email_verified_at IS NULL")


def downgrade() -> None:
    op.drop_column("users", "token_version")
    op.drop_column("users", "email_verified_at")
