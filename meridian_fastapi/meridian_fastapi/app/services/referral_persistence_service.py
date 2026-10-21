from uuid import uuid4

from sqlalchemy.orm import Session

from ..models import Referral, ReferralStatus
from ..schemas import ReferralCreate
from .referral_lifecycle_service import record_initial_referral_status


def create_referral_record(
    db: Session,
    payload: ReferralCreate,
    *,
    commit: bool = True,
) -> Referral:
    referral = Referral(
        referral_code=f"REF-{uuid4().hex[:8].upper()}",
        **payload.model_dump(),
        status=ReferralStatus.created,
    )
    db.add(referral)
    db.flush()
    record_initial_referral_status(db, referral)

    if commit:
        db.commit()
        db.refresh(referral)

    return referral
