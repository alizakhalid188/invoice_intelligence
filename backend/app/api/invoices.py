
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.utils.file_validator import read_invoice_file
from app.services.invoice_service import process_invoices


router = APIRouter()


@router.post("/upload")
async def upload_invoices(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Please select a file."
        )

    try:
        content = await file.read()

        if not content:
            raise ValueError("The uploaded file is empty.")

        dataframe = read_invoice_file(
            file.filename,
            content
        )

        result = process_invoices(
            db,
            dataframe
        )

        return {
            "status": "success",
            "message": "Invoice file processed successfully.",
            "data": result
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while processing invoices."
        )

    finally:
        await file.close()
