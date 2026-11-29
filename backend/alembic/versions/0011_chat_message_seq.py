"""Add seq column and ordering index to chat_messages.

Revision ID: 0011_chat_message_seq
Revises: 0010_audit_sentence_embedding
Create Date: 2026-11-30
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0011_chat_message_seq"
down_revision = "0010_audit_sentence_embedding"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("chat_messages", sa.Column("seq", sa.Integer(), nullable=False, server_default="0"))
    op.create_index(
        "ix_chat_messages_session_order",
        "chat_messages",
        ["session_id", "created_at", "seq", "id"],
    )


def downgrade() -> None:
    op.drop_index("ix_chat_messages_session_order", table_name="chat_messages")
    op.drop_column("chat_messages", "seq")
