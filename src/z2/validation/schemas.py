import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


class UserCreate(BaseModel):
    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        pattern=r"^[a-zA-Z0-9_]+$",
        description="Username must be 3-50 alphanumeric characters or underscores",
        examples=["john_doe"],
    )
    email: EmailStr = Field(description="Valid email address", examples=["john@example.com"])
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Password must be at least 8 characters with uppercase, lowercase, and a digit",
        examples=["SecurePass123"],
    )

    @field_validator("password")
    @classmethod
    def password_must_have_uppercase(cls, v: str) -> str:
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        if v.strip() != v:
            raise ValueError("Password must not have leading or trailing whitespace")
        return v


class UserLogin(BaseModel):
    username: str = Field(..., min_length=1, description="Username", examples=["john_doe"])
    password: str = Field(..., min_length=1, description="Password", examples=["SecurePass123"])


class NoteCreate(BaseModel):
    title: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Note title",
        examples=["My Note"],
    )
    content: str = Field(
        ...,
        min_length=1,
        max_length=100_000,
        description="Note content (max 100,000 characters)",
        examples=["This is the note content."],
    )

    @field_validator("title")
    @classmethod
    def title_must_not_be_whitespace(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Title must not be empty or whitespace only")
        return v

    @field_validator("content")
    @classmethod
    def content_must_not_be_whitespace(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Content must not be empty or whitespace only")
        return v


class NoteUpdate(BaseModel):
    title: str | None = Field(
        default=None,
        min_length=1,
        max_length=200,
        description="New title",
        examples=["Updated Title"],
    )
    content: str | None = Field(
        default=None,
        min_length=1,
        max_length=100_000,
        description="New content (max 100,000 characters)",
        examples=["Updated content."],
    )

    @field_validator("title")
    @classmethod
    def title_must_not_be_whitespace(cls, v: str | None) -> str | None:
        if v is not None and not v.strip():
            raise ValueError("Title must not be empty or whitespace only")
        return v

    @field_validator("content")
    @classmethod
    def content_must_not_be_whitespace(cls, v: str | None) -> str | None:
        if v is not None and not v.strip():
            raise ValueError("Content must not be empty or whitespace only")
        return v

    @model_validator(mode="after")
    def at_least_one_field(self) -> "NoteUpdate":
        if self.title is None and self.content is None:
            raise ValueError("At least one of title or content must be provided")
        return self


class NoteResponse(BaseModel):
    id: uuid.UUID
    title: str
    content: str
    owner_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = Field(default=3600, description="Token lifetime in seconds")


class TokenData(BaseModel):
    user_id: str
    username: str


class HealthResponse(BaseModel):
    status: str
    version: str
    timestamp: datetime


class ReadyResponse(BaseModel):
    status: str
    database: str