from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_company
from app.database.connection import get_db
from app.models import Company
from app.schemas.notification import NotificationFeed
from app.services.notification_service import build_notification_feed


router = APIRouter()


@router.get("", response_model=NotificationFeed)
def notifications(
    db: Session = Depends(get_db),
    current_company: Company = Depends(get_current_company),
):
    return build_notification_feed(db, current_company)
