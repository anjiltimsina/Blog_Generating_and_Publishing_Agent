"""users and run owner

Revision ID: 0002
Revises: 0001
"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.add_column("runs", sa.Column("user_id", sa.String(36), nullable=True))
    op.create_index("ix_runs_user_id", "runs", ["user_id"])
    op.create_foreign_key("fk_runs_user_id_users", "runs", "users", ["user_id"], ["id"])


def downgrade() -> None:
    op.drop_constraint("fk_runs_user_id_users", "runs", type_="foreignkey")
    op.drop_index("ix_runs_user_id", table_name="runs")
    op.drop_column("runs", "user_id")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")