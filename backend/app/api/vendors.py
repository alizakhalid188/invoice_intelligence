from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import get_current_company
from app.database.connection import get_db
from app.models import Company, VendorStatus
from app.schemas.vendor import (
    VendorCreate,
    VendorListResponse,
    VendorResponse,
    VendorUpdate,
    VendorVerificationResponse,
)
from app.services.vendor_service import (
    create_vendor,
    delete_vendor,
    get_vendor_or_404,
    list_vendors,
    update_vendor,
    verify_vendor,
)


router = APIRouter()


@router.get("", response_model=VendorListResponse)
def vendors_index(
    search: str | None = Query(None, max_length=150),
    status: VendorStatus | None = Query(None),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_company: Company = Depends(get_current_company),
):
    """Paginated vendor registry for the authenticated company.

    ``status_counts`` always covers the whole registry so the UI can show
    accurate totals even when a search or status filter is applied.
    """

    return list_vendors(
        db,
        current_company.id,
        search=search,
        status=status.value if status else None,
        limit=limit,
        offset=offset,
    )


@router.get("/verify", response_model=VendorVerificationResponse)
def verify_vendor_record(
    vendor_name: str | None = Query(None, max_length=150),
    tax_number: str | None = Query(None, max_length=100),
    email: str | None = Query(None, max_length=150),
    db: Session = Depends(get_db),
    current_company: Company = Depends(get_current_company),
):
    """Check whether a vendor exists in the company's registry.

    This is the same lookup the invoice scoring pipeline runs, exposed so the
    UI (or an integration) can verify a vendor before uploading an invoice.
    """

    if not any(
        value and value.strip()
        for value in (vendor_name, tax_number, email)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Provide a vendor name, tax number or email to verify."
            ),
        )

    return verify_vendor(
        db,
        current_company.id,
        vendor_name=vendor_name,
        tax_number=tax_number,
        email=email,
    )


@router.get("/{vendor_id}", response_model=VendorResponse)
def vendor_detail(
    vendor_id: int,
    db: Session = Depends(get_db),
    current_company: Company = Depends(get_current_company),
):
    return get_vendor_or_404(db, current_company.id, vendor_id)


@router.post(
    "",
    response_model=VendorResponse,
    status_code=status.HTTP_201_CREATED,
)
def vendor_create(
    payload: VendorCreate,
    db: Session = Depends(get_db),
    current_company: Company = Depends(get_current_company),
):
    return create_vendor(db, payload, current_company.id)


@router.patch("/{vendor_id}", response_model=VendorResponse)
def vendor_update(
    vendor_id: int,
    payload: VendorUpdate,
    db: Session = Depends(get_db),
    current_company: Company = Depends(get_current_company),
):
    return update_vendor(db, current_company.id, vendor_id, payload)


@router.delete("/{vendor_id}", status_code=status.HTTP_204_NO_CONTENT)
def vendor_delete(
    vendor_id: int,
    db: Session = Depends(get_db),
    current_company: Company = Depends(get_current_company),
):
    delete_vendor(db, current_company.id, vendor_id)
