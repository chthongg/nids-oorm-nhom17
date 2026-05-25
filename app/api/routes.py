from fastapi import APIRouter, Depends, Query
from sqlmodel import Session

from app.db.session import get_session
from app.services import dashboard_queries as queries
from app.schemas.dashboard import JsonObject


router = APIRouter(prefix="/api", tags=["baseline-dashboard"])


@router.get("/overview")
def overview(
    import_batch_id: int = queries.DEFAULT_IMPORT_BATCH_ID,
    prediction_batch_id: int = queries.DEFAULT_PREDICTION_BATCH_ID,
    session: Session = Depends(get_session),
) -> JsonObject:
    return queries.overview(
        session,
        import_batch_id=import_batch_id,
        prediction_batch_id=prediction_batch_id,
    )


@router.get("/import-batches")
def import_batches(session: Session = Depends(get_session)) -> JsonObject:
    return queries.import_batches(session)


@router.get("/labels")
def labels(session: Session = Depends(get_session)) -> JsonObject:
    return queries.labels(session)


@router.get("/flows")
def flows(
    import_batch_id: int = queries.DEFAULT_IMPORT_BATCH_ID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=queries.MAX_PAGE_SIZE),
    label: str | None = None,
    protocol: str | None = None,
    q: str | None = None,
    sort: str | None = None,
    session: Session = Depends(get_session),
) -> JsonObject:
    protocol_value = int(protocol) if protocol not in (None, "") else None
    return queries.flows(
        session,
        import_batch_id=import_batch_id,
        page=page,
        page_size=page_size,
        label=label,
        protocol=protocol_value,
        q=q,
        sort=sort,
    )


@router.get("/predictions/distribution")
def prediction_distribution(
    import_batch_id: int = queries.DEFAULT_IMPORT_BATCH_ID,
    prediction_batch_id: int = queries.DEFAULT_PREDICTION_BATCH_ID,
    session: Session = Depends(get_session),
) -> JsonObject:
    return queries.prediction_distribution(
        session,
        import_batch_id=import_batch_id,
        prediction_batch_id=prediction_batch_id,
    )


@router.get("/alerts")
def alerts(
    import_batch_id: int = queries.DEFAULT_IMPORT_BATCH_ID,
    prediction_batch_id: int = queries.DEFAULT_PREDICTION_BATCH_ID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=queries.MAX_PAGE_SIZE),
    severity: str | None = None,
    status: str | None = None,
    label: str | None = None,
    session: Session = Depends(get_session),
) -> JsonObject:
    return queries.alerts(
        session,
        import_batch_id=import_batch_id,
        prediction_batch_id=prediction_batch_id,
        page=page,
        page_size=page_size,
        severity=severity,
        status=status,
        label=label,
    )


@router.get("/model-info")
def model_info(session: Session = Depends(get_session)) -> JsonObject:
    return queries.model_info(session)


@router.get("/experiment-summary")
def experiment_summary(
    import_batch_id: int = queries.DEFAULT_IMPORT_BATCH_ID,
    prediction_batch_id: int = queries.DEFAULT_PREDICTION_BATCH_ID,
    session: Session = Depends(get_session),
) -> JsonObject:
    return queries.experiment_summary(
        session,
        import_batch_id=import_batch_id,
        prediction_batch_id=prediction_batch_id,
    )
