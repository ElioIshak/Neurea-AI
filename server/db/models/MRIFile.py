import uuid

from datetime import datetime
from sqlalchemy import UUID, ForeignKey, DateTime, func, BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import TYPE_CHECKING

from db.db import Base

if TYPE_CHECKING:
    from db.models.Mris import MRI


class MRIFile(Base):
    __tablename__ = 'mri_file'

    id: Mapped[uuid.UUID] = mapped_column(
        UUID, 
        primary_key=True
    )

    mri_id: Mapped[uuid.UUID] = mapped_column(
        UUID, 
        ForeignKey("mris.id", ondelete='CASCADE'), 
        nullable=False
    )

    storage_key: Mapped[str] = mapped_column(
        String, 
        nullable=False
    )

    file_size: Mapped[int] = mapped_column(
        BigInteger, 
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now()
    )

    mri: Mapped['MRI'] = relationship(back_populates='files')