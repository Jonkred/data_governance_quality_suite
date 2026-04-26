from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.contracts import ApiMessage, AuditEvent, DsarRequest, DsarRequestCreate
from app.services.dashboard_service import (
    create_dsar_request,
    list_audit_events,
    list_dsar_requests,
    mark_dsar_status,
)

router = APIRouter(prefix="/gdpr", tags=["gdpr"])


@router.get("/dsar", response_model=list[DsarRequest])
def get_dsar_requests(_: CurrentUser, db: DbSession) -> list[DsarRequest]:
    return [DsarRequest.model_validate(row, from_attributes=True) for row in list_dsar_requests(db)]


@router.post("/dsar", response_model=DsarRequest, status_code=status.HTTP_201_CREATED)
def create_dsar(payload: DsarRequestCreate, user: CurrentUser, db: DbSession) -> DsarRequest:
    row = create_dsar_request(
        db,
        subject_id=payload.subject_id,
        request_type=payload.request_type,
        dataset_scope=payload.dataset_scope,
    )
    return DsarRequest.model_validate(row, from_attributes=True)


@router.post("/dsar/{dsar_id}/export", response_model=ApiMessage)
def export_dsar(dsar_id: str, user: CurrentUser, db: DbSession) -> ApiMessage:
    row = mark_dsar_status(
        db,
        dsar_id=dsar_id,
        new_status="exported",
        actor=user,
        details={"action": "export", "result": "simulated bundle created"},
    )
    if not row:
        raise HTTPException(status_code=404, detail="DSAR request not found")
    return ApiMessage(message=f"DSAR {dsar_id} exported")


@router.post("/dsar/{dsar_id}/delete", response_model=ApiMessage)
def delete_dsar(dsar_id: str, user: CurrentUser, db: DbSession) -> ApiMessage:
    row = mark_dsar_status(
        db,
        dsar_id=dsar_id,
        new_status="deleted",
        actor=user,
        details={"action": "delete", "result": "simulated subject purge applied"},
    )
    if not row:
        raise HTTPException(status_code=404, detail="DSAR request not found")
    return ApiMessage(message=f"DSAR {dsar_id} deleted")


@router.get("/audit", response_model=list[AuditEvent])
def gdpr_audit_events(_: CurrentUser, db: DbSession) -> list[AuditEvent]:
    return [AuditEvent.model_validate(row, from_attributes=True) for row in list_audit_events(db)]
