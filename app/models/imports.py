from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Float, ForeignKey, Index, String, Text
from sqlalchemy.sql import func
from sqlmodel import Field, SQLModel


class ImportBatch(SQLModel, table=True):
    __tablename__ = "import_batches"
    __table_args__ = (
        Index("ix_import_batches_status", "status"),
        Index("ix_import_batches_started_at", "started_at"),
        Index("ix_import_batches_source_name", "source_name"),
    )

    batch_id: int | None = Field(
        default=None,
        sa_column=Column(BigInteger, primary_key=True, autoincrement=True),
    )
    source_name: str = Field(sa_column=Column(String(255), nullable=False))
    source_type: str = Field(sa_column=Column(String(50), nullable=False))
    source_path: str | None = Field(default=None, sa_column=Column(Text))
    status: str = Field(default="pending", sa_column=Column(String(50), nullable=False))
    started_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), server_default=func.now()),
    )
    finished_at: datetime | None = Field(default=None, sa_column=Column(DateTime(timezone=True)))
    total_rows: int = Field(default=0, sa_column=Column(BigInteger, nullable=False, default=0))
    imported_rows: int = Field(default=0, sa_column=Column(BigInteger, nullable=False, default=0))
    failed_rows: int = Field(default=0, sa_column=Column(BigInteger, nullable=False, default=0))
    skipped_rows: int = Field(default=0, sa_column=Column(BigInteger, nullable=False, default=0))
    diagnostics_summary: str | None = Field(default=None, sa_column=Column(Text))
    error_message: str | None = Field(default=None, sa_column=Column(Text))


