"""Lets a turn left running by a crashed process be recognised and taken over"""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # `attempt` grows on every retry, so a slow earlier attempt cannot overwrite the result of a later one.
    op.execute("ALTER TABLE conversation_turns ADD COLUMN attempt INTEGER NOT NULL DEFAULT 1")
    op.execute("ALTER TABLE conversation_turns ADD COLUMN lease_expires_at TIMESTAMPTZ")
    op.execute("UPDATE conversation_turns SET lease_expires_at = now() WHERE status = 'running'")
    op.execute("""
        ALTER TABLE conversation_turns ADD CONSTRAINT ck_turns_running_has_lease
            CHECK (status <> 'running' OR lease_expires_at IS NOT NULL)
    """)


def downgrade() -> None:
    op.execute("ALTER TABLE conversation_turns DROP COLUMN lease_expires_at")
    op.execute("ALTER TABLE conversation_turns DROP COLUMN attempt")
