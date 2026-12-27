import uuid

from pydantic import BaseModel


class NewMriInput(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    user_id: uuid.UUID

