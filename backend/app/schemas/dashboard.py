from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.auth import CompanyResponse


class RiskDistributionItem(BaseModel):
    level: str
    count: int


class DashboardOverview(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    company: CompanyResponse
    total_invoices: int
    total_amount: float
    average_risk_score: float

    pending_invoices: int
    overdue_invoices: int

    risk_distribution: list[RiskDistributionItem]

    company_review_count: int
    last_review_at: datetime | None = None
