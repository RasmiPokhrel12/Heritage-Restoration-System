"""Store restoration category and the separate enhanced image path."""
from alembic import op
import sqlalchemy as sa


revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "artifacts",
        sa.Column("category", sa.String(length=50), nullable=False, server_default="Artifact"),
    )
    op.execute("UPDATE artifacts SET category = 'Monument' WHERE class_label IS NOT NULL")
    op.add_column(
        "restored_images",
        sa.Column("enhanced_path", sa.String(length=300), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("restored_images", "enhanced_path")
    op.drop_column("artifacts", "category")
