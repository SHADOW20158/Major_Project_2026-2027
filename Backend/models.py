from datetime import datetime , timezone 

from sqlalchemy import  String, Text, DateTime
from sqlalchemy.orm import Mapped,mapped_column

from database import Base

# defines the patients table . each attribute below becomes a column in the table.
class Patient( Base):
    __tablename__ = "patients"
    # unique ID autoincremented for each new patient record 
    id: Mapped[int] = mapped_column (primary_key=True, autoincrement=True)
    
    #  patients name (required for 150 characters)
    name: Mapped[str] = mapped_column(String(150), nullable=False)

    # Reported symptoms, sorted as long text 
    symptoms: Mapped[str | None] = mapped_column(Text)

    # Audit and integrity 
    #  when the record was created (UTC)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default= lambda : datetime.now(timezone.utc),nullable=False)

    # SHA-256 fingerprints of the record(64 hexa char)
    # used by/verify to detect tampering

    record_hash: Mapped[str | None] = mapped_column(String(64), index=True)

    # Readable description of the record , useful when debugging 
    def __repr__(self) -> str:
        return f"<Patient(id={self.id}, name={self.name}, symptoms={self.symptoms})>"


