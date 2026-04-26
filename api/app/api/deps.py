from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.security import require_basic_auth
from app.db.base import get_db

DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[str, Depends(require_basic_auth)]
