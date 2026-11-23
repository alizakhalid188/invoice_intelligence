import logging

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.security import get_current_company
from app.database.connection import get_db
from app.models import Company, Invoice, Vendor
from app.schemas.invoice import InvoiceListResponse
from app.services.invoice_service import process_invoices
from app.utils.file_validator import read_invoice_file


router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("", response_model=InvoiceListResponse)
def list_invoices(
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    status: str | None = Query(None),
    risk_level: str | None = Query(None),
    vendor: str | None = Query(None),
    search: str | None = Query(None, max_length=150),
    db: Session = Depends(get_db),
    current_company: Company = Depends(get_current_company),
):
    """Paginated invoice feed for the authenticated company.

    Pagination keeps response size bounded as the table grows, and every
    filter maps to an indexed column (``status``, ``risk_level``,
    ``vendor_key``). All queries are scoped to the company tenant.
    """

    query = db.query(Invoice).filter(
        Invoice.company_id == current_company.id
    )

    if status:
        query = query.filter(Invoice.status == status)

    if risk_level:
        query = query.filter(Invoice.risk_level == risk_level)

    if vendor:
        query = query.filter(
            Invoice.vendor_key == vendor.strip().casefold()
        )

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Invoice.vendor_name.ilike(term),
                Invoice.invoice_number.ilike(term),
            )
        )

    total = query.count()

    items = (
        query
        .order_by(Invoice.created_at.desc(), Invoice.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    # Annotate each invoice with the current registry state in one query
    # rather than freezing a flag on the invoice at ingestion time.
    vendor_keys = {item.vendor_key for item in items}
    registered_keys: set[str] = set()

    if vendor_keys:
        registered_keys = {
            key
            for (key,) in db.query(Vendor.vendor_key).filter(
                Vendor.company_id == current_company.id,
                Vendor.vendor_key.in_(vendor_keys)
            ).all()
        }

    for item in items:
        # ``vendor_registered`` is computed per request, not stored on the
        # invoice, so it is attached transiently for the response model.
        setattr(item, "vendor_registered", item.vendor_key in registered_keys)

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "items": items,
    }


@router.post("/upload")
async def upload_invoices(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_company: Company = Depends(get_current_company),
):
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Please select a file.",
        )

    try:
        content = await file.read()

        if not content:
            raise ValueError("The uploaded file is empty.")

        dataframe = read_invoice_file(
            file.filename,
            content,
        )

        result = process_invoices(
            db,
            dataframe,
            current_company.id,
        )

        return {
            "status": "success",
            "message": "Invoice file processed successfully.",
            "data": result,
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error),
        )

    except Exception as error:
        logger.exception(
            "Invoice upload failed for %s: %s",
            file.filename,
            error,
        )
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while processing invoices.",
        )

    finally:
        await file.close()
