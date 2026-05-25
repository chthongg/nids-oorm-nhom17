from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects import postgresql
from sqlalchemy.sql import func
from sqlmodel import Field, SQLModel


MODEL_FEATURE_COLUMNS: tuple[str, ...] = (
    "destination_port",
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


class Flow(SQLModel, table=True):
    __tablename__ = "flows"
    __table_args__ = (
        UniqueConstraint("raw_flow_id", name="uq_flows_raw_flow_id"),
        Index("ix_flows_import_batch_id", "import_batch_id"),
        Index("ix_flows_raw_flow_id", "raw_flow_id"),
        Index("ix_flows_flow_timestamp", "flow_timestamp"),
        Index("ix_flows_source_ip", "source_ip"),
        Index("ix_flows_destination_ip", "destination_ip"),
        Index("ix_flows_protocol", "protocol"),
        Index("ix_flows_raw_label", "raw_label"),
        Index("ix_flows_normalized_label_id", "normalized_label_id"),
        Index("ix_flows_timestamp_label", "flow_timestamp", "normalized_label_id"),
    )

    flow_id: int | None = Field(
        default=None,
        sa_column=Column(BigInteger, primary_key=True, autoincrement=True),
    )
    raw_flow_id: int = Field(
        sa_column=Column(BigInteger, ForeignKey("raw_cicids2017_flows.raw_flow_id"), nullable=False)
    )
    import_batch_id: int = Field(
        sa_column=Column(BigInteger, ForeignKey("import_batches.batch_id"), nullable=False)
    )
    cic_flow_id: str | None = Field(default=None, sa_column=Column(String(255)))
    source_ip: str | None = Field(default=None, sa_column=Column(postgresql.INET()))
    source_port: int | None = Field(default=None, sa_column=Column(Integer))
    destination_ip: str | None = Field(default=None, sa_column=Column(postgresql.INET()))
    destination_port: int | None = Field(default=None, sa_column=Column(Integer))
    protocol: int | None = Field(default=None, sa_column=Column(Integer))
    flow_timestamp: datetime | None = Field(default=None, sa_column=Column(DateTime(timezone=True)))
    flow_duration: float | None = Field(default=None, sa_column=Column(Float))
    total_fwd_packets: int | None = Field(default=None, sa_column=Column(BigInteger))
    total_backward_packets: int | None = Field(default=None, sa_column=Column(BigInteger))
    total_length_fwd_packets: float | None = Field(default=None, sa_column=Column(Float))
    total_length_bwd_packets: float | None = Field(default=None, sa_column=Column(Float))
    raw_label: str | None = Field(default=None, sa_column=Column(String(255)))
    normalized_label_id: int = Field(
        sa_column=Column(BigInteger, ForeignKey("labels.label_id"), nullable=False)
    )
    created_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), server_default=func.now()),
    )


class FlowFeaturesFlat(SQLModel, table=True):
    __tablename__ = "flow_features_flat"

    flow_id: int = Field(
        sa_column=Column(
            BigInteger,
            ForeignKey("flows.flow_id"),
            primary_key=True,
            nullable=False,
        )
    )
    destination_port: float = Field(sa_column=Column(Float, nullable=False))
    flow_duration: float = Field(sa_column=Column(Float, nullable=False))
    total_fwd_packets: float = Field(sa_column=Column(Float, nullable=False))
    total_backward_packets: float = Field(sa_column=Column(Float, nullable=False))
    total_length_of_fwd_packets: float = Field(sa_column=Column(Float, nullable=False))
    total_length_of_bwd_packets: float = Field(sa_column=Column(Float, nullable=False))
    fwd_packet_length_max: float = Field(sa_column=Column(Float, nullable=False))
    fwd_packet_length_min: float = Field(sa_column=Column(Float, nullable=False))
    fwd_packet_length_mean: float = Field(sa_column=Column(Float, nullable=False))
    fwd_packet_length_std: float = Field(sa_column=Column(Float, nullable=False))
    bwd_packet_length_max: float = Field(sa_column=Column(Float, nullable=False))
    bwd_packet_length_min: float = Field(sa_column=Column(Float, nullable=False))
    bwd_packet_length_mean: float = Field(sa_column=Column(Float, nullable=False))
    bwd_packet_length_std: float = Field(sa_column=Column(Float, nullable=False))
    flow_bytes_s: float = Field(sa_column=Column(Float, nullable=False))
    flow_packets_s: float = Field(sa_column=Column(Float, nullable=False))
    flow_iat_mean: float = Field(sa_column=Column(Float, nullable=False))
    flow_iat_std: float = Field(sa_column=Column(Float, nullable=False))
    flow_iat_max: float = Field(sa_column=Column(Float, nullable=False))
    flow_iat_min: float = Field(sa_column=Column(Float, nullable=False))
    fwd_iat_total: float = Field(sa_column=Column(Float, nullable=False))
    fwd_iat_mean: float = Field(sa_column=Column(Float, nullable=False))
    fwd_iat_std: float = Field(sa_column=Column(Float, nullable=False))
    fwd_iat_max: float = Field(sa_column=Column(Float, nullable=False))
    fwd_iat_min: float = Field(sa_column=Column(Float, nullable=False))
    bwd_iat_total: float = Field(sa_column=Column(Float, nullable=False))
    bwd_iat_mean: float = Field(sa_column=Column(Float, nullable=False))
    bwd_iat_std: float = Field(sa_column=Column(Float, nullable=False))
    bwd_iat_max: float = Field(sa_column=Column(Float, nullable=False))
    bwd_iat_min: float = Field(sa_column=Column(Float, nullable=False))
    fwd_psh_flags: float = Field(sa_column=Column(Float, nullable=False))
    bwd_psh_flags: float = Field(sa_column=Column(Float, nullable=False))
    fwd_urg_flags: float = Field(sa_column=Column(Float, nullable=False))
    bwd_urg_flags: float = Field(sa_column=Column(Float, nullable=False))
    fwd_header_length: float = Field(sa_column=Column(Float, nullable=False))
    bwd_header_length: float = Field(sa_column=Column(Float, nullable=False))
    fwd_packets_s: float = Field(sa_column=Column(Float, nullable=False))
    bwd_packets_s: float = Field(sa_column=Column(Float, nullable=False))
    min_packet_length: float = Field(sa_column=Column(Float, nullable=False))
    max_packet_length: float = Field(sa_column=Column(Float, nullable=False))
    packet_length_mean: float = Field(sa_column=Column(Float, nullable=False))
    packet_length_std: float = Field(sa_column=Column(Float, nullable=False))
    packet_length_variance: float = Field(sa_column=Column(Float, nullable=False))
    fin_flag_count: float = Field(sa_column=Column(Float, nullable=False))
    syn_flag_count: float = Field(sa_column=Column(Float, nullable=False))
    rst_flag_count: float = Field(sa_column=Column(Float, nullable=False))
    psh_flag_count: float = Field(sa_column=Column(Float, nullable=False))
    ack_flag_count: float = Field(sa_column=Column(Float, nullable=False))
    urg_flag_count: float = Field(sa_column=Column(Float, nullable=False))
    cwe_flag_count: float = Field(sa_column=Column(Float, nullable=False))
    ece_flag_count: float = Field(sa_column=Column(Float, nullable=False))
    down_up_ratio: float = Field(sa_column=Column(Float, nullable=False))
    average_packet_size: float = Field(sa_column=Column(Float, nullable=False))
    avg_fwd_segment_size: float = Field(sa_column=Column(Float, nullable=False))
    avg_bwd_segment_size: float = Field(sa_column=Column(Float, nullable=False))
    fwd_avg_bytes_bulk: float = Field(sa_column=Column(Float, nullable=False))
    fwd_avg_packets_bulk: float = Field(sa_column=Column(Float, nullable=False))
    fwd_avg_bulk_rate: float = Field(sa_column=Column(Float, nullable=False))
    bwd_avg_bytes_bulk: float = Field(sa_column=Column(Float, nullable=False))
    bwd_avg_packets_bulk: float = Field(sa_column=Column(Float, nullable=False))
    bwd_avg_bulk_rate: float = Field(sa_column=Column(Float, nullable=False))
    subflow_fwd_packets: float = Field(sa_column=Column(Float, nullable=False))
    subflow_fwd_bytes: float = Field(sa_column=Column(Float, nullable=False))
    subflow_bwd_packets: float = Field(sa_column=Column(Float, nullable=False))
    subflow_bwd_bytes: float = Field(sa_column=Column(Float, nullable=False))
    init_win_bytes_forward: float = Field(sa_column=Column(Float, nullable=False))
    init_win_bytes_backward: float = Field(sa_column=Column(Float, nullable=False))
    act_data_pkt_fwd: float = Field(sa_column=Column(Float, nullable=False))
    min_seg_size_forward: float = Field(sa_column=Column(Float, nullable=False))
    active_mean: float = Field(sa_column=Column(Float, nullable=False))
    active_std: float = Field(sa_column=Column(Float, nullable=False))
    active_max: float = Field(sa_column=Column(Float, nullable=False))
    active_min: float = Field(sa_column=Column(Float, nullable=False))
    idle_mean: float = Field(sa_column=Column(Float, nullable=False))
    idle_std: float = Field(sa_column=Column(Float, nullable=False))
    idle_max: float = Field(sa_column=Column(Float, nullable=False))
    idle_min: float = Field(sa_column=Column(Float, nullable=False))
