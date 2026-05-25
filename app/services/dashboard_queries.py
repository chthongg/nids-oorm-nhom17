from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlmodel import Session


DEFAULT_IMPORT_BATCH_ID = 2
DEFAULT_PREDICTION_BATCH_ID = 3
MAX_PAGE_SIZE = 200


def overview(session: Session, *, import_batch_id: int, prediction_batch_id: int) -> dict[str, Any]:
    return {
        "import_batch_id": import_batch_id,
        "prediction_batch_id": prediction_batch_id,
        "counts": _one(
            session,
            """
            select
                (select count(*) from flows where import_batch_id = :import_batch_id) as flows,
                (
                    select count(*)
                    from predictions p
                    join flows f on f.flow_id = p.flow_id
                    where f.import_batch_id = :import_batch_id
                      and p.prediction_batch_id = :prediction_batch_id
                ) as predictions,
                (
                    select count(*)
                    from alerts a
                    join predictions p on p.prediction_id = a.prediction_id
                    join flows f on f.flow_id = p.flow_id
                    where f.import_batch_id = :import_batch_id
                      and p.prediction_batch_id = :prediction_batch_id
                ) as alerts,
                (
                    select count(*)
                    from alerts a
                    join predictions p on p.prediction_id = a.prediction_id
                    join flows f on f.flow_id = p.flow_id
                    where f.import_batch_id = :import_batch_id
                      and p.prediction_batch_id = :prediction_batch_id
                      and a.status = 'open'
                ) as open_alerts
                ,
                (
                    select count(*)
                    from alerts a
                    join predictions p on p.prediction_id = a.prediction_id
                    join flows f on f.flow_id = p.flow_id
                    where f.import_batch_id = :import_batch_id
                      and p.prediction_batch_id = :prediction_batch_id
                      and a.status = 'open'
                      and a.severity = 'critical'
                ) as open_critical_alerts
            """,
            import_batch_id=import_batch_id,
            prediction_batch_id=prediction_batch_id,
        ),
        "true_label_distribution": _all(
            session,
            """
            select raw_label as label, count(*) as count
            from flows
            where import_batch_id = :import_batch_id
            group by raw_label
            order by count desc, raw_label
            """,
            import_batch_id=import_batch_id,
        ),
        "prediction_distribution": prediction_distribution(
            session,
            import_batch_id=import_batch_id,
            prediction_batch_id=prediction_batch_id,
        )["distribution"],
        "alerts_by_severity": _all(
            session,
            """
            select coalesce(a.severity, '(none)') as severity, count(*) as count
            from alerts a
            join predictions p on p.prediction_id = a.prediction_id
            join flows f on f.flow_id = p.flow_id
            where f.import_batch_id = :import_batch_id
              and p.prediction_batch_id = :prediction_batch_id
            group by a.severity
            order by count desc, severity
            """,
            import_batch_id=import_batch_id,
            prediction_batch_id=prediction_batch_id,
        ),
    }


def import_batches(session: Session) -> dict[str, Any]:
    rows = _all(
        session,
        """
        select batch_id, source_name, source_type, status, started_at, finished_at,
               total_rows, imported_rows, failed_rows, skipped_rows,
               diagnostics_summary, error_message
        from import_batches
        order by batch_id desc
        """,
    )
    return {"items": rows}


def labels(session: Session) -> dict[str, Any]:
    rows = _all(
        session,
        """
        select label_name, label_group, severity, is_attack
        from labels
        order by is_attack, label_name
        """,
    )
    return {
        "items": rows,
        "protocols": [
            {"value": 6, "label": "TCP"},
            {"value": 17, "label": "UDP"},
        ],
        "severities": ["critical", "high", "medium"],
        "statuses": ["open"],
    }


