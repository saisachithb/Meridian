from datetime import datetime
from enum import Enum

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class Urgency(str, Enum):
    low = "Low"
    medium = "Medium"
    high = "High"
    emergency = "Emergency"


class ReferralStatus(str, Enum):
    created = "Created"
    analyzed = "Analyzed"
    validated = "Validated"
    matched = "Matched"
    sent = "Sent"
    reviewed = "Reviewed"
    accepted = "Accepted"
    rejected = "Rejected"
    scheduled = "Scheduled"
    completed = "Completed"
    closed = "Closed"
    rerouted = "Rerouted"


class Referral(Base):
    __tablename__ = "referrals"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    referral_code: Mapped[str] = mapped_column(
        String(30), unique=True, index=True, nullable=False
    )

    patient_name: Mapped[str] = mapped_column(String(120), nullable=False)
    patient_age: Mapped[int] = mapped_column(nullable=False)
    patient_gender: Mapped[str] = mapped_column(String(30), nullable=False)

    symptoms: Mapped[str] = mapped_column(Text, nullable=False)
    clinical_summary: Mapped[str] = mapped_column(Text, nullable=False)
    diagnosis: Mapped[str | None] = mapped_column(Text, nullable=True)

    required_specialty: Mapped[str] = mapped_column(String(100), nullable=False)
    urgency: Mapped[Urgency] = mapped_column(
        SAEnum(Urgency, name="urgency_enum"),
        nullable=False,
    )

    referring_facility: Mapped[str] = mapped_column(String(150), nullable=False)
    location: Mapped[str] = mapped_column(String(150), nullable=False)

    status: Mapped[ReferralStatus] = mapped_column(
        SAEnum(ReferralStatus, name="referral_status_enum"),
        nullable=False,
        default=ReferralStatus.created,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class ReferralStatusHistory(Base):
    __tablename__ = "referral_status_history"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    referral_id: Mapped[int] = mapped_column(
        ForeignKey("referrals.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    previous_status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    new_status: Mapped[str] = mapped_column(String(30), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
