"""Create baseline relational schema.

Revision ID: 0001_baseline_schema
Revises:
Create Date: 2026-05-25

"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "0001_baseline_schema"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


RAW_FEATURE_COLUMNS: tuple[str, ...] = (
    "flow_duration",
    "total_fwd_packets",
    "total_backward_packets",
    "total_length_of_fwd_packets",
    "total_length_of_bwd_packets",
    "fwd_packet_length_max",
    "fwd_packet_length_min",
    "fwd_packet_length_mean",
    "fwd_packet_length_std",
    "bwd_packet_length_max",
    "bwd_packet_length_min",
    "bwd_packet_length_mean",
    "bwd_packet_length_std",
    "flow_bytes_s",
    "flow_packets_s",
    "flow_iat_mean",
    "flow_iat_std",
    "flow_iat_max",
    "flow_iat_min",
    "fwd_iat_total",
    "fwd_iat_mean",
    "fwd_iat_std",
    "fwd_iat_max",
    "fwd_iat_min",
    "bwd_iat_total",
    "bwd_iat_mean",
    "bwd_iat_std",
    "bwd_iat_max",
    "bwd_iat_min",
    "fwd_psh_flags",
    "bwd_psh_flags",
    "fwd_urg_flags",
    "bwd_urg_flags",
    "fwd_header_length",
    "bwd_header_length",
    "fwd_packets_s",
    "bwd_packets_s",
    "min_packet_length",
    "max_packet_length",
    "packet_length_mean",
    "packet_length_std",
    "packet_length_variance",
    "fin_flag_count",
    "syn_flag_count",
    "rst_flag_count",
    "psh_flag_count",
    "ack_flag_count",
    "urg_flag_count",
    "cwe_flag_count",
    "ece_flag_count",
    "down_up_ratio",
    "average_packet_size",
    "avg_fwd_segment_size",
    "avg_bwd_segment_size",
    "fwd_avg_bytes_bulk",
    "fwd_avg_packets_bulk",
    "fwd_avg_bulk_rate",
    "bwd_avg_bytes_bulk",
    "bwd_avg_packets_bulk",
    "bwd_avg_bulk_rate",
    "subflow_fwd_packets",
    "subflow_fwd_bytes",
    "subflow_bwd_packets",
    "subflow_bwd_bytes",
    "init_win_bytes_forward",
    "init_win_bytes_backward",
    "act_data_pkt_fwd",
    "min_seg_size_forward",
    "active_mean",
    "active_std",
    "active_max",
    "active_min",
    "idle_mean",
    "idle_std",
    "idle_max",
    "idle_min",
)

MODEL_FEATURE_COLUMNS: tuple[str, ...] = ("destination_port", *RAW_FEATURE_COLUMNS)


def _float_columns(names: tuple[str, ...], nullable: bool = True) -> list[sa.Column]:
    return [sa.Column(name, sa.Float(), nullable=nullable) for name in names]


def _set_sequence(table_name: str, id_column: str, value: int) -> None:
    op.execute(
        sa.text(
            "SELECT setval(pg_get_serial_sequence(:table_name, :id_column), :value, true)"
        ).bindparams(table_name=table_name, id_column=id_column, value=value)
    )


def upgrade() -> None:
    op.create_table(
        "import_batches",
        sa.Column("batch_id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("source_name", sa.String(length=255), nullable=False),
        sa.Column("source_type", sa.String(length=50), nullable=False),
        sa.Column("source_path", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="pending"),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("total_rows", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("imported_rows", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("failed_rows", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("skipped_rows", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("diagnostics_summary", sa.Text(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
    )
    op.create_index("ix_import_batches_status", "import_batches", ["status"])
    op.create_index("ix_import_batches_started_at", "import_batches", ["started_at"])
    op.create_index("ix_import_batches_source_name", "import_batches", ["source_name"])

    op.create_table(
        "labels",
        sa.Column("label_id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("label_name", sa.String(length=100), nullable=False),
        sa.Column("label_group", sa.String(length=100), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("severity", sa.String(length=50), nullable=True),
        sa.Column("is_attack", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("label_name", name="uq_labels_label_name"),
    )
    op.create_index("ix_labels_label_group", "labels", ["label_group"])
    op.create_index("ix_labels_is_attack", "labels", ["is_attack"])
    op.create_index("ix_labels_severity", "labels", ["severity"])

    op.create_table(
        "app_users",
        sa.Column("user_id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("username", sa.String(length=100), nullable=False),
        sa.Column("display_name", sa.String(length=255), nullable=True),
        sa.Column("role_name", sa.String(length=50), nullable=False, server_default="user"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("username", name="uq_app_users_username"),
    )
    op.create_index("ix_app_users_role_name", "app_users", ["role_name"])
    op.create_index("ix_app_users_is_active", "app_users", ["is_active"])

    op.create_table(
        "raw_cicids2017_flows",
        sa.Column("raw_flow_id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("batch_id", sa.BigInteger(), sa.ForeignKey("import_batches.batch_id"), nullable=False),
        sa.Column("source_row_number", sa.BigInteger(), nullable=True),
        sa.Column("raw_ingested_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("parse_error", sa.Text(), nullable=True),
        sa.Column("raw_line", sa.Text(), nullable=True),
        sa.Column("cic_flow_id", sa.String(length=255), nullable=True),
        sa.Column("source_ip", sa.String(length=64), nullable=True),
        sa.Column("source_port", sa.Float(), nullable=True),
        sa.Column("destination_ip", sa.String(length=64), nullable=True),
        sa.Column("destination_port", sa.Float(), nullable=True),
        sa.Column("protocol", sa.Float(), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column("label", sa.String(length=255), nullable=True),
        *_float_columns(RAW_FEATURE_COLUMNS),
    )
    op.create_index("ix_raw_cicids2017_flows_batch_id", "raw_cicids2017_flows", ["batch_id"])
    op.create_index("ix_raw_cicids2017_flows_cic_flow_id", "raw_cicids2017_flows", ["cic_flow_id"])
    op.create_index("ix_raw_cicids2017_flows_timestamp", "raw_cicids2017_flows", ["timestamp"])
    op.create_index("ix_raw_cicids2017_flows_label", "raw_cicids2017_flows", ["label"])
    op.create_index("ix_raw_cicids2017_flows_source_ip", "raw_cicids2017_flows", ["source_ip"])
    op.create_index("ix_raw_cicids2017_flows_destination_ip", "raw_cicids2017_flows", ["destination_ip"])

    op.create_table(
        "flows",
        sa.Column("flow_id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("raw_flow_id", sa.BigInteger(), sa.ForeignKey("raw_cicids2017_flows.raw_flow_id"), nullable=False),
        sa.Column("import_batch_id", sa.BigInteger(), sa.ForeignKey("import_batches.batch_id"), nullable=False),
        sa.Column("cic_flow_id", sa.String(length=255), nullable=True),
        sa.Column("source_ip", sa.String(length=64), nullable=True),
        sa.Column("source_port", sa.Integer(), nullable=True),
        sa.Column("destination_ip", sa.String(length=64), nullable=True),
        sa.Column("destination_port", sa.Integer(), nullable=True),
        sa.Column("protocol", sa.Integer(), nullable=True),
        sa.Column("flow_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column("flow_duration", sa.Float(), nullable=True),
        sa.Column("total_fwd_packets", sa.BigInteger(), nullable=True),
        sa.Column("total_backward_packets", sa.BigInteger(), nullable=True),
        sa.Column("total_length_fwd_packets", sa.Float(), nullable=True),
        sa.Column("total_length_bwd_packets", sa.Float(), nullable=True),
        sa.Column("raw_label", sa.String(length=255), nullable=True),
        sa.Column("normalized_label_id", sa.BigInteger(), sa.ForeignKey("labels.label_id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("raw_flow_id", name="uq_flows_raw_flow_id"),
    )
    op.create_index("ix_flows_import_batch_id", "flows", ["import_batch_id"])
    op.create_index("ix_flows_raw_flow_id", "flows", ["raw_flow_id"])
    op.create_index("ix_flows_flow_timestamp", "flows", ["flow_timestamp"])
    op.create_index("ix_flows_source_ip", "flows", ["source_ip"])
    op.create_index("ix_flows_destination_ip", "flows", ["destination_ip"])
    op.create_index("ix_flows_protocol", "flows", ["protocol"])
    op.create_index("ix_flows_raw_label", "flows", ["raw_label"])
    op.create_index("ix_flows_normalized_label_id", "flows", ["normalized_label_id"])
    op.create_index("ix_flows_timestamp_label", "flows", ["flow_timestamp", "normalized_label_id"])

    op.create_table(
        "flow_features_flat",
        sa.Column("flow_id", sa.BigInteger(), sa.ForeignKey("flows.flow_id"), primary_key=True),
        *_float_columns(MODEL_FEATURE_COLUMNS, nullable=False),
    )

    op.create_table(
        "raw_label_mappings",
        sa.Column("mapping_id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("raw_label", sa.String(length=255), nullable=False),
        sa.Column("normalized_label_id", sa.BigInteger(), sa.ForeignKey("labels.label_id"), nullable=False),
        sa.Column("dataset_name", sa.String(length=100), nullable=False, server_default="CIC-IDS2017"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("raw_label", "dataset_name", name="uq_raw_label_mappings_raw_dataset"),
    )
    op.create_index("ix_raw_label_mappings_raw_label", "raw_label_mappings", ["raw_label"])
    op.create_index("ix_raw_label_mappings_normalized_label_id", "raw_label_mappings", ["normalized_label_id"])
    op.create_index("ix_raw_label_mappings_is_active", "raw_label_mappings", ["is_active"])

    op.create_table(
        "model_versions",
        sa.Column("model_version_id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("model_name", sa.String(length=255), nullable=False),
        sa.Column("algorithm", sa.String(length=100), nullable=False),
        sa.Column("artifact_path", sa.Text(), nullable=False),
        sa.Column("scaler_path", sa.Text(), nullable=True),
        sa.Column("label_encoder_path", sa.Text(), nullable=True),
        sa.Column("feature_names_path", sa.Text(), nullable=True),
        sa.Column("trained_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("expected_feature_count", sa.BigInteger(), nullable=True),
        sa.Column("accuracy", sa.Float(), nullable=True),
        sa.Column("precision_macro", sa.Float(), nullable=True),
        sa.Column("recall_macro", sa.Float(), nullable=True),
        sa.Column("f1_macro", sa.Float(), nullable=True),
        sa.Column("metrics_json", sa.Text(), nullable=True),
    )
    op.create_index("ix_model_versions_is_active", "model_versions", ["is_active"])
    op.create_index("ix_model_versions_algorithm", "model_versions", ["algorithm"])
    op.create_index("ix_model_versions_created_at", "model_versions", ["created_at"])

    op.create_table(
        "prediction_batches",
        sa.Column("prediction_batch_id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("import_batch_id", sa.BigInteger(), sa.ForeignKey("import_batches.batch_id"), nullable=False),
        sa.Column("model_version_id", sa.BigInteger(), sa.ForeignKey("model_versions.model_version_id"), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="pending"),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("total_flows", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("predicted_flows", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("failed_flows", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("error_message", sa.Text(), nullable=True),
    )
    op.create_index("ix_prediction_batches_import_batch_id", "prediction_batches", ["import_batch_id"])
    op.create_index("ix_prediction_batches_model_version_id", "prediction_batches", ["model_version_id"])
    op.create_index("ix_prediction_batches_status", "prediction_batches", ["status"])
    op.create_index("ix_prediction_batches_started_at", "prediction_batches", ["started_at"])

    op.create_table(
        "predictions",
        sa.Column("prediction_id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("flow_id", sa.BigInteger(), sa.ForeignKey("flows.flow_id"), nullable=False),
        sa.Column("prediction_batch_id", sa.BigInteger(), sa.ForeignKey("prediction_batches.prediction_batch_id"), nullable=False),
        sa.Column("model_version_id", sa.BigInteger(), sa.ForeignKey("model_versions.model_version_id"), nullable=False),
        sa.Column("predicted_label_id", sa.BigInteger(), sa.ForeignKey("labels.label_id"), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("prediction_details", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("flow_id", name="uq_predictions_flow_id"),
    )
    op.create_index("ix_predictions_prediction_batch_id", "predictions", ["prediction_batch_id"])
    op.create_index("ix_predictions_model_version_id", "predictions", ["model_version_id"])
    op.create_index("ix_predictions_predicted_label_id", "predictions", ["predicted_label_id"])
    op.create_index("ix_predictions_created_at", "predictions", ["created_at"])

    op.create_table(
        "alerts",
        sa.Column("alert_id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("prediction_id", sa.BigInteger(), sa.ForeignKey("predictions.prediction_id"), nullable=False),
        sa.Column("flow_id", sa.BigInteger(), sa.ForeignKey("flows.flow_id"), nullable=False),
        sa.Column("alert_source", sa.String(length=50), nullable=False, server_default="prediction"),
        sa.Column("alert_type", sa.String(length=100), nullable=True),
        sa.Column("severity", sa.String(length=50), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="open"),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("assigned_to", sa.BigInteger(), sa.ForeignKey("app_users.user_id"), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.UniqueConstraint("prediction_id", name="uq_alerts_prediction_id"),
    )
    op.create_index("ix_alerts_flow_id", "alerts", ["flow_id"])
    op.create_index("ix_alerts_status", "alerts", ["status"])
    op.create_index("ix_alerts_severity", "alerts", ["severity"])
    op.create_index("ix_alerts_alert_source", "alerts", ["alert_source"])
    op.create_index("ix_alerts_created_at", "alerts", ["created_at"])
    op.create_index("ix_alerts_assigned_to", "alerts", ["assigned_to"])

    op.create_table(
        "audit_logs",
        sa.Column("audit_log_id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("actor", sa.BigInteger(), sa.ForeignKey("app_users.user_id"), nullable=True),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("entity_type", sa.String(length=100), nullable=False),
        sa.Column("entity_id", sa.BigInteger(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("details", sa.Text(), nullable=True),
    )
    op.create_index("ix_audit_logs_actor", "audit_logs", ["actor"])
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])
    op.create_index("ix_audit_logs_entity_type", "audit_logs", ["entity_type"])
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])

    _seed_baseline_data()


def _seed_baseline_data() -> None:
    labels_table = sa.table(
        "labels",
        sa.column("label_id", sa.BigInteger()),
        sa.column("label_name", sa.String()),
        sa.column("label_group", sa.String()),
        sa.column("description", sa.Text()),
        sa.column("severity", sa.String()),
        sa.column("is_attack", sa.Boolean()),
    )
    op.bulk_insert(
        labels_table,
        [
            {"label_id": 1, "label_name": "Benign", "label_group": "Benign", "description": "Normal traffic", "severity": "none", "is_attack": False},
            {"label_id": 2, "label_name": "Botnet", "label_group": "Attack", "description": "Botnet traffic", "severity": "high", "is_attack": True},
            {"label_id": 3, "label_name": "Brute Force", "label_group": "Attack", "description": "Brute force or related attack traffic", "severity": "high", "is_attack": True},
            {"label_id": 4, "label_name": "DoS/DDoS", "label_group": "Attack", "description": "Denial-of-service traffic", "severity": "critical", "is_attack": True},
            {"label_id": 5, "label_name": "Infiltration", "label_group": "Attack", "description": "Infiltration traffic", "severity": "critical", "is_attack": True},
            {"label_id": 6, "label_name": "PortScan", "label_group": "Attack", "description": "Port scan traffic", "severity": "medium", "is_attack": True},
            {"label_id": 7, "label_name": "Web Attack", "label_group": "Attack", "description": "Web application attack traffic", "severity": "high", "is_attack": True},
        ],
    )
    _set_sequence("labels", "label_id", 7)

    mappings_table = sa.table(
        "raw_label_mappings",
        sa.column("mapping_id", sa.BigInteger()),
        sa.column("raw_label", sa.String()),
        sa.column("normalized_label_id", sa.BigInteger()),
        sa.column("dataset_name", sa.String()),
        sa.column("notes", sa.Text()),
        sa.column("is_active", sa.Boolean()),
    )
    raw_mappings = [
        ("BENIGN", 1, "Raw CSV variant"),
        ("Benign", 1, "Notebook-compatible variant"),
        ("DoS Hulk", 4, "EDA notebook mapping"),
        ("DDoS", 4, "EDA notebook mapping"),
        ("DoS GoldenEye", 4, "EDA notebook mapping"),
        ("DoS slowloris", 4, "EDA notebook mapping"),
        ("DoS Slowhttptest", 4, "EDA notebook mapping"),
        ("PortScan", 6, "EDA notebook mapping"),
        ("Bot", 2, "EDA notebook mapping"),
        ("Web Attack - Brute Force", 7, "ASCII hyphen variant"),
        ("Web Attack - XSS", 7, "ASCII hyphen variant"),
        ("Web Attack - Sql Injection", 7, "ASCII hyphen variant"),
        ("Web Attack – Brute Force", 7, "EDA notebook dash variant"),
        ("Web Attack – XSS", 7, "EDA notebook dash variant"),
        ("Web Attack – Sql Injection", 7, "EDA notebook dash variant"),
        ("Infiltration", 5, "EDA notebook mapping"),
        ("FTP-Patator", 3, "EDA notebook mapping"),
        ("SSH-Patator", 3, "EDA notebook mapping"),
        ("Heartbleed", 3, "Confirmed by EDA notebook and processed counts"),
    ]
    op.bulk_insert(
        mappings_table,
        [
            {
                "mapping_id": idx,
                "raw_label": raw_label,
                "normalized_label_id": label_id,
                "dataset_name": "CIC-IDS2017",
                "notes": notes,
                "is_active": True,
            }
            for idx, (raw_label, label_id, notes) in enumerate(raw_mappings, start=1)
        ],
    )
    _set_sequence("raw_label_mappings", "mapping_id", len(raw_mappings))

    model_versions_table = sa.table(
        "model_versions",
        sa.column("model_version_id", sa.BigInteger()),
        sa.column("model_name", sa.String()),
        sa.column("algorithm", sa.String()),
        sa.column("artifact_path", sa.Text()),
        sa.column("scaler_path", sa.Text()),
        sa.column("label_encoder_path", sa.Text()),
        sa.column("feature_names_path", sa.Text()),
        sa.column("is_active", sa.Boolean()),
        sa.column("expected_feature_count", sa.BigInteger()),
    )
    op.bulk_insert(
        model_versions_table,
        [
            {
                "model_version_id": 1,
                "model_name": "baseline_random_forest",
                "algorithm": "RandomForestClassifier",
                "artifact_path": "models/random_forest_model.pkl",
                "scaler_path": "datasets/processed/scaler.pkl",
                "label_encoder_path": "datasets/processed/label_encoder.pkl",
                "feature_names_path": "models/feature_names.pkl",
                "is_active": True,
                "expected_feature_count": 77,
            }
        ],
    )
    _set_sequence("model_versions", "model_version_id", 1)

    users_table = sa.table(
        "app_users",
        sa.column("user_id", sa.BigInteger()),
        sa.column("username", sa.String()),
        sa.column("display_name", sa.String()),
        sa.column("role_name", sa.String()),
        sa.column("is_active", sa.Boolean()),
    )
    op.bulk_insert(
        users_table,
        [
            {
                "user_id": 1,
                "username": "system",
                "display_name": "System",
                "role_name": "system",
                "is_active": True,
            }
        ],
    )
    _set_sequence("app_users", "user_id", 1)


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("alerts")
    op.drop_table("predictions")
    op.drop_table("prediction_batches")
    op.drop_table("model_versions")
    op.drop_table("raw_label_mappings")
    op.drop_table("flow_features_flat")
    op.drop_table("flows")
    op.drop_table("raw_cicids2017_flows")
    op.drop_table("app_users")
    op.drop_table("labels")
    op.drop_table("import_batches")
