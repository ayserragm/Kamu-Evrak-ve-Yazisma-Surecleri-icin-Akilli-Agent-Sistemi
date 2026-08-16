from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentCreate(BaseModel):
    title: str
    content: str


class DocumentUpdate(BaseModel):
    title: str
    content: str
    document_type: str | None = None
    target_unit: str | None = None


class DocumentResponse(BaseModel):
    id: int
    title: str
    content: str
    document_type: str | None = None
    target_unit: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)