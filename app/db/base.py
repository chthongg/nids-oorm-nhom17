from sqlmodel import SQLModel

# Import all SQLModel table classes so Alembic can discover metadata.
from app.models.alerts import Alert  # noqa: F401
from app.models.flows import Flow, FlowFeaturesFlat  # noqa: F401
from app.models.imports import ImportBatch, RawCICIDS2017Flow  # noqa: F401
from app.models.labels import Label, RawLabelMapping  # noqa: F401
from app.models.ml import ModelVersion, Prediction, PredictionBatch  # noqa: F401
from app.models.users import AppUser, AuditLog  # noqa: F401


target_metadata = SQLModel.metadata
