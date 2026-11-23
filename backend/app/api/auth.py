from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.security import get_current_company
from app.database.connection import get_db
from app.models import Company
from app.schemas.auth import (
    AuthResponse,
    CompanyOnboardRequest,
    CompanyResponse,
    LoginRequest,
)
from app.services.auth_service import authenticate_company, onboard_company


router = APIRouter()


@router.post(
    "/onboard",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED
)
def onboard(payload: CompanyOnboardRequest, db: Session = Depends(get_db)):
    """Create a company account from the onboarding form.

    This replaces the old individual user sign-up: the platform is offered to
    companies, so the account that is created, authenticated and billed is a
    company.
    """
    return onboard_company(db, payload)


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    return authenticate_company(db, payload)


@router.get("/me", response_model=CompanyResponse)
def get_profile(current_company: Company = Depends(get_current_company)):
    return current_company
