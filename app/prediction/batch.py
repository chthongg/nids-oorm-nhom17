from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sqlalchemy import func
from sqlmodel import Session, select

from app.importing.column_maps import PARQUET_TO_MODEL_FEATURE
from app.models.alerts import Alert
from app.models.flows import MODEL_FEATURE_COLUMNS, Flow, FlowFeaturesFlat
from app.models.labels import Label
from app.models.ml import ModelVersion, Prediction, PredictionBatch


PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class PredictionBatchResult:
    prediction_batch_id: int
    import_batch_id: int
    model_version_id: int
    status: str
    total_flows: int
    predicted_flows: int
    failed_flows: int
    alerts_created: int


@dataclass(frozen=True)
class ModelArtifacts:
    model: Any
    scaler: Any
    label_encoder: Any
    feature_names: list[str]


@dataclass(frozen=True)
class ModelVersionConfig:
    model_version_id: int
    artifact_path: str
    scaler_path: str | None
    label_encoder_path: str | None
    feature_names_path: str | None


def run_prediction_batch(engine: Any, *, import_batch_id: int, chunk_size: int = 1_000) -> PredictionBatchResult:
    if import_batch_id <= 0:
        raise ValueError("import_batch_id must be positive")
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    prediction_batch_id: int | None = None
    model_version_id: int | None = None
    model_config: ModelVersionConfig | None = None
    try:
        with Session(engine) as session:
            with session.begin():
                model_version = _load_active_model_version(session)
                model_config = _model_version_config(model_version)
                batch = PredictionBatch(
                    import_batch_id=import_batch_id,
                    model_version_id=model_config.model_version_id,
                    status="running",
                )
                session.add(batch)
                session.flush()
                prediction_batch_id = _require_id(batch.prediction_batch_id, "prediction_batch_id")
                model_version_id = model_config.model_version_id

        if model_config is None:
            raise RuntimeError("active model version was not loaded")
        artifacts = _load_model_artifacts(model_config)
        _validate_feature_order(artifacts.feature_names)
        _validate_model_feature_counts(artifacts)

        with Session(engine) as session:
            with session.begin():
                return _execute_prediction_batch(
                    session,
                    prediction_batch_id=prediction_batch_id,
                    import_batch_id=import_batch_id,
                    model_version_id=model_version_id,
                    artifacts=artifacts,
                    chunk_size=chunk_size,
                )
    except Exception as exc:
        if prediction_batch_id is not None:
            _mark_prediction_batch_failed(engine, prediction_batch_id, str(exc))
        raise


def _execute_prediction_batch(
    session: Session,
    *,
    prediction_batch_id: int,
    import_batch_id: int,
    model_version_id: int,
    artifacts: ModelArtifacts,
    chunk_size: int,
) -> PredictionBatchResult:
    batch = session.get(PredictionBatch, prediction_batch_id)
    if batch is None:
        raise RuntimeError(f"prediction batch {prediction_batch_id} no longer exists")

    labels_by_name, labels_by_id = _load_labels(session)
    total_flows = _count_eligible_flows(session, import_batch_id)
    predicted_flows = 0
    alerts_created = 0

    while True:
        rows = _load_eligible_feature_rows(session, import_batch_id, chunk_size)
        if not rows:
            break

        flow_ids, feature_matrix = _build_feature_matrix(rows)
        scaled_features = _scale_feature_matrix(artifacts.scaler, feature_matrix, artifacts.feature_names)
        predicted_classes = artifacts.model.predict(scaled_features)
        predicted_labels = artifacts.label_encoder.inverse_transform(predicted_classes)
        confidences = _predict_confidences(artifacts.model, scaled_features, predicted_classes)

        predictions: list[Prediction] = []
        for flow_id, label_name, confidence, predicted_class in zip(
            flow_ids, predicted_labels, confidences, predicted_classes, strict=True
        ):
            label_id = _label_id_for_name(labels_by_name, str(label_name))
            predictions.append(
                Prediction(
                    flow_id=flow_id,
                    prediction_batch_id=prediction_batch_id,
                    model_version_id=model_version_id,
                    predicted_label_id=label_id,
                    confidence=confidence,
                    prediction_details=json.dumps(
                        {
                            "model_class": int(predicted_class),
                            "label_name": str(label_name),
                        },
                        sort_keys=True,
                    ),
                )
            )

        session.add_all(predictions)
        session.flush()

        alerts = [
            _build_alert(prediction, labels_by_id[_require_id(prediction.predicted_label_id, "predicted_label_id")])
            for prediction in predictions
            if labels_by_id[_require_id(prediction.predicted_label_id, "predicted_label_id")].label_name != "Benign"
        ]
        session.add_all(alerts)

        predicted_flows += len(predictions)
        alerts_created += len(alerts)

    batch.status = "completed"
    batch.finished_at = datetime.now(UTC)
    batch.total_flows = total_flows
    batch.predicted_flows = predicted_flows
    batch.failed_flows = total_flows - predicted_flows
    session.add(batch)

    return PredictionBatchResult(
        prediction_batch_id=prediction_batch_id,
        import_batch_id=import_batch_id,
        model_version_id=model_version_id,
        status=batch.status,
        total_flows=total_flows,
        predicted_flows=predicted_flows,
        failed_flows=batch.failed_flows,
        alerts_created=alerts_created,
    )


