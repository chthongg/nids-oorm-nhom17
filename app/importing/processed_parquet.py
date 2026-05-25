from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from sqlmodel import Session, select

from app.importing.column_maps import PARQUET_COLUMNS, PARQUET_TO_MODEL_FEATURE
from app.importing.validation import (
    RowValidationError,
    as_finite_float,
    as_safe_int,
    parse_timestamp,
    require_label,
)
from app.models.flows import MODEL_FEATURE_COLUMNS, Flow, FlowFeaturesFlat
from app.models.imports import ImportBatch, RawCICIDS2017Flow
from app.models.labels import Label


STRATIFIED_RANDOM_STATE = 42
STRATIFIED_QUOTA: dict[str, int] = {
    "Benign": 3_000,
    "DoS/DDoS": 2_000,
    "PortScan": 1_500,
    "Brute Force": 1_000,
    "Web Attack": 1_232,
    "Botnet": 1_232,
    "Infiltration": 36,
}
SOURCE_ROW_NUMBER_COLUMN = "__source_row_number"


@dataclass(frozen=True)
class ImportResult:
    batch_id: int
    total_rows: int
    imported_rows: int
    failed_rows: int
    skipped_rows: int
    status: str
    total_seconds: float
    read_sample_seconds: float
    insert_seconds: float


def import_processed_parquet_sample(
    session: Session,
    parquet_path: Path,
    *,
    limit: int = 10_000,
    mode: str = "head",
    chunk_size: int = 1_000,
) -> ImportResult:
    if mode not in {"head", "stratified"}:
        raise ValueError(f"unsupported import mode: {mode}")
    if limit <= 0:
        raise ValueError("limit must be positive")
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if not parquet_path.exists():
        raise FileNotFoundError(parquet_path)

    total_start = perf_counter()
    read_sample_start = perf_counter()
    if mode == "head":
        expected_rows = limit
        source_type = "processed_parquet"
        batch_iter = _iter_head_batches(parquet_path, limit=limit, chunk_size=chunk_size)
        diagnostics_prefix = f"mode={mode}; limit={limit}"
    else:
        expected_rows = sum(STRATIFIED_QUOTA.values())
        if limit != expected_rows:
            raise ValueError(f"stratified mode uses fixed quota total {expected_rows}; got limit={limit}")
        source_type = "processed_parquet_stratified"
        selected_positions = _select_stratified_source_rows(
            parquet_path,
            quota=STRATIFIED_QUOTA,
            random_state=STRATIFIED_RANDOM_STATE,
        )
        batch_iter = _iter_selected_batches(
            parquet_path,
            selected_positions=selected_positions,
            chunk_size=chunk_size,
        )
        diagnostics_prefix = (
            f"mode={mode}; quota={STRATIFIED_QUOTA}; random_state={STRATIFIED_RANDOM_STATE}"
        )
    read_sample_seconds = perf_counter() - read_sample_start

    labels_by_name = _load_labels_by_name(session)
    batch = ImportBatch(
        source_name=parquet_path.name,
        source_type=source_type,
        source_path=str(parquet_path),
        status="running",
        total_rows=expected_rows,
    )
    session.add(batch)
    session.flush()

    imported = 0
    insert_start = perf_counter()
    try:
        for frame, start_row in batch_iter:
            raw_rows: list[RawCICIDS2017Flow] = []
            flow_payloads: list[dict] = []
            feature_payloads: list[dict] = []

            for offset, record in enumerate(frame.to_dict("records")):
                source_row_number = _source_row_number(record, start_row, offset)
                raw_row, flow_payload, feature_payload = _build_rows(
                    record,
                    batch_id=batch.batch_id,
                    source_row_number=source_row_number,
                    labels_by_name=labels_by_name,
                )
                raw_rows.append(raw_row)
                flow_payloads.append(flow_payload)
                feature_payloads.append(feature_payload)

            session.add_all(raw_rows)
            session.flush()

            flows: list[Flow] = []
            for raw_row, payload in zip(raw_rows, flow_payloads, strict=True):
                flows.append(Flow(raw_flow_id=raw_row.raw_flow_id, **payload))
            session.add_all(flows)
            session.flush()

            features: list[FlowFeaturesFlat] = []
            for flow, payload in zip(flows, feature_payloads, strict=True):
                features.append(FlowFeaturesFlat(flow_id=flow.flow_id, **payload))
            session.add_all(features)
            session.flush()

            imported += len(raw_rows)

        batch.status = "completed"
        batch.imported_rows = imported
        batch.failed_rows = 0
        batch.skipped_rows = 0
        batch.diagnostics_summary = (
            f"{diagnostics_prefix}; chunk_size={chunk_size}; all-or-nothing import; "
            f"read_sample_seconds={read_sample_seconds:.3f}; "
            f"insert_seconds={perf_counter() - insert_start:.3f}"
        )
        session.add(batch)
        total_seconds = perf_counter() - total_start
        insert_seconds = perf_counter() - insert_start
        return ImportResult(
            batch_id=batch.batch_id,
            total_rows=expected_rows,
            imported_rows=imported,
            failed_rows=0,
            skipped_rows=0,
            status=batch.status,
            total_seconds=total_seconds,
            read_sample_seconds=read_sample_seconds,
            insert_seconds=insert_seconds,
        )
    except Exception as exc:
        batch.status = "failed"
        batch.failed_rows = expected_rows - imported
        batch.error_message = str(exc)
        session.add(batch)
        raise


