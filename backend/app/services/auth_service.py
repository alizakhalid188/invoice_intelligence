import re

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    hash_password,
    verify_password
)
from app.models import Company, CompanyStatus
from app.schemas.auth import CompanyOnboardRequest, LoginRequest


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")

    return slug or "company"


def _unique_slug(db: Session, company_name: str) -> str:
    base = _slugify(company_name)
    candidate = base
    suffix = 2

    while db.query(Company.id).filter(Company.slug == candidate).first():
        candidate = f"{base}-{suffix}"
        suffix += 1

    return candidate


def _token_response(company: Company) -> dict:
    return {
        "access_token": create_access_token(company.id),
        "token_type": "bearer",
        "company": company
    }


def onboard_company(db: Session, payload: CompanyOnboardRequest) -> dict:
    """Create a company account from the self-service onboarding form."""

    email = payload.email.lower()

    existing_company = db.query(Company).filter(
        func.lower(Company.email) == email
    ).first()

    if existing_company:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A company with this email already exists."
        )

    company = Company(
        company_name=payload.company_name,
        slug=_unique_slug(db, payload.company_name),
        contact_name=payload.contact_name,
        email=email,
        password_hash=hash_password(payload.password),
        phone=payload.phone,
        website=payload.website,
        industry=payload.industry,
        registration_number=payload.registration_number,
        tax_number=payload.tax_number,
        country=payload.country,
        address=payload.address,
        monthly_invoice_volume=payload.monthly_invoice_volume,
        status=CompanyStatus.ACTIVE.value,
    )

    db.add(company)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A company with this email already exists."
        )

    db.refresh(company)

    return _token_response(company)


def authenticate_company(db: Session, payload: LoginRequest) -> dict:
    company = db.query(Company).filter(
        func.lower(Company.email) == payload.email.lower()
    ).first()

    if company is None or not verify_password(
        payload.password, company.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if company.status != CompanyStatus.ACTIVE.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This company account is not active."
        )

    return _token_response(company)
