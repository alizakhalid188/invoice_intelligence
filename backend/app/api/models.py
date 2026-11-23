from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_company
from app.database.connection import get_db
from app.models import Company
from app.schemas.model import ModelPerformanceResponse
from app.services.model_service import build_model_performance


router = APIRouter()


@router.get("/performance", response_model=ModelPerformanceResponse)
def model_performance(
    db: Session = Depends(get_db),
    current_company: Company = Depends(get_current_company),
):
    """Recorded training metrics plus performance on this company's data."""

    return build_model_performance(db, current_company.id)
