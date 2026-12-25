"""Conversations and their turns"""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE conversations (
            id UUID PRIMARY KEY,
            user_id UUID NOT NULL,
            title TEXT,
            status TEXT NOT NULL DEFAULT 'active',
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX ix_conversations_user_updated ON conversations (user_id, updated_at DESC)")
    op.execute("""
        CREATE TABLE conversation_turns (
            id UUID PRIMARY KEY,
            conversation_id UUID NOT NULL REFERENCES conversations (id) ON DELETE CASCADE,
            request_id UUID NOT NULL,
            turn_no BIGINT NOT NULL CONSTRAINT ck_turns_turn_no CHECK (turn_no > 0),
            status TEXT NOT NULL CONSTRAINT ck_turns_status
                CHECK (status IN ('running', 'completed', 'failed', 'awaiting_confirmation')),
            user_text TEXT NOT NULL,
            assistant_text TEXT,
            response_payload JSONB,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            completed_at TIMESTAMPTZ,
            CONSTRAINT uq_turns_turn_no UNIQUE (conversation_id, turn_no),
            CONSTRAINT uq_turns_request UNIQUE (conversation_id, request_id),
            CONSTRAINT ck_turns_completed_has_answer
                CHECK (status <> 'completed' OR (assistant_text IS NOT NULL AND completed_at IS NOT NULL))
        )
    """)
    # The prompt window reads the latest completed turns only.
    op.execute("""
        CREATE INDEX ix_turns_recent_completed ON conversation_turns (conversation_id, turn_no DESC)
        WHERE status = 'completed'
    """)
    # The database itself refuses a second active turn, whichever worker asks.
    op.execute("""
        CREATE UNIQUE INDEX uq_turns_one_running ON conversation_turns (conversation_id)
        WHERE status = 'running'
    """)


def downgrade() -> None:
    op.execute("DROP TABLE conversation_turns")
    op.execute("DROP TABLE conversations")
