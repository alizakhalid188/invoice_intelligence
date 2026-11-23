from pydantic import BaseModel, Field


class ModelMetrics(BaseModel):
    """Evaluation scores measured on a held-out test split at training time."""

    accuracy: float | None = None
    precision: float | None = None
    recall: float | None = None
    f1_score: float | None = None
    roc_auc: float | None = None
    pr_auc: float | None = None

    confusion_matrix: list[list[int]] | None = None
    test_rows: int | None = None
    test_fraud_rows: int | None = None
    test_normal_rows: int | None = None


class ModelInfo(BaseModel):
    key: str
    name: str
    algorithm: str
    description: str

    status: str
    features: list[str] = Field(default_factory=list)
    trained_at: str | None = None
    dataset: str | None = None
    rows: int | None = None
    fraud_rows: int | None = None

    metrics: ModelMetrics | None = None


class ModelUsageItem(BaseModel):
    key: str
    name: str
    count: int


class LiveModelPerformance(BaseModel):
    """Performance on the company's own data, not the training split."""

    total_scored_invoices: int
    model_usage: list[ModelUsageItem] = Field(default_factory=list)

    labeled_invoices: int
    labeled_correct: int
    labeled_accuracy: float | None = None

    audited_invoices: int
    resolved_reviews: int
    audit_correct: int
    audit_accuracy: float | None = None

    high_risk_invoices: int
    unreviewed_high_risk: int


class ModelPerformanceResponse(BaseModel):
    primary_model: str
    models: list[ModelInfo]
    live: LiveModelPerformance
