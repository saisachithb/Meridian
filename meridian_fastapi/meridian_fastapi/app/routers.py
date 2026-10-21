from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .database import get_db
from .models import Referral
from .schemas import (
    ProviderMatchRequest,
    ProviderMatchResponse,
    ReferralAnalysisRequest,
    ReferralAnalysisResponse,
    ReferralCreate,
    ReferralProcessingResponse,
    ReferralResponse,
    ReferralReviewRequest,
    ReferralReviewResponse,
    ReferralStatusHistoryResponse,
    ReferralStatusUpdateRequest,
    ReferralStatusUpdateResponse,
)
from .services.document_service import UnsupportedDocumentTypeError, process_document
from .services.matching_service import match_providers
from .services.nlp_service import analyze_referral
from .services.referral_orchestration_service import (
    OrchestrationError,
    ReferralNotAwaitingReviewError,
    process_referral_document,
    review_referral,
)
from .services.referral_persistence_service import create_referral_record
from .services.referral_lifecycle_service import (
    ReferralNotFoundError,
    get_referral_status_history,
    update_referral_status,
)

router = APIRouter(prefix="/referrals", tags=["Referrals"])


@router.post(
    "",
    response_model=ReferralResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_referral(payload: ReferralCreate, db: Session = Depends(get_db)):
    return create_referral_record(db, payload)


@router.get("", response_model=list[ReferralResponse])
def get_referrals(db: Session = Depends(get_db)):
    statement = select(Referral).order_by(Referral.created_at.desc())
    return db.scalars(statement).all()


@router.post("/process", response_model=ReferralProcessingResponse)
async def process_referral_upload(
    file: UploadFile = File(...),
    referring_facility: str | None = Form(default=None),
    location: str | None = Form(default=None),
    db: Session = Depends(get_db),
):
    try:
        return process_referral_document(
            db,
            file.filename,
            await file.read(),
            referring_facility,
            location,
        )
    except OrchestrationError as exc:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.error},
        )
    except SQLAlchemyError:
        db.rollback()
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"error": "DATABASE_ERROR"},
        )


@router.post(
    "/{referral_id}/review",
    response_model=ReferralReviewResponse,
)
def review_referral_request(
    referral_id: int,
    payload: ReferralReviewRequest,
    db: Session = Depends(get_db),
):
    try:
        return review_referral(db, referral_id, payload)
    except ReferralNotFoundError:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"error": "REFERRAL_NOT_FOUND"},
        )
    except ReferralNotAwaitingReviewError:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"error": "REFERRAL_NOT_AWAITING_REVIEW"},
        )
    except SQLAlchemyError:
        db.rollback()
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"error": "DATABASE_ERROR"},
        )


@router.post(
    "/{referral_id}/status",
    response_model=ReferralStatusUpdateResponse,
)
def set_referral_status(
    referral_id: int,
    payload: ReferralStatusUpdateRequest,
    db: Session = Depends(get_db),
):
    try:
        updated_status = update_referral_status(
            db,
            referral_id,
            payload.status,
            payload.note,
        )
    except ReferralNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    return {"referral_id": referral_id, "status": updated_status}


@router.get(
    "/{referral_id}/history",
    response_model=list[ReferralStatusHistoryResponse],
)
def get_referral_history(
    referral_id: int,
    db: Session = Depends(get_db),
):
    try:
        return get_referral_status_history(db, referral_id)
    except ReferralNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.post("/match", response_model=ProviderMatchResponse)
def match_referral_providers(payload: ProviderMatchRequest):
    return {
        "recommendations": match_providers(
            required_specialty=payload.specialty,
            referral_location=payload.location,
            urgency=payload.urgency,
        )
    }


@router.post("/analyze", response_model=ReferralAnalysisResponse)
def analyze_referral_text(payload: ReferralAnalysisRequest):
    return analyze_referral(payload)


@router.post("/upload")
async def upload_referral_document(file: UploadFile = File(...)):
    if file.filename is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="A filename is required.")

    try:
        return process_document(file.filename, await file.read())
    except UnsupportedDocumentTypeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
