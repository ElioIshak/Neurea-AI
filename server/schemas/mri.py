import uuid

from datetime import datetime
from pathlib import Path
from pydantic import BaseModel


class NewMRIInput(BaseModel):
    file_name: str
    patient_id: uuid.UUID
    user_id: uuid.UUID
    case_id: uuid.UUID | None
    file_size: int
    date: datetime
    metadata: dict[str, str | None] | None

class NewMRIOutput(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    case_id: uuid.UUID | None
    user_id: uuid.UUID
    format: str
    storage_key: str

class MRIOutput(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    patient_id: uuid.UUID
    files: list[Path]
    format: str