def _load_active_model_version(session: Session) -> ModelVersion:
    rows = session.exec(select(ModelVersion).where(ModelVersion.is_active.is_(True))).all()
    if len(rows) != 1:
        raise RuntimeError(f"expected exactly one active model version, found {len(rows)}")
    model_version = rows[0]
    if model_version.expected_feature_count is not None and model_version.expected_feature_count != len(
        MODEL_FEATURE_COLUMNS
    ):
        raise RuntimeError(
            "active model expected feature count does not match "
            f"MODEL_FEATURE_COLUMNS: {model_version.expected_feature_count} != {len(MODEL_FEATURE_COLUMNS)}"
        )
    return model_version


def _model_version_config(model_version: ModelVersion) -> ModelVersionConfig:
    return ModelVersionConfig(
        model_version_id=_require_id(model_version.model_version_id, "model_version_id"),
        artifact_path=model_version.artifact_path,
        scaler_path=model_version.scaler_path,
        label_encoder_path=model_version.label_encoder_path,
        feature_names_path=model_version.feature_names_path,
    )


def _load_model_artifacts(model_config: ModelVersionConfig) -> ModelArtifacts:
    model_path = _artifact_path(model_config.artifact_path, "model artifact")
    scaler_path = _artifact_path(model_config.scaler_path, "scaler")
    label_encoder_path = _artifact_path(model_config.label_encoder_path, "label encoder")
    feature_names_path = _artifact_path(model_config.feature_names_path, "feature names")

    return ModelArtifacts(
        model=joblib.load(model_path),
        scaler=joblib.load(scaler_path),
        label_encoder=joblib.load(label_encoder_path),
        feature_names=list(joblib.load(feature_names_path)),
    )


def _artifact_path(path_value: str | None, label: str) -> Path:
    if not path_value:
        raise RuntimeError(f"missing {label} path in active model version")
    path = Path(path_value)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    if not path.exists():
        raise FileNotFoundError(f"{label} not found: {path}")
    return path


def _validate_feature_order(feature_names: list[str]) -> None:
    mapped_feature_names = [PARQUET_TO_MODEL_FEATURE[name] for name in MODEL_FEATURE_COLUMNS]
    if mapped_feature_names != feature_names:
        mismatches = [
            f"{index}: expected {expected!r}, artifact {actual!r}"
            for index, (expected, actual) in enumerate(zip(mapped_feature_names, feature_names), start=1)
            if expected != actual
        ]
        if len(mapped_feature_names) != len(feature_names):
            mismatches.append(f"length: expected {len(mapped_feature_names)}, artifact {len(feature_names)}")
        preview = "; ".join(mismatches[:5])
        raise RuntimeError(f"feature order mismatch between flow_features_flat mapping and artifact: {preview}")


def _validate_model_feature_counts(artifacts: ModelArtifacts) -> None:
    expected_count = len(MODEL_FEATURE_COLUMNS)
    for artifact_name, artifact in (("scaler", artifacts.scaler), ("model", artifacts.model)):
        n_features = getattr(artifact, "n_features_in_", None)
        if n_features is not None and n_features != expected_count:
            raise RuntimeError(f"{artifact_name} expects {n_features} features, not {expected_count}")


