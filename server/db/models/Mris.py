import uuid

from datetime import datetime
from enum import Enum
from sqlalchemy import BigInteger, DateTime, ForeignKey, String, func, Enum as sqlEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import Any, TYPE_CHECKING

from db.db import Base

if TYPE_CHECKING:
    from db.models.Cases import Case
    from db.models.MRIFile import MRIFile
    from db.models.Users import User
    from db.models.Patients import Patient


class MRIFormat(str, Enum):
    DICOM_ARCHIVE = "dicom_archive"
    NIFTI_ARCHIVE = "nifti_archive"

class MRI(Base):
    __tablename__ = "mris"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("patients.id"),
        nullable=False,
        index=True,
    )

    case_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cases.id"),
        nullable=True,
        index=True,
    )

    uploaded_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
    )

    file_format: Mapped[MRIFormat] = mapped_column(sqlEnum(MRIFormat), nullable=False) 
    storage_key: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    original_filename: Mapped[str] = mapped_column(String, nullable=False)
    study_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    mri_metadata: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        default=dict,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    patient: Mapped["Patient"] = relationship(back_populates="mris")
    case: Mapped["Case | None"] = relationship(back_populates="mris")
    uploaded_by: Mapped["User"] = relationship()
    files: Mapped[list['MRIFile']] = relationship(back_populates='mri', cascade='all, delete-orphan')
