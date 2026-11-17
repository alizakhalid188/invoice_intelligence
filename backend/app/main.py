from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.health import router as health_router

from app.database.connection import Base, engine
from app import models
from app.api.invoices import router as invoice_router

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