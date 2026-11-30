from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.locales import LANGUAGE_PATTERN


class ConversationCreate(BaseModel):
    language: str = Field(default="en", pattern=LANGUAGE_PATTERN)


class MessageCreate(BaseModel):
    message: str = Field(min_length=1, max_length=5000)
    language: str = Field(default="en", pattern=LANGUAGE_PATTERN)
    document_text: str | None = Field(default=None, max_length=30000)


class MemoryCreate(BaseModel):
    content: str = Field(min_length=1, max_length=1000)
    consent: bool


class SpeakRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1500)
    language: str = Field(default="en", pattern=LANGUAGE_PATTERN)


class TaskCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=200)


class TaskUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    status: Literal["pending", "done"] | None = None
    title: str | None = Field(default=None, min_length=1, max_length=200)
