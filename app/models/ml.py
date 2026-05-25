from datetime import datetime

from sqlalchemy import BigInteger, Boolean, Column, DateTime, Float, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.sql import func
from sqlmodel import Field, SQLModel


class ModelVersion(SQLModel, table=True):
    __tablename__ = "model_versions"
    __table_args__ = (
        Index("ix_model_versions_is_active", "is_active"),
        Index("ix_model_versions_algorithm", "algorithm"),
        Index("ix_model_versions_created_at", "created_at"),
    )

    model_version_id: int | None = Field(
        default=None,
        sa_column=Column(BigInteger, primary_key=True, autoincrement=True),
    )
    model_name: str = Field(sa_column=Column(String(255), nullable=False))
    algorithm: str = Field(sa_column=Column(String(100), nullable=False))
    artifact_path: str = Field(sa_column=Column(Text, nullable=False))
    scaler_path: str | None = Field(default=None, sa_column=Column(Text))
    label_encoder_path: str | None = Field(default=None, sa_column=Column(Text))
    feature_names_path: str | None = Field(default=None, sa_column=Column(Text))
    trained_at: datetime | None = Field(default=None, sa_column=Column(DateTime(timezone=True)))
    created_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), server_default=func.now()),
    )
    is_active: bool = Field(default=False, sa_column=Column(Boolean, nullable=False, default=False))
    expected_feature_count: int | None = Field(default=None, sa_column=Column(BigInteger))
    accuracy: float | None = Field(default=None, sa_column=Column(Float))
    precision_macro: float | None = Field(default=None, sa_column=Column(Float))
    recall_macro: float | None = Field(default=None, sa_column=Column(Float))
    f1_macro: float | None = Field(default=None, sa_column=Column(Float))
    metrics_json: str | None = Field(default=None, sa_column=Column(Text))


class PredictionBatch(SQLModel, table=True):
    __tablename__ = "prediction_batches"
    __table_args__ = (
        Index("ix_prediction_batches_import_batch_id", "import_batch_id"),
        Index("ix_prediction_batches_model_version_id", "model_version_id"),
        Index("ix_prediction_batches_status", "status"),
        Index("ix_prediction_batches_started_at", "started_at"),
    )

    prediction_batch_id: int | None = Field(
        default=None,
        sa_column=Column(BigInteger, primary_key=True, autoincrement=True),
    )
    import_batch_id: int = Field(
        sa_column=Column(BigInteger, ForeignKey("import_batches.batch_id"), nullable=False)
    )
    model_version_id: int = Field(
        sa_column=Column(BigInteger, ForeignKey("model_versions.model_version_id"), nullable=False)
    )
    status: str = Field(default="pending", sa_column=Column(String(50), nullable=False))
    started_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), server_default=func.now()),
    )
    finished_at: datetime | None = Field(default=None, sa_column=Column(DateTime(timezone=True)))
    total_flows: int = Field(default=0, sa_column=Column(BigInteger, nullable=False, default=0))
    predicted_flows: int = Field(default=0, sa_column=Column(BigInteger, nullable=False, default=0))
    failed_flows: int = Field(default=0, sa_column=Column(BigInteger, nullable=False, default=0))
    error_message: str | None = Field(default=None, sa_column=Column(Text))


class Prediction(SQLModel, table=True):
    __tablename__ = "predictions"
    __table_args__ = (
        UniqueConstraint("flow_id", name="uq_predictions_flow_id"),
        Index("ix_predictions_prediction_batch_id", "prediction_batch_id"),
        Index("ix_predictions_model_version_id", "model_version_id"),
        Index("ix_predictions_predicted_label_id", "predicted_label_id"),
        Index("ix_predictions_created_at", "created_at"),
    )

    prediction_id: int | None = Field(
        default=None,
        sa_column=Column(BigInteger, primary_key=True, autoincrement=True),
    )
    flow_id: int = Field(sa_column=Column(BigInteger, ForeignKey("flows.flow_id"), nullable=False))
    prediction_batch_id: int = Field(
        sa_column=Column(BigInteger, ForeignKey("prediction_batches.prediction_batch_id"), nullable=False)
    )
    model_version_id: int = Field(
        sa_column=Column(BigInteger, ForeignKey("model_versions.model_version_id"), nullable=False)
    )
    predicted_label_id: int = Field(
        sa_column=Column(BigInteger, ForeignKey("labels.label_id"), nullable=False)
    )
    confidence: float | None = Field(default=None, sa_column=Column(Float))
    prediction_details: str | None = Field(default=None, sa_column=Column(Text))
    created_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), server_default=func.now()),
    )
