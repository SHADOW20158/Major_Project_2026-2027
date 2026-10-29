from datetime import datetime, timezone

from sqlalchemy import String, Text, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


# Defines the patients table. Each attribute below becomes a column in the table.
class Patient(Base):
    __tablename__ = "patients"

    # Unique ID, auto-incremented for each new patient record
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Patient's name (required, up to 150 characters)
    name: Mapped[str] = mapped_column(String(150), nullable=False)

    # Reported symptoms, stored as long text
    symptoms: Mapped[str | None] = mapped_column(Text)

    # When the record was created (UTC)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # SHA-256 fingerprint of the record (64 hex characters)
    record_hash: Mapped[str | None] = mapped_column(String(64), index=True)

    # Readable description of the record, useful when debugging
    def __repr__(self) -> str:
        return f"<Patient(id={self.id}, name={self.name})>"


# Defines the ledger table. Each row is one block in the hash-chained ledger.
class LedgerBlock(Base):
    __tablename__ = "ledger"

    # Block number (1, 2, 3, ...)
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Which patient record this block refers to
    patient_id: Mapped[int] = mapped_column(nullable=False, index=True)

    # What happened, e.g. RECORD_CREATED
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)

    # SHA-256 fingerprint of the patient record at that moment
    record_hash: Mapped[str] = mapped_column(String(64), nullable=False)

    # Time the block was created, stored as text so the hash stays stable
    timestamp: Mapped[str] = mapped_column(String(40), nullable=False)

    # Hash of the previous block (this links the blocks into a chain)
    prev_hash: Mapped[str] = mapped_column(String(64), nullable=False)

    # Hash of this block's own contents
    block_hash: Mapped[str] = mapped_column(String(64), nullable=False)