def _load_labels_by_name(session: Session) -> dict[str, int]:
    rows = session.exec(select(Label)).all()
    labels = {row.label_name: row.label_id for row in rows}
    if not labels:
        raise RuntimeError("labels seed data is missing")
    return labels


def _iter_head_batches(parquet_path: Path, *, limit: int, chunk_size: int) -> Iterator[tuple[pd.DataFrame, int]]:
    parquet = pq.ParquetFile(parquet_path)
    emitted = 0
    for batch in parquet.iter_batches(batch_size=chunk_size, columns=list(PARQUET_COLUMNS)):
        if emitted >= limit:
            break
        frame = batch.to_pandas()
        remaining = limit - emitted
        if len(frame) > remaining:
            frame = frame.iloc[:remaining]
        start_row = emitted + 1
        emitted += len(frame)
        yield frame, start_row
    if emitted < limit:
        raise RuntimeError(f"parquet only yielded {emitted} rows, expected {limit}")


def _select_stratified_source_rows(
    parquet_path: Path,
    *,
    quota: dict[str, int],
    random_state: int,
) -> set[int]:
    positions_by_label = {label: [] for label in quota}
    emitted = 0
    parquet = pq.ParquetFile(parquet_path)
    for batch in parquet.iter_batches(batch_size=250_000, columns=["Label"]):
        labels = batch.column(0).to_pylist()
        for offset, label in enumerate(labels, start=1):
            if label in positions_by_label:
                positions_by_label[label].append(emitted + offset)
        emitted += len(labels)

    rng = np.random.default_rng(random_state)
    selected_positions: set[int] = set()
    for label, requested in quota.items():
        available_positions = positions_by_label[label]
        if len(available_positions) < requested:
            raise RuntimeError(
                f"stratified quota for {label!r} requests {requested} rows, "
                f"but only {len(available_positions)} are available"
            )
        if len(available_positions) == requested:
            selected = available_positions
        else:
            selected = rng.choice(available_positions, size=requested, replace=False).tolist()
        selected_positions.update(int(position) for position in selected)

    expected = sum(quota.values())
    if len(selected_positions) != expected:
        raise RuntimeError(f"selected {len(selected_positions)} unique rows, expected {expected}")
    return selected_positions


