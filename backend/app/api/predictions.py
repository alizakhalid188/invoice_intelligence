from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_current_company
from app.database.connection import get_db
from app.models import Company
from app.schemas.prediction import InvoicePredictionRequest
from app.schemas.vendor import VendorVerificationResponse
from app.services.prediction_service import predict_invoice_risk
from app.services.vendor_service import verify_vendor

router = APIRouter()


@router.post("/predict")
def predict_invoice(
    request: InvoicePredictionRequest,
    db: Session = Depends(get_db),
    current_company: Company = Depends(get_current_company),
):
    try:
        result = predict_invoice_risk(
            request.model_dump(),
            model_choice="logistic_regression"
        )

        if request.vendor_name or request.tax_number or request.email:
            verification = verify_vendor(
                db,
                current_company.id,
                vendor_name=request.vendor_name,
                tax_number=request.tax_number,
                email=request.email,
            )

            result["risk_indicators"] = (
                result["risk_indicators"] + verification["indicators"]
            )
            result["vendor_verification"] = (
                VendorVerificationResponse.model_validate(verification)
            )

        return {
            "status": "success",
            "message": "Invoice risk prediction completed.",
            "data": result
        }

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )
