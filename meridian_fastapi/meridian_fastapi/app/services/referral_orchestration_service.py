from pathlib import Path

from pypdf.errors import PdfReadError
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Referral, ReferralStatus
from ..schemas import (
    ReferralAnalysisRequest,
    ReferralAnalysisResponse,
    ReferralCreate,
    ReferralProcessingResponse,
    ReferralReviewRequest,
    ReferralReviewResponse,
)
from .document_service import UnsupportedDocumentTypeError, process_document
from .matching_service import ProviderMatch, match_providers
from .nlp_service import analyze_referral
from .referral_lifecycle_service import (
    ReferralNotFoundError,
    update_referral_status,
)
from .referral_persistence_service import create_referral_record


class OrchestrationError(Exception):
    def __init__(self, error: str, status_code: int) -> None:
        super().__init__(error)
        self.error = error
        self.status_code = status_code


class ReferralNotAwaitingReviewError(Exception):
    pass


def _build_initial_referral(
    analysis: ReferralAnalysisResponse,
    extracted_text: str,
    referring_facility: str | None,
    location: str | None,
) -> ReferralCreate:
    urgency = analysis.urgency
    if urgency not in {"Low", "Medium", "High", "Emergency"}:
        urgency = "Low"

    return ReferralCreate(
        patient_name="Pending human review",
        patient_age=0,
        patient_gender="Not provided",
        symptoms=", ".join(analysis.symptoms) or "Pending human review",
        clinical_summary=extracted_text,
        diagnosis=analysis.diagnosis,
        required_specialty=analysis.specialty or "General Medicine",
        urgency=urgency,
        referring_facility=(referring_facility or "").strip() or "Pending human review",
        location=(location or "").strip() or "Pending human review",
    )


def process_referral_document(
    db: Session,
    filename: str | None,
    contents: bytes,
    referring_facility: str | None = None,
    location: str | None = None,
) -> ReferralProcessingResponse:
    if not filename:
        raise OrchestrationError("UNSUPPORTED_FILE_TYPE", 400)

    try:
        document = process_document(filename, contents)
    except UnsupportedDocumentTypeError as exc:
        raise OrchestrationError("UNSUPPORTED_FILE_TYPE", 400) from exc
    except PdfReadError as exc:
        raise OrchestrationError("NO_TEXT_EXTRACTED", 422) from exc

    if Path(filename).suffix.lower() in {".jpg", ".jpeg", ".png"}:
        raise OrchestrationError("OCR_NOT_CONFIGURED", 501)

    extracted_text = document["extracted_text"]
    if not extracted_text or not extracted_text.strip():
        raise OrchestrationError("NO_TEXT_EXTRACTED", 422)

    try:
        analysis = analyze_referral(ReferralAnalysisRequest(referral_text=extracted_text))
    except Exception as exc:
        raise OrchestrationError("REFERRAL_ANALYSIS_FAILED", 422) from exc

    referral_payload = _build_initial_referral(
        analysis,
        extracted_text,
        referring_facility,
        location,
    )
    with db.begin():
        referral = create_referral_record(db, referral_payload, commit=False)
        update_referral_status(
            db,
            referral.id,
            "ANALYZED",
            "Document extracted and analyzed; awaiting human review.",
            commit=False,
        )
        referral_id = referral.id
        referral_code = referral.referral_code

    return ReferralProcessingResponse(
        referral_id=referral_id,
        referral_code=referral_code,
        filename=document["filename"],
        file_type=document["file_type"],
        processing_status="REVIEW_REQUIRED",
        current_status="ANALYZED",
        extracted_text=extracted_text,
        analysis=analysis,
        next_action="HUMAN_REVIEW",
        recommendations=None,
    )


def review_referral(
    db: Session,
    referral_id: int,
    review: ReferralReviewRequest,
) -> ReferralReviewResponse:
    recommendations: list[ProviderMatch] | None = None
    with db.begin():
        referral = db.scalar(
            select(Referral)
            .where(Referral.id == referral_id)
            .with_for_update()
        )
        if referral is None:
            raise ReferralNotFoundError(
                f"Referral {referral_id} was not found."
            )
        if referral.status != ReferralStatus.analyzed:
            raise ReferralNotAwaitingReviewError(
                f"Referral {referral_id} is not awaiting human review."
            )

        if not review.approved:
            update_referral_status(
                db,
                referral_id,
                "REJECTED",
                review.note,
                commit=False,
            )
        else:
            referral.patient_name = review.patient_name
            referral.patient_age = review.patient_age
            referral.patient_gender = review.patient_gender
            referral.required_specialty = review.required_specialty
            referral.urgency = review.urgency
            referral.symptoms = review.symptoms
            referral.diagnosis = review.diagnosis
            investigation_summary = ", ".join(review.investigations)
            referral.clinical_summary = (
                f"{referral.clinical_summary}\n\n"
                f"Human-reviewed investigations: {investigation_summary}"
            )
            db.flush()

            update_referral_status(
                db,
                referral_id,
                "VALIDATED",
                review.note,
                commit=False,
            )
            recommendations = match_providers(
                required_specialty=review.required_specialty,
                referral_location=referral.location,
                urgency=review.urgency.value,
            )
            if recommendations:
                update_referral_status(
                    db,
                    referral_id,
                    "MATCHED",
                    "Synthetic provider recommendations generated after human review.",
                    commit=False,
                )

        current_status = referral.status.name.upper()

    return ReferralReviewResponse(
        referral_id=referral_id,
        current_status=current_status,
        recommendations=recommendations,
    )