def _iter_selected_batches(
    parquet_path: Path,
    *,
    selected_positions: set[int],
    chunk_size: int,
) -> Iterator[tuple[pd.DataFrame, int | None]]:
    parquet = pq.ParquetFile(parquet_path)
    emitted = 0
    buffered_frames: list[pd.DataFrame] = []
    buffered_rows = 0

    for batch in parquet.iter_batches(batch_size=50_000, columns=list(PARQUET_COLUMNS)):
        frame = batch.to_pandas()
        source_row_numbers = np.arange(emitted + 1, emitted + len(frame) + 1)
        mask = np.fromiter(
            (int(position) in selected_positions for position in source_row_numbers),
            dtype=bool,
            count=len(source_row_numbers),
        )
        emitted += len(frame)
        if not mask.any():
            continue

        selected = frame.loc[mask].copy()
        selected[SOURCE_ROW_NUMBER_COLUMN] = source_row_numbers[mask]
        buffered_frames.append(selected)
        buffered_rows += len(selected)

        while buffered_rows >= chunk_size:
            combined = pd.concat(buffered_frames, ignore_index=True)
            yield combined.iloc[:chunk_size].copy(), None
            remainder = combined.iloc[chunk_size:].copy()
            buffered_frames = [remainder] if not remainder.empty else []
            buffered_rows = len(remainder)

    if buffered_frames:
        yield pd.concat(buffered_frames, ignore_index=True), None


def _source_row_number(record: dict, start_row: int | None, offset: int) -> int:
    value = record.pop(SOURCE_ROW_NUMBER_COLUMN, None)
    if value is not None:
        return int(value)
    if start_row is None:
        raise RuntimeError("source row number is missing for selected import frame")
    return start_row + offset


def _build_rows(
    record: dict,
    *,
    batch_id: int,
    source_row_number: int,
    labels_by_name: dict[str, int],
) -> tuple[RawCICIDS2017Flow, dict, dict]:
    label = require_label(record.get("Label"), source_row_number)
    if label not in labels_by_name:
        raise RowValidationError(f"row {source_row_number}: unknown normalized label {label!r}")

    timestamp = parse_timestamp(record.get("Timestamp"), source_row_number)
    feature_values = {
        model_field: as_finite_float(record[parquet_field], parquet_field, source_row_number)
        for model_field, parquet_field in PARQUET_TO_MODEL_FEATURE.items()
    }

    raw_row = RawCICIDS2017Flow(
        batch_id=batch_id,
        source_row_number=source_row_number,
        cic_flow_id=_optional_str(record.get("Flow ID")),
        source_ip=_optional_str(record.get("Source IP")),
        source_port=as_finite_float(record.get("Source Port"), "Source Port", source_row_number),
        destination_ip=_optional_str(record.get("Destination IP")),
        destination_port=feature_values["destination_port"],
        protocol=as_finite_float(record.get("Protocol"), "Protocol", source_row_number),
        timestamp=timestamp,
        label=label,
        **{name: value for name, value in feature_values.items() if name != "destination_port"},
    )

    flow_payload = {
        "import_batch_id": batch_id,
        "cic_flow_id": _optional_str(record.get("Flow ID")),
        "source_ip": _optional_str(record.get("Source IP")),
        "source_port": as_safe_int(record.get("Source Port"), "Source Port", source_row_number),
        "destination_ip": _optional_str(record.get("Destination IP")),
        "destination_port": as_safe_int(record.get("Destination Port"), "Destination Port", source_row_number),
        "protocol": as_safe_int(record.get("Protocol"), "Protocol", source_row_number),
        "flow_timestamp": timestamp,
        "flow_duration": feature_values["flow_duration"],
        "total_fwd_packets": as_safe_int(record.get("Total Fwd Packets"), "Total Fwd Packets", source_row_number),
        "total_backward_packets": as_safe_int(
            record.get("Total Backward Packets"), "Total Backward Packets", source_row_number
        ),
        "total_length_fwd_packets": feature_values["total_length_of_fwd_packets"],
        "total_length_bwd_packets": feature_values["total_length_of_bwd_packets"],
        "raw_label": label,
        "normalized_label_id": labels_by_name[label],
    }

    feature_payload = {name: feature_values[name] for name in MODEL_FEATURE_COLUMNS}
    return raw_row, flow_payload, feature_payload


def _optional_str(value: object) -> str | None:
    if value is None or pd.isna(value):
        return None
    return str(value)
