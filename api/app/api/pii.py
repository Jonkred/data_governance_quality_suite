from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.contracts import PiiFinding
from app.services.dashboard_service import list_pii_findings

router = APIRouter(prefix="/pii", tags=["pii"])


@router.get("/findings", response_model=list[PiiFinding])
def get_pii_findings(_: CurrentUser, db: DbSession) -> list[PiiFinding]:
    return [PiiFinding.model_validate(row, from_attributes=True) for row in list_pii_findings(db)]
