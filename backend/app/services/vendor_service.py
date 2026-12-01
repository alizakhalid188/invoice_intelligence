from fastapi import HTTPException, status as http_status
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Vendor, VendorStatus
from app.schemas.vendor import VendorCreate, VendorUpdate


def normalise_key(value: str) -> str:
    """Normalise an identity value for case-insensitive matching."""

    return value.strip().casefold()


def _normalised_column(column):
    return func.lower(func.trim(column))


def get_vendor_or_404(
    db: Session,
    company_id: int,
    vendor_id: int,
) -> Vendor:
    vendor = db.query(Vendor).filter(
        Vendor.id == vendor_id,
        Vendor.company_id == company_id,
    ).first()

    if vendor is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Vendor not found.",
        )

    return vendor


def _tax_number_conflict(
    db: Session,
    company_id: int,
    tax_number: str,
    exclude_id: int | None = None,
) -> Vendor | None:
    query = db.query(Vendor).filter(
        Vendor.company_id == company_id,
        _normalised_column(Vendor.tax_number) == normalise_key(tax_number)
    )

    if exclude_id is not None:
        query = query.filter(Vendor.id != exclude_id)

    return query.first()


def create_vendor(
    db: Session,
    payload: VendorCreate,
    company_id: int,
) -> Vendor:
    vendor_key = normalise_key(payload.vendor_name)

    if db.query(Vendor).filter(
        Vendor.company_id == company_id,
        Vendor.vendor_key == vendor_key,
    ).first():
        raise HTTPException(
            status_code=http_status.HTTP_409_CONFLICT,
            detail="A vendor with this name is already registered.",
        )

    if payload.tax_number and _tax_number_conflict(
        db, company_id, payload.tax_number
    ):
        raise HTTPException(
            status_code=http_status.HTTP_409_CONFLICT,
            detail="A vendor with this tax number is already registered.",
        )

    vendor = Vendor(
        company_id=company_id,
        vendor_name=payload.vendor_name,
        vendor_key=vendor_key,
        email=str(payload.email).lower() if payload.email else None,
        tax_number=payload.tax_number,
        status=payload.status,
        notes=payload.notes,
    )

    db.add(vendor)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=http_status.HTTP_409_CONFLICT,
            detail="A vendor with this name is already registered.",
        )

    db.refresh(vendor)

    return vendor


def update_vendor(
    db: Session,
    company_id: int,
    vendor_id: int,
    payload: VendorUpdate,
) -> Vendor:
    vendor = get_vendor_or_404(db, company_id, vendor_id)
    changes = payload.model_dump(exclude_unset=True)

    if "vendor_name" in changes and changes["vendor_name"] is not None:
        vendor_key = normalise_key(changes["vendor_name"])

        conflict = db.query(Vendor).filter(
            Vendor.company_id == company_id,
            Vendor.vendor_key == vendor_key,
            Vendor.id != vendor_id,
        ).first()

        if conflict:
            raise HTTPException(
                status_code=http_status.HTTP_409_CONFLICT,
                detail="A vendor with this name is already registered.",
            )

        vendor.vendor_name = changes["vendor_name"]
        vendor.vendor_key = vendor_key

    if "tax_number" in changes and changes["tax_number"]:
        conflict = _tax_number_conflict(
            db,
            company_id,
            changes["tax_number"],
            exclude_id=vendor_id,
        )

        if conflict:
            raise HTTPException(
                status_code=http_status.HTTP_409_CONFLICT,
                detail="A vendor with this tax number is already registered.",
            )

    if "email" in changes:
        email = changes["email"]
        vendor.email = str(email).lower() if email else None

    for field in ("tax_number", "status", "notes"):
        if field in changes:
            setattr(vendor, field, changes[field])

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=http_status.HTTP_409_CONFLICT,
            detail="A vendor with this name is already registered.",
        )

    db.refresh(vendor)

    return vendor


def delete_vendor(db: Session, company_id: int, vendor_id: int) -> None:
    vendor = get_vendor_or_404(db, company_id, vendor_id)

    db.delete(vendor)
    db.commit()


