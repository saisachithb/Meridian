from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Referral, ReferralStatus, ReferralStatusHistory


class ReferralNotFoundError(LookupError):
    pass


def record_initial_referral_status(
    db: Session,
    referral: Referral,
) -> None:
    db.add(
        ReferralStatusHistory(
            referral_id=referral.id,
            previous_status=None,
            new_status=referral.status.name.upper(),
        )
    )


def update_referral_status(
    db: Session,
    referral_id: int,
    new_status: str,
    note: str | None = None,
    *,
    commit: bool = True,
) -> str:
    referral = db.scalar(
        select(Referral)
        .where(Referral.id == referral_id)
        .with_for_update()
    )
    if referral is None:
        raise ReferralNotFoundError(f"Referral {referral_id} was not found.")

    target_status = ReferralStatus[new_status.lower()]
    previous_status = referral.status.name.upper()
    if referral.status != target_status:
        db.add(
            ReferralStatusHistory(
                referral_id=referral.id,
                previous_status=previous_status,
                new_status=new_status,
                note=note,
            )
        )
        referral.status = target_status
        if commit:
            db.commit()
            db.refresh(referral)
        else:
            db.flush()

    return referral.status.name.upper()


def get_referral_status_history(
    db: Session,
    referral_id: int,
) -> list[ReferralStatusHistory]:
    if db.get(Referral, referral_id) is None:
        raise ReferralNotFoundError(f"Referral {referral_id} was not found.")

    statement = (
        select(ReferralStatusHistory)
        .where(ReferralStatusHistory.referral_id == referral_id)
        .order_by(
            ReferralStatusHistory.timestamp.asc(),
            ReferralStatusHistory.id.asc(),
        )
    )
    return list(db.scalars(statement).all())
