from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .models import ReferralStatus, Urgency


MedicalSpecialty = Literal[
    "Cardiology",
    "Neurology",
    "Orthopedics",
    "Dermatology",
    "ENT",
    "Ophthalmology",
    "Gastroenterology",
    "Pulmonology",
    "Oncology",
    "General Medicine",
]
ReferralUrgency = Literal["Low", "Medium", "High", "Emergency", "Unknown"]
LifecycleStatus = Literal[
    "CREATED",
    "ANALYZED",
    "VALIDATED",
    "MATCHED",
    "SENT",
    "ACCEPTED",
    "REJECTED",
    "SCHEDULED",
    "COMPLETED",
    "CLOSED",
]


class ReferralStatusUpdateRequest(BaseModel):
    status: LifecycleStatus
    note: str | None = Field(default=None, max_length=2000)


class ReferralStatusUpdateResponse(BaseModel):
    referral_id: int
    status: LifecycleStatus


class ReferralStatusHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    previous_status: str | None
    new_status: str
    timestamp: datetime
    note: str | None


class ProviderMatchRequest(BaseModel):
    specialty: str = Field(min_length=1, max_length=100)
    location: str = Field(min_length=1, max_length=150)
    urgency: ReferralUrgency


class ProviderRecommendation(BaseModel):
    provider_id: str
    provider_name: str
    specialty: str
    location: str
    availability: str
    match_score: float


class ProviderMatchResponse(BaseModel):
    recommendations: list[ProviderRecommendation]


class ReferralAnalysisRequest(BaseModel):
    referral_text: str = Field(min_length=1)


class ReferralAnalysisResponse(BaseModel):
    specialty: MedicalSpecialty | None
    urgency: ReferralUrgency
    symptoms: list[str]
    diagnosis: str | None
    investigations: list[str]
    missing_information: list[str]
    explanation: str


class ReferralProcessingResponse(BaseModel):
    referral_id: int
    referral_code: str
    filename: str
    file_type: str
    processing_status: Literal["REVIEW_REQUIRED"]
    current_status: Literal["ANALYZED"]
    extracted_text: str
    analysis: ReferralAnalysisResponse
    next_action: Literal["HUMAN_REVIEW"]
    recommendations: None


class ReferralReviewRequest(BaseModel):
    approved: bool
    patient_name: str = Field(min_length=1, max_length=120)
    patient_age: int = Field(ge=0, le=120)
    patient_gender: str = Field(min_length=1, max_length=30)
    required_specialty: MedicalSpecialty
    urgency: Urgency
    symptoms: str = Field(min_length=1)
    diagnosis: str | None = None
    investigations: list[str]
    note: str | None = Field(default=None, max_length=2000)


class ReferralReviewResponse(BaseModel):
    referral_id: int
    current_status: LifecycleStatus
    recommendations: list[ProviderRecommendation] | None


class ReferralCreate(BaseModel):
    patient_name: str = Field(min_length=1, max_length=120)
    patient_age: int = Field(ge=0, le=120)
    patient_gender: str = Field(min_length=1, max_length=30)

    symptoms: str = Field(min_length=1)
    clinical_summary: str = Field(min_length=1)
    diagnosis: str | None = None

    required_specialty: str = Field(min_length=1, max_length=100)
    urgency: Urgency

    referring_facility: str = Field(min_length=1, max_length=150)
    location: str = Field(min_length=1, max_length=150)


class ReferralResponse(ReferralCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    referral_code: str
    status: ReferralStatus
    created_at: datetime