class RawCICIDS2017Flow(SQLModel, table=True):
    __tablename__ = "raw_cicids2017_flows"
    __table_args__ = (
        Index("ix_raw_cicids2017_flows_batch_id", "batch_id"),
        Index("ix_raw_cicids2017_flows_cic_flow_id", "cic_flow_id"),
        Index("ix_raw_cicids2017_flows_timestamp", "timestamp"),
        Index("ix_raw_cicids2017_flows_label", "label"),
        Index("ix_raw_cicids2017_flows_source_ip", "source_ip"),
        Index("ix_raw_cicids2017_flows_destination_ip", "destination_ip"),
    )

    raw_flow_id: int | None = Field(
        default=None,
        sa_column=Column(BigInteger, primary_key=True, autoincrement=True),
    )
    batch_id: int = Field(sa_column=Column(BigInteger, ForeignKey("import_batches.batch_id"), nullable=False))
    source_row_number: int | None = Field(default=None, sa_column=Column(BigInteger))
    raw_ingested_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), server_default=func.now()),
    )
    parse_error: str | None = Field(default=None, sa_column=Column(Text))
    raw_line: str | None = Field(default=None, sa_column=Column(Text))

    cic_flow_id: str | None = Field(default=None, sa_column=Column(String(255)))
    source_ip: str | None = Field(default=None, sa_column=Column(String(64)))
    source_port: float | None = Field(default=None, sa_column=Column(Float))
    destination_ip: str | None = Field(default=None, sa_column=Column(String(64)))
    destination_port: float | None = Field(default=None, sa_column=Column(Float))
    protocol: float | None = Field(default=None, sa_column=Column(Float))
    timestamp: datetime | None = Field(default=None, sa_column=Column(DateTime(timezone=True)))
    label: str | None = Field(default=None, sa_column=Column(String(255)))

    flow_duration: float | None = Field(default=None, sa_column=Column(Float))
    total_fwd_packets: float | None = Field(default=None, sa_column=Column(Float))
    total_backward_packets: float | None = Field(default=None, sa_column=Column(Float))
    total_length_of_fwd_packets: float | None = Field(default=None, sa_column=Column(Float))
    total_length_of_bwd_packets: float | None = Field(default=None, sa_column=Column(Float))
    fwd_packet_length_max: float | None = Field(default=None, sa_column=Column(Float))
    fwd_packet_length_min: float | None = Field(default=None, sa_column=Column(Float))
    fwd_packet_length_mean: float | None = Field(default=None, sa_column=Column(Float))
    fwd_packet_length_std: float | None = Field(default=None, sa_column=Column(Float))
    bwd_packet_length_max: float | None = Field(default=None, sa_column=Column(Float))
    bwd_packet_length_min: float | None = Field(default=None, sa_column=Column(Float))
    bwd_packet_length_mean: float | None = Field(default=None, sa_column=Column(Float))
    bwd_packet_length_std: float | None = Field(default=None, sa_column=Column(Float))
    flow_bytes_s: float | None = Field(default=None, sa_column=Column(Float))
    flow_packets_s: float | None = Field(default=None, sa_column=Column(Float))
    flow_iat_mean: float | None = Field(default=None, sa_column=Column(Float))
    flow_iat_std: float | None = Field(default=None, sa_column=Column(Float))
    flow_iat_max: float | None = Field(default=None, sa_column=Column(Float))
    flow_iat_min: float | None = Field(default=None, sa_column=Column(Float))
    fwd_iat_total: float | None = Field(default=None, sa_column=Column(Float))
    fwd_iat_mean: float | None = Field(default=None, sa_column=Column(Float))
    fwd_iat_std: float | None = Field(default=None, sa_column=Column(Float))
    fwd_iat_max: float | None = Field(default=None, sa_column=Column(Float))
    fwd_iat_min: float | None = Field(default=None, sa_column=Column(Float))
    bwd_iat_total: float | None = Field(default=None, sa_column=Column(Float))
    bwd_iat_mean: float | None = Field(default=None, sa_column=Column(Float))
    bwd_iat_std: float | None = Field(default=None, sa_column=Column(Float))
    bwd_iat_max: float | None = Field(default=None, sa_column=Column(Float))
    bwd_iat_min: float | None = Field(default=None, sa_column=Column(Float))
    fwd_psh_flags: float | None = Field(default=None, sa_column=Column(Float))
    bwd_psh_flags: float | None = Field(default=None, sa_column=Column(Float))
    fwd_urg_flags: float | None = Field(default=None, sa_column=Column(Float))
    bwd_urg_flags: float | None = Field(default=None, sa_column=Column(Float))
    fwd_header_length: float | None = Field(default=None, sa_column=Column(Float))
    bwd_header_length: float | None = Field(default=None, sa_column=Column(Float))
    fwd_packets_s: float | None = Field(default=None, sa_column=Column(Float))
    bwd_packets_s: float | None = Field(default=None, sa_column=Column(Float))
    min_packet_length: float | None = Field(default=None, sa_column=Column(Float))
    max_packet_length: float | None = Field(default=None, sa_column=Column(Float))
    packet_length_mean: float | None = Field(default=None, sa_column=Column(Float))
    packet_length_std: float | None = Field(default=None, sa_column=Column(Float))
    packet_length_variance: float | None = Field(default=None, sa_column=Column(Float))
    fin_flag_count: float | None = Field(default=None, sa_column=Column(Float))
    syn_flag_count: float | None = Field(default=None, sa_column=Column(Float))
    rst_flag_count: float | None = Field(default=None, sa_column=Column(Float))
    psh_flag_count: float | None = Field(default=None, sa_column=Column(Float))
    ack_flag_count: float | None = Field(default=None, sa_column=Column(Float))
    urg_flag_count: float | None = Field(default=None, sa_column=Column(Float))
    cwe_flag_count: float | None = Field(default=None, sa_column=Column(Float))
    ece_flag_count: float | None = Field(default=None, sa_column=Column(Float))
    down_up_ratio: float | None = Field(default=None, sa_column=Column(Float))
    average_packet_size: float | None = Field(default=None, sa_column=Column(Float))
    avg_fwd_segment_size: float | None = Field(default=None, sa_column=Column(Float))
    avg_bwd_segment_size: float | None = Field(default=None, sa_column=Column(Float))
    fwd_avg_bytes_bulk: float | None = Field(default=None, sa_column=Column(Float))
    fwd_avg_packets_bulk: float | None = Field(default=None, sa_column=Column(Float))
    fwd_avg_bulk_rate: float | None = Field(default=None, sa_column=Column(Float))
    bwd_avg_bytes_bulk: float | None = Field(default=None, sa_column=Column(Float))
    bwd_avg_packets_bulk: float | None = Field(default=None, sa_column=Column(Float))
    bwd_avg_bulk_rate: float | None = Field(default=None, sa_column=Column(Float))
    subflow_fwd_packets: float | None = Field(default=None, sa_column=Column(Float))
    subflow_fwd_bytes: float | None = Field(default=None, sa_column=Column(Float))
    subflow_bwd_packets: float | None = Field(default=None, sa_column=Column(Float))
    subflow_bwd_bytes: float | None = Field(default=None, sa_column=Column(Float))
    init_win_bytes_forward: float | None = Field(default=None, sa_column=Column(Float))
    init_win_bytes_backward: float | None = Field(default=None, sa_column=Column(Float))
    act_data_pkt_fwd: float | None = Field(default=None, sa_column=Column(Float))
    min_seg_size_forward: float | None = Field(default=None, sa_column=Column(Float))
    active_mean: float | None = Field(default=None, sa_column=Column(Float))
    active_std: float | None = Field(default=None, sa_column=Column(Float))
    active_max: float | None = Field(default=None, sa_column=Column(Float))
    active_min: float | None = Field(default=None, sa_column=Column(Float))
    idle_mean: float | None = Field(default=None, sa_column=Column(Float))
    idle_std: float | None = Field(default=None, sa_column=Column(Float))
    idle_max: float | None = Field(default=None, sa_column=Column(Float))
    idle_min: float | None = Field(default=None, sa_column=Column(Float))
