from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_company
from app.database.connection import get_db
from app.models import Company
from app.schemas.risk import RiskAnalysisResponse
from app.services.risk_service import build_risk_analysis


router = APIRouter()


@router.get("/analysis", response_model=RiskAnalysisResponse)
def risk_analysis(
    db: Session = Depends(get_db),
    current_company: Company = Depends(get_current_company),
):
    return build_risk_analysis(db, current_company.id)
