"""Add Phase 02 object-relational optimized schema changes.

Revision ID: 0002_optimized_object_relational
Revises: 0001_baseline_schema
Create Date: 2026-05-26

"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "0002_optimized_object_relational"
down_revision: str | Sequence[str] | None = "0001_baseline_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.alter_column(
        "flows",
        "source_ip",
        existing_type=sa.String(length=64),
        type_=postgresql.INET(),
        existing_nullable=True,
        postgresql_using="source_ip::inet",
    )
    op.alter_column(
        "flows",
        "destination_ip",
        existing_type=sa.String(length=64),
        type_=postgresql.INET(),
        existing_nullable=True,
        postgresql_using="destination_ip::inet",
    )

    op.create_check_constraint(
        "ck_alerts_status_phase02",
        "alerts",
        "status in ('open', 'investigating', 'resolved', 'dismissed')",
    )
    op.create_check_constraint(
        "ck_alerts_severity_phase02",
        "alerts",
        "severity is null or severity in ('critical', 'high', 'medium')",
    )
    op.create_check_constraint(
        "ck_import_batches_status_phase02",
        "import_batches",
        "status in ('pending', 'running', 'completed', 'failed')",
    )
    op.create_check_constraint(
        "ck_prediction_batches_status_phase02",
        "prediction_batches",
        "status in ('pending', 'running', 'completed', 'failed')",
    )

    op.create_index(
        "ix_predictions_batch_flow",
        "predictions",
        ["prediction_batch_id", "flow_id"],
    )
    op.create_index(
        "ix_alerts_status_severity_id",
        "alerts",
        ["status", "severity", "alert_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_alerts_status_severity_id", table_name="alerts")
    op.drop_index("ix_predictions_batch_flow", table_name="predictions")

    op.drop_constraint("ck_prediction_batches_status_phase02", "prediction_batches", type_="check")
    op.drop_constraint("ck_import_batches_status_phase02", "import_batches", type_="check")
    op.drop_constraint("ck_alerts_severity_phase02", "alerts", type_="check")
    op.drop_constraint("ck_alerts_status_phase02", "alerts", type_="check")

    op.alter_column(
        "flows",
        "destination_ip",
        existing_type=postgresql.INET(),
        type_=sa.String(length=64),
        existing_nullable=True,
        postgresql_using="destination_ip::text",
    )
    op.alter_column(
        "flows",
        "source_ip",
        existing_type=postgresql.INET(),
        type_=sa.String(length=64),
        existing_nullable=True,
        postgresql_using="source_ip::text",
    )
