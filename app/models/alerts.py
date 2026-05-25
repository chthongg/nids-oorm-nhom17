from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.sql import func
from sqlmodel import Field, SQLModel


class Alert(SQLModel, table=True):
    __tablename__ = "alerts"
    __table_args__ = (
        UniqueConstraint("prediction_id", name="uq_alerts_prediction_id"),
        Index("ix_alerts_flow_id", "flow_id"),
        Index("ix_alerts_status", "status"),
        Index("ix_alerts_severity", "severity"),
        Index("ix_alerts_alert_source", "alert_source"),
        Index("ix_alerts_created_at", "created_at"),
        Index("ix_alerts_assigned_to", "assigned_to"),
    )

    alert_id: int | None = Field(
        default=None,
        sa_column=Column(BigInteger, primary_key=True, autoincrement=True),
    )
    prediction_id: int = Field(
        sa_column=Column(BigInteger, ForeignKey("predictions.prediction_id"), nullable=False)
    )
    flow_id: int = Field(sa_column=Column(BigInteger, ForeignKey("flows.flow_id"), nullable=False))
    alert_source: str = Field(default="prediction", sa_column=Column(String(50), nullable=False))
    alert_type: str | None = Field(default=None, sa_column=Column(String(100)))
    severity: str | None = Field(default=None, sa_column=Column(String(50)))
    status: str = Field(default="open", sa_column=Column(String(50), nullable=False))
    title: str = Field(sa_column=Column(String(255), nullable=False))
    description: str | None = Field(default=None, sa_column=Column(Text))
    created_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), server_default=func.now()),
    )
    updated_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), server_default=func.now()),
    )
    assigned_to: int | None = Field(default=None, sa_column=Column(BigInteger, ForeignKey("app_users.user_id")))
    version: int = Field(default=1, sa_column=Column(Integer, nullable=False, default=1))
