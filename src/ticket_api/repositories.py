from collections.abc import Mapping
from dataclasses import dataclass
from typing import Generic, TypeVar

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ticket_api.db_models import Comment, Ticket, User
from ticket_api.enums import TicketPriority, TicketStatus

T = TypeVar("T")
TicketUpdateValue = str | TicketStatus | TicketPriority


@dataclass(frozen=True)
class PageResult(Generic[T]):
    items: list[T]
    page: int
    page_size: int
    total: int


def _validate_pagination(page: int, page_size: int) -> None:
    if page < 1:
        raise ValueError("page must be at least 1")
    if not 1 <= page_size <= 100:
        raise ValueError("page_size must be between 1 and 100")


def _commit_entity(session: Session, entity: T) -> T:
    try:
        session.add(entity)
        session.commit()
        session.refresh(entity)
    except Exception:
        session.rollback()
        raise
    return entity


def create_user(session: Session, *, name: str, email: str) -> User:
    return _commit_entity(session, User(name=name, email=email))


def list_users(
    session: Session,
    *,
    page: int = 1,
    page_size: int = 20,
) -> PageResult[User]:
    _validate_pagination(page, page_size)
    total = session.scalar(select(func.count()).select_from(User)) or 0
    statement = (
        select(User)
        .order_by(User.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return PageResult(
        items=list(session.scalars(statement).all()),
        page=page,
        page_size=page_size,
        total=total,
    )


def get_user(session: Session, user_id: int) -> User | None:
    return session.get(User, user_id)


def create_ticket(
    session: Session,
    *,
    title: str,
    description: str,
    user_id: int,
    status: TicketStatus = TicketStatus.OPEN,
    priority: TicketPriority = TicketPriority.MEDIUM,
) -> Ticket:
    ticket = Ticket(
        title=title,
        description=description,
        user_id=user_id,
        status=status,
        priority=priority,
    )
    return _commit_entity(session, ticket)


def list_tickets(
    session: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    status: TicketStatus | None = None,
    priority: TicketPriority | None = None,
) -> PageResult[Ticket]:
    _validate_pagination(page, page_size)
    conditions = []
    if status is not None:
        conditions.append(Ticket.status == status)
    if priority is not None:
        conditions.append(Ticket.priority == priority)

    total = session.scalar(
        select(func.count()).select_from(Ticket).where(*conditions)
    ) or 0
    statement = (
        select(Ticket)
        .where(*conditions)
        .order_by(Ticket.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return PageResult(
        items=list(session.scalars(statement).all()),
        page=page,
        page_size=page_size,
        total=total,
    )


def get_ticket(session: Session, ticket_id: int) -> Ticket | None:
    return session.get(Ticket, ticket_id)


def update_ticket(
    session: Session,
    ticket_id: int,
    updates: Mapping[str, TicketUpdateValue],
) -> Ticket | None:
    allowed_fields = {"title", "description", "status", "priority"}
    unknown_fields = updates.keys() - allowed_fields
    if unknown_fields:
        fields = ", ".join(sorted(unknown_fields))
        raise ValueError(f"Unsupported ticket fields: {fields}")
    if not updates:
        raise ValueError("At least one ticket field must be provided")

    ticket = session.get(Ticket, ticket_id)
    if ticket is None:
        return None

    try:
        for field, value in updates.items():
            setattr(ticket, field, value)
        session.commit()
        session.refresh(ticket)
    except Exception:
        session.rollback()
        raise
    return ticket


def delete_ticket(session: Session, ticket_id: int) -> bool:
    ticket = session.get(Ticket, ticket_id)
    if ticket is None:
        return False

    try:
        session.delete(ticket)
        session.commit()
    except Exception:
        session.rollback()
        raise
    return True


def create_comment(
    session: Session,
    *,
    content: str,
    ticket_id: int,
    user_id: int,
) -> Comment:
    comment = Comment(content=content, ticket_id=ticket_id, user_id=user_id)
    return _commit_entity(session, comment)


def list_comments(
    session: Session,
    ticket_id: int,
    *,
    page: int = 1,
    page_size: int = 20,
) -> PageResult[Comment]:
    _validate_pagination(page, page_size)
    condition = Comment.ticket_id == ticket_id
    total = session.scalar(
        select(func.count()).select_from(Comment).where(condition)
    ) or 0
    statement = (
        select(Comment)
        .where(condition)
        .order_by(Comment.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return PageResult(
        items=list(session.scalars(statement).all()),
        page=page,
        page_size=page_size,
        total=total,
    )
