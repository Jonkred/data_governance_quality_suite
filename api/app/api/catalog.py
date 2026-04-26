from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.contracts import CatalogAsset
from app.services.dashboard_service import list_catalog_assets

router = APIRouter(prefix="/catalog", tags=["catalog"])


@router.get("/assets", response_model=list[CatalogAsset])
def get_catalog_assets(_: CurrentUser, db: DbSession) -> list[CatalogAsset]:
    return [CatalogAsset.model_validate(row, from_attributes=True) for row in list_catalog_assets(db)]