def flows(
    session: Session,
    *,
    import_batch_id: int,
    page: int,
    page_size: int,
    label: str | None,
    protocol: int | None,
    q: str | None,
    sort: str | None,
) -> dict[str, Any]:
    page, page_size = _clean_pagination(page, page_size)
    filters = ["f.import_batch_id = :import_batch_id"]
    params: dict[str, Any] = {"import_batch_id": import_batch_id}
    if label:
        filters.append("f.raw_label = :label")
        params["label"] = label
    if protocol is not None:
        filters.append("f.protocol = :protocol")
        params["protocol"] = protocol
    if q:
        filters.append(
            "(f.source_ip::text ilike :q or f.destination_ip::text ilike :q or f.cic_flow_id ilike :q)"
        )
        params["q"] = f"%{q}%"
    where_clause = " and ".join(filters)
    order_clause = "f.flow_timestamp desc nulls last, f.flow_id desc" if sort == "latest" else "f.flow_id"
    total = _scalar(session, f"select count(*) from flows f where {where_clause}", **params)
    params.update({"limit": page_size, "offset": (page - 1) * page_size})
    items = _all(
        session,
        f"""
        select f.flow_id, f.cic_flow_id, f.source_ip, f.source_port,
               f.destination_ip, f.destination_port, f.protocol, f.flow_timestamp,
               f.flow_duration, f.total_fwd_packets, f.total_backward_packets,
               f.total_length_fwd_packets, f.total_length_bwd_packets,
               f.raw_label, tl.severity as true_severity,
               pl.label_name as predicted_label, p.confidence
        from flows f
        join labels tl on tl.label_id = f.normalized_label_id
        left join predictions p on p.flow_id = f.flow_id
        left join labels pl on pl.label_id = p.predicted_label_id
        where {where_clause}
        order by {order_clause}
        limit :limit offset :offset
        """,
        **params,
    )
    return _paged(items, total=total, page=page, page_size=page_size)


def prediction_distribution(session: Session, *, import_batch_id: int, prediction_batch_id: int) -> dict[str, Any]:
    distribution = _all(
        session,
        """
        select l.label_name as label, count(*) as count
        from predictions p
        join flows f on f.flow_id = p.flow_id
        join labels l on l.label_id = p.predicted_label_id
        where f.import_batch_id = :import_batch_id
          and p.prediction_batch_id = :prediction_batch_id
        group by l.label_name
        order by count desc, l.label_name
        """,
        import_batch_id=import_batch_id,
        prediction_batch_id=prediction_batch_id,
    )
    true_vs_predicted = _all(
        session,
        """
        select f.raw_label as true_label, l.label_name as predicted_label, count(*) as count
        from flows f
        join predictions p on p.flow_id = f.flow_id
        join labels l on l.label_id = p.predicted_label_id
        where f.import_batch_id = :import_batch_id
          and p.prediction_batch_id = :prediction_batch_id
        group by f.raw_label, l.label_name
        order by f.raw_label, count desc, l.label_name
        """,
        import_batch_id=import_batch_id,
        prediction_batch_id=prediction_batch_id,
    )
    return {
        "import_batch_id": import_batch_id,
        "prediction_batch_id": prediction_batch_id,
        "distribution": distribution,
        "true_vs_predicted": true_vs_predicted,
    }


