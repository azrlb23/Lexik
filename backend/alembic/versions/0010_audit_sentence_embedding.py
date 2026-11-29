"""Add embedding vector(384) to audit_sentences for the assistant's retrieval index.

Revision ID: 0010_audit_sentence_embedding
Revises: 0009_email_verification_token_version
Create Date: 2026-11-29 00:00:00.000000
"""
from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0010_audit_sentence_embedding"
down_revision: str | None = "0009_email_verification_token_version"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("ALTER TABLE audit_sentences ADD COLUMN IF NOT EXISTS embedding vector(384)")


def downgrade() -> None:
    op.execute("ALTER TABLE audit_sentences DROP COLUMN IF EXISTS embedding")