def _load_labels(session: Session) -> tuple[dict[str, Label], dict[int, Label]]:
    labels = session.exec(select(Label)).all()
    if not labels:
        raise RuntimeError("labels seed data is missing")
    by_name = {label.label_name: label for label in labels}
    by_id = {_require_id(label.label_id, "label_id"): label for label in labels}
    return by_name, by_id


def _count_eligible_flows(session: Session, import_batch_id: int) -> int:
    statement = (
        select(func.count())
        .select_from(Flow)
        .join(FlowFeaturesFlat, FlowFeaturesFlat.flow_id == Flow.flow_id)
        .outerjoin(Prediction, Prediction.flow_id == Flow.flow_id)
        .where(Flow.import_batch_id == import_batch_id, Prediction.prediction_id.is_(None))
    )
    return int(session.exec(statement).one())


def _load_eligible_feature_rows(session: Session, import_batch_id: int, chunk_size: int) -> list[tuple[Flow, FlowFeaturesFlat]]:
    statement = (
        select(Flow, FlowFeaturesFlat)
        .join(FlowFeaturesFlat, FlowFeaturesFlat.flow_id == Flow.flow_id)
        .outerjoin(Prediction, Prediction.flow_id == Flow.flow_id)
        .where(Flow.import_batch_id == import_batch_id, Prediction.prediction_id.is_(None))
        .order_by(Flow.flow_id)
        .limit(chunk_size)
    )
    return list(session.exec(statement).all())


def _build_feature_matrix(rows: list[tuple[Flow, FlowFeaturesFlat]]) -> tuple[list[int], np.ndarray]:
    flow_ids: list[int] = []
    matrix_rows: list[list[float]] = []
    for flow, features in rows:
        flow_ids.append(_require_id(flow.flow_id, "flow_id"))
        matrix_rows.append([float(getattr(features, feature_name)) for feature_name in MODEL_FEATURE_COLUMNS])

    matrix = np.asarray(matrix_rows, dtype=float)
    if not np.isfinite(matrix).all():
        raise RuntimeError("feature matrix contains missing or non-finite values")
    return flow_ids, matrix


def _scale_feature_matrix(scaler: Any, feature_matrix: np.ndarray, feature_names: list[str]) -> pd.DataFrame:
    raw_features = pd.DataFrame(feature_matrix, columns=feature_names)
    scaled_features = scaler.transform(raw_features)
    return pd.DataFrame(scaled_features, columns=feature_names)


def _predict_confidences(model: Any, scaled_features: pd.DataFrame, predicted_classes: np.ndarray) -> list[float | None]:
    if not hasattr(model, "predict_proba"):
        return [None] * len(predicted_classes)

    probabilities = model.predict_proba(scaled_features)
    class_to_index = {model_class: index for index, model_class in enumerate(model.classes_)}
    confidences: list[float | None] = []
    for predicted_class, row in zip(predicted_classes, probabilities, strict=True):
        class_index = class_to_index.get(predicted_class)
        confidences.append(None if class_index is None else float(row[class_index]))
    return confidences


def _label_id_for_name(labels_by_name: dict[str, Label], label_name: str) -> int:
    label = labels_by_name.get(label_name)
    if label is None:
        raise RuntimeError(f"predicted label {label_name!r} is missing from labels seed data")
    return _require_id(label.label_id, "label_id")


def _build_alert(prediction: Prediction, label: Label) -> Alert:
    prediction_id = _require_id(prediction.prediction_id, "prediction_id")
    return Alert(
        prediction_id=prediction_id,
        flow_id=prediction.flow_id,
        alert_type=label.label_name,
        severity=label.severity,
        title=f"{label.label_name} prediction for flow {prediction.flow_id}",
        description=f"Model predicted {label.label_name} with confidence {prediction.confidence}",
    )


def _mark_prediction_batch_failed(engine: Any, prediction_batch_id: int, error_message: str) -> None:
    with Session(engine) as session:
        with session.begin():
            batch = session.get(PredictionBatch, prediction_batch_id)
            if batch is None:
                return
            batch.status = "failed"
            batch.finished_at = datetime.now(UTC)
            batch.error_message = error_message[:4000]
            session.add(batch)


def _require_id(value: int | None, label: str) -> int:
    if value is None:
        raise RuntimeError(f"{label} was not assigned")
    return value
