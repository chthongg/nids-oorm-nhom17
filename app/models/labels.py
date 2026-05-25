from sqlalchemy import BigInteger, Boolean, Column, ForeignKey, Index, String, Text, UniqueConstraint
from sqlmodel import Field, SQLModel


class Label(SQLModel, table=True):
    __tablename__ = "labels"
    __table_args__ = (
        UniqueConstraint("label_name", name="uq_labels_label_name"),
        Index("ix_labels_label_group", "label_group"),
        Index("ix_labels_is_attack", "is_attack"),
        Index("ix_labels_severity", "severity"),
    )

    label_id: int | None = Field(
        default=None,
        sa_column=Column(BigInteger, primary_key=True, autoincrement=True),
    )
    label_name: str = Field(sa_column=Column(String(100), nullable=False))
    label_group: str | None = Field(default=None, sa_column=Column(String(100)))
    description: str | None = Field(default=None, sa_column=Column(Text))
    severity: str | None = Field(default=None, sa_column=Column(String(50)))
    is_attack: bool = Field(default=True, sa_column=Column(Boolean, nullable=False, default=True))


class RawLabelMapping(SQLModel, table=True):
    __tablename__ = "raw_label_mappings"
    __table_args__ = (
        UniqueConstraint("raw_label", "dataset_name", name="uq_raw_label_mappings_raw_dataset"),
        Index("ix_raw_label_mappings_raw_label", "raw_label"),
        Index("ix_raw_label_mappings_normalized_label_id", "normalized_label_id"),
        Index("ix_raw_label_mappings_is_active", "is_active"),
    )

    mapping_id: int | None = Field(
        default=None,
        sa_column=Column(BigInteger, primary_key=True, autoincrement=True),
    )
    raw_label: str = Field(sa_column=Column(String(255), nullable=False))
    normalized_label_id: int = Field(
        sa_column=Column(BigInteger, ForeignKey("labels.label_id"), nullable=False)
    )
    dataset_name: str = Field(default="CIC-IDS2017", sa_column=Column(String(100), nullable=False))
    notes: str | None = Field(default=None, sa_column=Column(Text))
    is_active: bool = Field(default=True, sa_column=Column(Boolean, nullable=False, default=True))