def registered_vendor_keys(
    db: Session,
    company_id: int,
    vendor_keys: set[str] | None = None,
) -> set[str]:
    """Return the registry's normalised vendor keys for a company.

    Passing ``vendor_keys`` restricts the lookup to the keys actually present
    on the invoices being displayed, which keeps the query bounded.
    """

    if vendor_keys is not None and not vendor_keys:
        return set()

    query = db.query(Vendor.vendor_key).filter(Vendor.company_id == company_id)

    if vendor_keys is not None:
        query = query.filter(Vendor.vendor_key.in_(vendor_keys))

    return {key for (key,) in query.all()}


def list_vendors(
    db: Session,
    company_id: int,
    search: str | None = None,
    status: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> dict:
    query = db.query(Vendor).filter(Vendor.company_id == company_id)

    if status:
        query = query.filter(Vendor.status == status)

    if search and search.strip():
        term = f"%{normalise_key(search)}%"

        query = query.filter(
            or_(
                _normalised_column(Vendor.vendor_name).like(term),
                _normalised_column(Vendor.email).like(term),
                _normalised_column(Vendor.tax_number).like(term),
            )
        )

    total = query.count()

    items = (
        query
        .order_by(Vendor.vendor_name.asc(), Vendor.id.asc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    counts: dict[str, int] = {}

    for status_value, count in db.query(
        Vendor.status,
        func.count(Vendor.id),
    ).filter(
        Vendor.company_id == company_id
    ).group_by(Vendor.status).all():
        counts[str(status_value)] = int(count)

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "items": items,
        "status_counts": {
            vendor_status.value: counts.get(vendor_status.value, 0)
            for vendor_status in VendorStatus
        },
    }


def _verification_indicators(
    registered: bool,
    status: str | None,
    matched_on: str | None,
    name_provided: bool,
) -> list[str]:
    if not registered:
        return ["Vendor is not registered"]

    indicators = []

    if status == VendorStatus.BLOCKED.value:
        indicators.append("Vendor is blocked")
    elif status == VendorStatus.INACTIVE.value:
        indicators.append("Vendor is inactive")

    # Only meaningful when the invoice actually carried a vendor name.
    if name_provided and matched_on and matched_on != "name":
        indicators.append("Vendor name does not match registered record")

    return indicators


def verify_vendor(
    db: Session,
    company_id: int,
    vendor_name: str | None = None,
    tax_number: str | None = None,
    email: str | None = None,
) -> dict:
    """Check whether a vendor exists in the company's registry.

    Matching is attempted by normalised name first, then tax number, then
    email. The first hit wins and ``matched_on`` records which field matched.
    The returned ``indicators`` are appended to an invoice's risk indicators.
    """

    vendor = None
    matched_on = None

    if vendor_name and vendor_name.strip():
        vendor = db.query(Vendor).filter(
            Vendor.company_id == company_id,
            Vendor.vendor_key == normalise_key(vendor_name)
        ).first()

        if vendor is not None:
            matched_on = "name"

    if vendor is None and tax_number and tax_number.strip():
        vendor = db.query(Vendor).filter(
            Vendor.company_id == company_id,
            _normalised_column(Vendor.tax_number) == normalise_key(tax_number)
        ).first()

        if vendor is not None:
            matched_on = "tax_number"

    if vendor is None and email and email.strip():
        vendor = db.query(Vendor).filter(
            Vendor.company_id == company_id,
            _normalised_column(Vendor.email) == normalise_key(email)
        ).first()

        if vendor is not None:
            matched_on = "email"

    registered = vendor is not None
    vendor_status = vendor.status if vendor is not None else None

    return {
        "registered": registered,
        "is_trusted": bool(
            registered and vendor_status == VendorStatus.ACTIVE.value
        ),
        "matched_on": matched_on,
        "status": vendor_status,
        "vendor_id": vendor.id if vendor is not None else None,
        "vendor": vendor,
        "indicators": _verification_indicators(
            registered,
            vendor_status,
            matched_on,
            bool(vendor_name and vendor_name.strip()),
        ),
    }
