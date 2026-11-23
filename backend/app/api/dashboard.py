from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_company
from app.database.connection import get_db
from app.models import Company
from app.schemas.dashboard import DashboardOverview
from app.services.dashboard_service import build_dashboard_overview


router = APIRouter()


@router.get("/overview", response_model=DashboardOverview)
def dashboard_overview(
    db: Session = Depends(get_db),
    current_company: Company = Depends(get_current_company)
):
    return build_dashboard_overview(db, current_company)
