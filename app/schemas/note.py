from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class NoteBase(BaseModel):
    title: str = Field(max_length=100, min_length=1)
    content: str = ""
    is_pinned: bool = False


# Client JSON ---> FastAPI ---> Dictionary
class NoteCreate(NoteBase):
    pass


# Client JSON ---> FastAPI ---> Dictionary
class NoteUpdate(BaseModel):
    title: str | None = Field(
        default=None,
        max_length=100,
        min_length=1
    )
    content: str | None = None
    is_pinned: bool | None = None


# DB ---> SQLAlchemy Object ---> Dictionary
# [Convert this to a Dictionary]
class NoteRead(NoteBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime