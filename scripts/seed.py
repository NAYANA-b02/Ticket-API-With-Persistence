"""Seed the development database from the project root with `uv run python scripts/seed.py`."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from ticket_api.database import SessionLocal
from ticket_api.db_models import Comment, Ticket, User
from ticket_api.enums import TicketPriority, TicketStatus

USERS = (
    ("Mira Quill", "mira.quill@seed.example.test"),
    ("Orin Vale", "orin.vale@seed.example.test"),
    ("Pella North", "pella.north@seed.example.test"),
)

TICKETS = (
    (
        "Seed: password reset loop",
        "A reset link returns to the sign-in page in a fictional test workspace.",
        TicketStatus.OPEN,
        TicketPriority.LOW,
        "mira.quill@seed.example.test",
    ),
    (
        "Seed: workspace invite delayed",
        "An invitation remains pending after the fictional recipient accepts it.",
        TicketStatus.IN_PROGRESS,
        TicketPriority.MEDIUM,
        "orin.vale@seed.example.test",
    ),
    (
        "Seed: attachment preview blank",
        "A sample attachment preview appears blank in the fictional ticket portal.",
        TicketStatus.RESOLVED,
        TicketPriority.HIGH,
        "pella.north@seed.example.test",
    ),
    (
        "Seed: notification preferences",
        "A fictional workspace notification preference does not persist.",
        TicketStatus.CLOSED,
        TicketPriority.URGENT,
        "mira.quill@seed.example.test",
    ),
    (
        "Seed: export job queued",
        "A fictional sample export remains in the queue longer than expected.",
        TicketStatus.OPEN,
        TicketPriority.URGENT,
        "orin.vale@seed.example.test",
    ),
    (
        "Seed: duplicate project labels",
        "Two fictional project labels appear identical in a sample workspace.",
        TicketStatus.RESOLVED,
        TicketPriority.LOW,
        "pella.north@seed.example.test",
    ),
)

COMMENTS = (
    (
        "Seed note: reproduced in a clean fictional browser session.",
        "Seed: password reset loop",
        "orin.vale@seed.example.test",
    ),
    (
        "Seed note: a temporary workaround was documented for the sample workspace.",
        "Seed: workspace invite delayed",
        "pella.north@seed.example.test",
    ),
    (
        "Seed note: the preview was verified with a fictional sample file.",
        "Seed: attachment preview blank",
        "mira.quill@seed.example.test",
    ),
)


def _record_result(
    counts: dict[str, dict[str, int]],
    entity: str,
    *,
    inserted: bool,
) -> None:
    key = "inserted" if inserted else "already_existing"
    counts[entity][key] += 1


def seed_data(session: Session) -> dict[str, dict[str, int]]:
    counts = {
        entity: {"inserted": 0, "already_existing": 0}
        for entity in ("users", "tickets", "comments")
    }

    users_by_email: dict[str, User] = {}
    for name, email in USERS:
        user = session.scalar(select(User).where(User.email == email))
        inserted = user is None
        if user is None:
            user = User(name=name, email=email)
            session.add(user)
            session.flush()
        users_by_email[email] = user
        _record_result(counts, "users", inserted=inserted)

    tickets_by_title: dict[str, Ticket] = {}
    for title, description, status, priority, owner_email in TICKETS:
        matches = session.scalars(
            select(Ticket).where(Ticket.title == title)
        ).all()
        if len(matches) > 1:
            raise RuntimeError(f"Multiple seed tickets found for {title!r}")

        inserted = not matches
        if matches:
            ticket = matches[0]
            if ticket.user_id != users_by_email[owner_email].id:
                raise RuntimeError(f"Seed ticket {title!r} has an unexpected owner")
        else:
            ticket = Ticket(
                title=title,
                description=description,
                status=status,
                priority=priority,
                user_id=users_by_email[owner_email].id,
            )
            session.add(ticket)
            session.flush()
        tickets_by_title[title] = ticket
        _record_result(counts, "tickets", inserted=inserted)

    for content, ticket_title, author_email in COMMENTS:
        ticket_id = tickets_by_title[ticket_title].id
        user_id = users_by_email[author_email].id
        matches = session.scalars(
            select(Comment).where(
                Comment.content == content,
                Comment.ticket_id == ticket_id,
                Comment.user_id == user_id,
            )
        ).all()
        if len(matches) > 1:
            raise RuntimeError(f"Multiple seed comments found for {content!r}")

        inserted = not matches
        if inserted:
            session.add(
                Comment(
                    content=content,
                    ticket_id=ticket_id,
                    user_id=user_id,
                )
            )
            session.flush()
        _record_result(counts, "comments", inserted=inserted)

    return counts


def main() -> None:
    with SessionLocal.begin() as session:
        counts = seed_data(session)

    print("Seed data complete:")
    for entity, result in counts.items():
        print(
            f"  {entity}: inserted={result['inserted']}, "
            f"already_existing={result['already_existing']}"
        )


if __name__ == "__main__":
    main()
