from collections.abc import Mapping

from sqlalchemy.orm import Session

from ticket_api import repositories
from ticket_api.db_models import Comment, Ticket, User
from ticket_api.enums import TicketPriority, TicketStatus


class ResourceNotFoundError(LookupError):
    def __init__(self, resource: str, resource_id: int) -> None:
        self.resource = resource
        self.resource_id = resource_id
        super().__init__(f"{resource} with id {resource_id} was not found")


class RelatedResourceNotFoundError(ValueError):
    def __init__(self, field: str, resource_id: int) -> None:
        self.field = field
        self.resource_id = resource_id
        super().__init__(f"{field} {resource_id} does not identify an existing resource")


def create_user(session: Session, *, name: str, email: str) -> User:
    return repositories.create_user(session, name=name, email=email)


def list_users(
    session: Session,
    *,
    page: int = 1,
    page_size: int = 20,
) -> repositories.PageResult[User]:
    return repositories.list_users(session, page=page, page_size=page_size)


def get_user(session: Session, user_id: int) -> User:
    user = repositories.get_user(session, user_id)
    if user is None:
        raise ResourceNotFoundError("User", user_id)
    return user


def create_ticket(
    session: Session,
    *,
    title: str,
    description: str,
    user_id: int,
    status: TicketStatus = TicketStatus.OPEN,
    priority: TicketPriority = TicketPriority.MEDIUM,
) -> Ticket:
    if repositories.get_user(session, user_id) is None:
        raise RelatedResourceNotFoundError("user_id", user_id)
    return repositories.create_ticket(
        session,
        title=title,
        description=description,
        user_id=user_id,
        status=status,
        priority=priority,
    )


def list_tickets(
    session: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    status: TicketStatus | None = None,
    priority: TicketPriority | None = None,
) -> repositories.PageResult[Ticket]:
    return repositories.list_tickets(
        session,
        page=page,
        page_size=page_size,
        status=status,
        priority=priority,
    )


def get_ticket(session: Session, ticket_id: int) -> Ticket:
    ticket = repositories.get_ticket(session, ticket_id)
    if ticket is None:
        raise ResourceNotFoundError("Ticket", ticket_id)
    return ticket


def update_ticket(
    session: Session,
    ticket_id: int,
    updates: Mapping[str, repositories.TicketUpdateValue],
) -> Ticket:
    allowed_fields = {"title", "description", "status", "priority"}
    unknown_fields = updates.keys() - allowed_fields
    if unknown_fields:
        fields = ", ".join(sorted(unknown_fields))
        raise ValueError(f"Unsupported ticket fields: {fields}")
    if not updates:
        raise ValueError("At least one ticket field must be provided")

    ticket = repositories.update_ticket(session, ticket_id, updates)
    if ticket is None:
        raise ResourceNotFoundError("Ticket", ticket_id)
    return ticket


def delete_ticket(session: Session, ticket_id: int) -> None:
    if not repositories.delete_ticket(session, ticket_id):
        raise ResourceNotFoundError("Ticket", ticket_id)


def create_comment(
    session: Session,
    *,
    content: str,
    ticket_id: int,
    user_id: int,
) -> Comment:
    if repositories.get_ticket(session, ticket_id) is None:
        raise ResourceNotFoundError("Ticket", ticket_id)
    if repositories.get_user(session, user_id) is None:
        raise RelatedResourceNotFoundError("user_id", user_id)
    return repositories.create_comment(
        session,
        content=content,
        ticket_id=ticket_id,
        user_id=user_id,
    )


def list_comments(
    session: Session,
    ticket_id: int,
    *,
    page: int = 1,
    page_size: int = 20,
) -> repositories.PageResult[Comment]:
    if repositories.get_ticket(session, ticket_id) is None:
        raise ResourceNotFoundError("Ticket", ticket_id)
    return repositories.list_comments(
        session,
        ticket_id,
        page=page,
        page_size=page_size,
    )
