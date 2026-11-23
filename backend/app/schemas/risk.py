from pydantic import BaseModel, Field

from app.schemas.invoice import InvoiceResponse


class RiskDistributionItem(BaseModel):
    level: str
    count: int


class RiskIndicatorCount(BaseModel):
    indicator: str
    count: int


class VendorRiskItem(BaseModel):
    vendor_name: str
    invoice_count: int
    high_risk_count: int
    average_risk_score: float
    total_amount: float


class RiskTrendPoint(BaseModel):
    month: str
    label: str
    invoice_count: int
    high_risk_count: int
    average_risk_score: float


class RiskAnalysisResponse(BaseModel):
    total_invoices: int
    scored_invoices: int
    average_risk_score: float

    high_risk_count: int
    medium_risk_count: int
    low_risk_count: int

    total_amount: int | float
    high_risk_amount: int | float

    distribution: list[RiskDistributionItem] = Field(default_factory=list)
    indicators: list[RiskIndicatorCount] = Field(default_factory=list)
    vendors: list[VendorRiskItem] = Field(default_factory=list)
    top_invoices: list[InvoiceResponse] = Field(default_factory=list)
    trend: list[RiskTrendPoint] = Field(default_factory=list)
