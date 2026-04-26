from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.contracts import ComplianceOverview, CompliancePosture
from app.services.dashboard_service import get_compliance_posture, latest_benchmark

router = APIRouter(prefix="/compliance", tags=["compliance"])


@router.get("/posture", response_model=CompliancePosture)
def compliance_posture(_: CurrentUser, db: DbSession) -> CompliancePosture:
    posture = get_compliance_posture(db)
    return CompliancePosture.model_validate(posture)


@router.get("/overview", response_model=ComplianceOverview)
def compliance_overview(_: CurrentUser, db: DbSession) -> ComplianceOverview:
    posture_payload = CompliancePosture.model_validate(get_compliance_posture(db))
    benchmark_row = latest_benchmark(db)
    benchmark_payload = None
    if benchmark_row:
        from app.schemas.contracts import BenchmarkResult

        benchmark_payload = BenchmarkResult.model_validate(benchmark_row, from_attributes=True)
    return ComplianceOverview(posture=posture_payload, benchmark=benchmark_payload)
