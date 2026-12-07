from fastapi import APIRouter, Depends, Path, Query, Response
from sqlalchemy.orm import Session

from ticket_api import services
from ticket_api.database import get_db
from ticket_api.enums import TicketPriority, TicketStatus
from ticket_api.schemas import (
    Comment,
    CommentCreate,
    CommentPage,
    ProblemDetails,
    Ticket,
    TicketCreate,
    TicketPage,
    TicketUpdate,
    User,
    UserCreate,
    UserPage,
)

router = APIRouter()

_PROBLEM_DESCRIPTIONS = {
    400: "The request cannot be applied.",
    404: "The requested resource does not exist.",
    422: "The request failed validation.",
}


def _problem_responses(*status_codes: int) -> dict[int, dict[str, object]]:
    return {
        status_code: {
            "model": ProblemDetails,
            "description": _PROBLEM_DESCRIPTIONS[status_code],
            "content": {"application/problem+json": {}},
        }
        for status_code in status_codes
    }


@router.post(
    "/users",
    response_model=User,
    status_code=201,
    responses=_problem_responses(400, 422),
    tags=["Users"],
    operation_id="createUser",
    summary="Create a user",
)
def create_user(payload: UserCreate, db: Session = Depends(get_db)) -> User:
    return services.create_user(db, name=payload.name, email=payload.email)


@router.get(
    "/users",
    response_model=UserPage,
    responses=_problem_responses(400, 422),
    tags=["Users"],
    operation_id="listUsers",
    summary="List users",
)
def list_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> UserPage:
    return services.list_users(db, page=page, page_size=page_size)


@router.get(
    "/users/{user_id}",
    response_model=User,
    responses=_problem_responses(404, 422),
    tags=["Users"],
    operation_id="getUser",
    summary="Retrieve a user",
)
def get_user(
    user_id: int = Path(ge=1),
    db: Session = Depends(get_db),
) -> User:
    return services.get_user(db, user_id)


@router.post(
    "/tickets",
    response_model=Ticket,
    status_code=201,
    responses=_problem_responses(400, 422),
    tags=["Tickets"],
    operation_id="createTicket",
    summary="Create a ticket",
)
def create_ticket(
    payload: TicketCreate,
    db: Session = Depends(get_db),
) -> Ticket:
    return services.create_ticket(
        db,
        title=payload.title,
        description=payload.description,
        user_id=payload.user_id,
        status=payload.status,
        priority=payload.priority,
    )


@router.get(
    "/tickets",
    response_model=TicketPage,
    responses=_problem_responses(400, 422),
    tags=["Tickets"],
    operation_id="listTickets",
    summary="List tickets",
)
def list_tickets(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: TicketStatus | None = None,
    priority: TicketPriority | None = None,
    db: Session = Depends(get_db),
) -> TicketPage:
    return services.list_tickets(
        db,
        page=page,
        page_size=page_size,
        status=status,
        priority=priority,
    )


@router.get(
    "/tickets/{ticket_id}",
    response_model=Ticket,
    responses=_problem_responses(404, 422),
    tags=["Tickets"],
    operation_id="getTicket",
    summary="Retrieve a ticket",
)
def get_ticket(
    ticket_id: int = Path(ge=1),
    db: Session = Depends(get_db),
) -> Ticket:
    return services.get_ticket(db, ticket_id)


@router.patch(
    "/tickets/{ticket_id}",
    response_model=Ticket,
    responses=_problem_responses(400, 404, 422),
    tags=["Tickets"],
    operation_id="updateTicket",
    summary="Partially update a ticket",
    description=(
        "At least one updatable field must be provided. "
        "The ticket owner cannot be changed through this operation."
    ),
)
def update_ticket(
    payload: TicketUpdate,
    ticket_id: int = Path(ge=1),
    db: Session = Depends(get_db),
) -> Ticket:
    return services.update_ticket(
        db,
        ticket_id,
        payload.model_dump(exclude_unset=True),
    )


@router.delete(
    "/tickets/{ticket_id}",
    status_code=204,
    response_class=Response,
    responses=_problem_responses(404, 422),
    tags=["Tickets"],
    operation_id="deleteTicket",
    summary="Delete a ticket",
)
def delete_ticket(
    ticket_id: int = Path(ge=1),
    db: Session = Depends(get_db),
) -> Response:
    services.delete_ticket(db, ticket_id)
    return Response(status_code=204)


@router.post(
    "/tickets/{ticket_id}/comments",
    response_model=Comment,
    status_code=201,
    responses=_problem_responses(400, 404, 422),
    tags=["Comments"],
    operation_id="createComment",
    summary="Add a comment to a ticket",
)
def create_comment(
    payload: CommentCreate,
    ticket_id: int = Path(ge=1),
    db: Session = Depends(get_db),
) -> Comment:
    return services.create_comment(
        db,
        content=payload.content,
        ticket_id=ticket_id,
        user_id=payload.user_id,
    )


@router.get(
    "/tickets/{ticket_id}/comments",
    response_model=CommentPage,
    responses=_problem_responses(400, 404, 422),
    tags=["Comments"],
    operation_id="listComments",
    summary="List comments for a ticket",
)
def list_comments(
    ticket_id: int = Path(ge=1),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> CommentPage:
    return services.list_comments(
        db,
        ticket_id,
        page=page,
        page_size=page_size,
    )
