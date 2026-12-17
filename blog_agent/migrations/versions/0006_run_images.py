"""generated blog pictures, stored in the database and served publicly

Revision ID: 0006
Revises: 0005
"""
import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "run_images",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column(
            "run_id",
            sa.String(36),
            sa.ForeignKey("runs.id", name="fk_run_images_run_id_runs", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("mime", sa.String(32), nullable=False),
        sa.Column("data", sa.LargeBinary(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_run_images_run_id", "run_images", ["run_id"])


def downgrade() -> None:
    op.drop_index("ix_run_images_run_id", table_name="run_images")
    op.drop_table("run_images")