from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.contracts import QualityRun, QualityViolation
from app.services.dashboard_service import list_quality_rules, list_quality_runs, list_quality_violations

router = APIRouter(prefix="/quality", tags=["quality"])


@router.get("/runs", response_model=list[QualityRun])
def get_quality_runs(_: CurrentUser, db: DbSession) -> list[QualityRun]:
    return [QualityRun.model_validate(row, from_attributes=True) for row in list_quality_runs(db)]


@router.get("/violations", response_model=list[QualityViolation])
def get_quality_violations(_: CurrentUser, db: DbSession) -> list[QualityViolation]:
    return [QualityViolation.model_validate(row, from_attributes=True) for row in list_quality_violations(db)]


@router.get("/rules", response_model=list[dict[str, str]])
def get_quality_rules(_: CurrentUser) -> list[dict[str, str]]:
    return list_quality_rules()
