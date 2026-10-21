from sqlalchemy import text

from ..database import engine


_NEW_REFERRAL_STATUS_LABELS = (
    "analyzed",
    "validated",
    "matched",
    "sent",
    "closed",
)


def ensure_referral_status_enum_values() -> None:
    """Extend an existing PostgreSQL status enum for the lifecycle statuses."""
    if engine.dialect.name != "postgresql":
        return

    with engine.connect() as connection:
        enum_exists = connection.scalar(
            text("SELECT to_regtype('referral_status_enum') IS NOT NULL")
        )
        if not enum_exists:
            return

        for label in _NEW_REFERRAL_STATUS_LABELS:
            connection.execute(
                text(
                    "ALTER TYPE referral_status_enum "
                    f"ADD VALUE IF NOT EXISTS '{label}'"
                )
            )
            connection.commit()


def ensure_referral_status_history_previous_status_nullable() -> None:
    """Allow the initial CREATED history row to have no previous status."""
    if engine.dialect.name != "postgresql":
        return

    with engine.begin() as connection:
        table_exists = connection.scalar(
            text("SELECT to_regclass('referral_status_history') IS NOT NULL")
        )
        if table_exists:
            connection.execute(
                text(
                    "ALTER TABLE referral_status_history "
                    "ALTER COLUMN previous_status DROP NOT NULL"
                )
            )
