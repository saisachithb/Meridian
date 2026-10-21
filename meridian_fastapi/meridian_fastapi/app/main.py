from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routers import router as referrals_router
from .services.schema_service import (
    ensure_referral_status_enum_values,
    ensure_referral_status_history_previous_status_nullable,
)

# For the starter prototype, create tables automatically.
# Later, replace this with Alembic migrations.
ensure_referral_status_enum_values()
Base.metadata.create_all(bind=engine)
ensure_referral_status_history_previous_status_nullable()

app = FastAPI(
    title="Meridian API",
    description="Closed-Loop Healthcare Referral Management System",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(referrals_router)


@app.get("/")
def root():
    return {
        "name": "Meridian API",
        "status": "running",
        "message": "Closed-loop healthcare referral management system",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}
