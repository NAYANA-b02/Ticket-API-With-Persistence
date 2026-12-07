import re
from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)
from pydantic.json_schema import SkipJsonSchema

from ticket_api.enums import TicketPriority, TicketStatus


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=100)
    email: str = Field(
        max_length=254,
        json_schema_extra={"format": "email"},
    )

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        pattern = (
            r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@"
            r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
            r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+"
        )
        if re.fullmatch(pattern, value) is None:
            raise ValueError("email must be a valid email address")
        return value


class TicketCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=10000)
    status: TicketStatus = TicketStatus.OPEN
    priority: TicketPriority = TicketPriority.MEDIUM
    user_id: int = Field(ge=1)


class TicketUpdate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"minProperties": 1},
    )

    title: str | SkipJsonSchema[None] = Field(
        default=None,
        min_length=1,
        max_length=200,
    )
    description: str | SkipJsonSchema[None] = Field(
        default=None,
        min_length=1,
        max_length=10000,
    )
    status: TicketStatus | SkipJsonSchema[None] = None
    priority: TicketPriority | SkipJsonSchema[None] = None

    @model_validator(mode="after")
    def require_at_least_one_field(self) -> "TicketUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one ticket field must be provided")
        return self


class CommentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1, max_length=10000)
    user_id: int = Field(ge=1)


class ORMResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")


class User(ORMResponse):
    id: int = Field(ge=1, json_schema_extra={"readOnly": True})
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(
        max_length=254,
        json_schema_extra={"format": "email"},
    )
    created_at: datetime = Field(json_schema_extra={"readOnly": True})


class Ticket(ORMResponse):
    id: int = Field(ge=1, json_schema_extra={"readOnly": True})
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=10000)
    status: TicketStatus
    priority: TicketPriority
    user_id: int = Field(ge=1)
    created_at: datetime = Field(json_schema_extra={"readOnly": True})
    updated_at: datetime = Field(json_schema_extra={"readOnly": True})


class Comment(ORMResponse):
    id: int = Field(ge=1, json_schema_extra={"readOnly": True})
    content: str = Field(min_length=1, max_length=10000)
    ticket_id: int = Field(ge=1)
    user_id: int = Field(ge=1)
    created_at: datetime = Field(json_schema_extra={"readOnly": True})


class PageMetadata(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=100)
    total: int = Field(ge=0)


class UserPage(PageMetadata):
    items: list[User]


class TicketPage(PageMetadata):
    items: list[Ticket]


class CommentPage(PageMetadata):
    items: list[Comment]


class ProblemDetails(BaseModel):
    model_config = ConfigDict(extra="allow")

    type: str = Field(
        default="about:blank",
        json_schema_extra={"format": "uri-reference"},
    )
    title: str | SkipJsonSchema[None] = None
    status: int | SkipJsonSchema[None] = Field(default=None, ge=400, le=599)
    detail: str | SkipJsonSchema[None] = None
    instance: str | SkipJsonSchema[None] = Field(
        default=None,
        json_schema_extra={"format": "uri-reference"},
    )