def alerts(
    session: Session,
    *,
    import_batch_id: int,
    prediction_batch_id: int,
    page: int,
    page_size: int,
    severity: str | None,
    status: str | None,
    label: str | None,
) -> dict[str, Any]:
    page, page_size = _clean_pagination(page, page_size)
    filters = ["f.import_batch_id = :import_batch_id", "p.prediction_batch_id = :prediction_batch_id"]
    params: dict[str, Any] = {
        "import_batch_id": import_batch_id,
        "prediction_batch_id": prediction_batch_id,
    }
    if severity:
        filters.append("a.severity = :severity")
        params["severity"] = severity
    if status:
        filters.append("a.status = :status")
        params["status"] = status
    if label:
        filters.append("l.label_name = :label")
        params["label"] = label
    where_clause = " and ".join(filters)
    total = _scalar(
        session,
        f"""
        select count(*)
        from alerts a
        join predictions p on p.prediction_id = a.prediction_id
        join flows f on f.flow_id = p.flow_id
        join labels l on l.label_id = p.predicted_label_id
        where {where_clause}
        """,
        **params,
    )
    params.update({"limit": page_size, "offset": (page - 1) * page_size})
    items = _all(
        session,
        f"""
        select a.alert_id, a.status, a.severity, a.alert_type, a.title, a.created_at,
               p.prediction_id, p.confidence, l.label_name as predicted_label,
               f.flow_id, f.source_ip, f.destination_ip, f.destination_port, f.raw_label as true_label
        from alerts a
        join predictions p on p.prediction_id = a.prediction_id
        join flows f on f.flow_id = p.flow_id
        join labels l on l.label_id = p.predicted_label_id
        where {where_clause}
        order by a.alert_id
        limit :limit offset :offset
        """,
        **params,
    )
    return _paged(items, total=total, page=page, page_size=page_size)


def model_info(session: Session) -> dict[str, Any]:
    active_model = _one(
        session,
        """
        select model_version_id, model_name, algorithm, artifact_path, scaler_path,
               label_encoder_path, feature_names_path, trained_at, created_at,
               is_active, expected_feature_count, accuracy, precision_macro,
               recall_macro, f1_macro, metrics_json
        from model_versions
        where is_active = true
        order by model_version_id
        limit 1
        """,
    )
    prediction_batches = _all(
        session,
        """
        select prediction_batch_id, import_batch_id, model_version_id, status,
               started_at, finished_at, total_flows, predicted_flows,
               failed_flows, error_message
        from prediction_batches
        order by prediction_batch_id desc
        """,
    )
    return {"active_model": active_model, "prediction_batches": prediction_batches}


def experiment_summary(session: Session, *, import_batch_id: int, prediction_batch_id: int) -> dict[str, Any]:
    import_batch = _one(
        session,
        """
        select batch_id, source_type, status, total_rows, imported_rows, failed_rows,
               skipped_rows, diagnostics_summary
        from import_batches
        where batch_id = :import_batch_id
        """,
        import_batch_id=import_batch_id,
    )
    prediction_batch = _one(
        session,
        """
        select prediction_batch_id, import_batch_id, model_version_id, status,
               total_flows, predicted_flows, failed_flows, error_message
        from prediction_batches
        where prediction_batch_id = :prediction_batch_id
        """,
        prediction_batch_id=prediction_batch_id,
    )
    return {
        "import_batch_id": import_batch_id,
        "prediction_batch_id": prediction_batch_id,
        "import_batch": import_batch,
        "prediction_batch": prediction_batch,
        "counts": overview(
            session,
            import_batch_id=import_batch_id,
            prediction_batch_id=prediction_batch_id,
        )["counts"],
        "caveats": [
            "Stratified batch 10k does not preserve the natural CIC-IDS2017 distribution.",
            "Batch 2 is a reproducible demo batch containing all 7 normalized classes.",
            "Batch 3 is the prediction batch run over batch 2.",
        ],
    }


def _clean_pagination(page: int, page_size: int) -> tuple[int, int]:
    return max(page, 1), min(max(page_size, 1), MAX_PAGE_SIZE)


def _paged(items: list[dict[str, Any]], *, total: int, page: int, page_size: int) -> dict[str, Any]:
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": (total + page_size - 1) // page_size,
    }


def _all(session: Session, sql: str, **params: Any) -> list[dict[str, Any]]:
    return [dict(row._mapping) for row in session.execute(text(sql), params).all()]


def _one(session: Session, sql: str, **params: Any) -> dict[str, Any] | None:
    row = session.execute(text(sql), params).first()
    return None if row is None else dict(row._mapping)


def _scalar(session: Session, sql: str, **params: Any) -> int:
    return int(session.execute(text(sql), params).scalar_one())
