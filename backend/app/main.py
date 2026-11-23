from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.health import router as health_router

from app.database.connection import Base, engine
from app import models  # noqa: F401  (registers models before create_all)
from app.api.invoices import router as invoice_router
from app.api.predictions import router as prediction_router
from app.api.auth import router as auth_router
from app.api.dashboard import router as dashboard_router
from app.api.vendors import router as vendor_router
from app.api.risk import router as risk_router
from app.api.models import router as model_router
from app.api.audit import router as audit_router
from app.api.notifications import router as notification_router

app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG
)

Base.metadata.create_all(bind=engine)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(
    health_router,
    prefix="/api",
    tags=["Health"]
)


@app.get("/")
def root():
    return {
        "message": "Welcome to Invoice Intelligence"
    }

app.include_router(
    invoice_router,
    prefix="/api/invoices",
    tags=["Invoices"]
)
app.include_router(
    prediction_router,
    prefix="/api/predictions",
    tags=["Predictions"]
)
app.include_router(
    auth_router,
    prefix="/api/auth",
    tags=["Authentication"]
)
app.include_router(
    dashboard_router,
    prefix="/api/dashboard",
    tags=["Dashboard"]
)
app.include_router(
    vendor_router,
    prefix="/api/vendors",
    tags=["Vendors"]
)
app.include_router(
    risk_router,
    prefix="/api/risk",
    tags=["Risk analysis"]
)
app.include_router(
    model_router,
    prefix="/api/models",
    tags=["Models"]
)
app.include_router(
    audit_router,
    prefix="/api/audit-reviews",
    tags=["Audit reviews"]
)
app.include_router(
    notification_router,
    prefix="/api/notifications",
    tags=["Notifications"]
)