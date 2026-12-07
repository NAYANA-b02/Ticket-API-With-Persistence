from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from fastapi.testclient import TestClient

from ticket_api.db_models import Comment


def assert_problem(response, status_code: int) -> dict[str, object]:
    assert response.status_code == status_code
    assert response.headers["content-type"] == "application/problem+json"
    body = response.json()
    assert set(body) == {"type", "title", "status", "detail", "instance"}
    assert body["type"] == "about:blank"
    assert body["status"] == status_code
    assert isinstance(body["title"], str)
    assert isinstance(body["detail"], str)
    assert isinstance(body["instance"], str)
    return body


def create_user(client: TestClient, suffix: str = "1") -> dict[str, object]:
    response = client.post(
        "/users",
        json={"name": f"Test User {suffix}", "email": f"user{suffix}@example.test"},
    )
    assert response.status_code == 201
    return response.json()


def create_ticket(
    client: TestClient,
    user_id: int,
    *,
    title: str,
    status: str = "open",
    priority: str = "medium",
) -> dict[str, object]:
    response = client.post(
        "/tickets",
        json={
            "title": title,
            "description": f"Description for {title}",
            "user_id": user_id,
            "status": status,
            "priority": priority,
        },
    )
    assert response.status_code == 201
    return response.json()


def test_create_and_retrieve_user(client: TestClient) -> None:
    created = create_user(client)

    assert set(created) == {"id", "name", "email", "created_at"}
    assert created["id"] > 0
    assert created["name"] == "Test User 1"
    assert created["email"] == "user1@example.test"
    assert created["created_at"]

    retrieved_response = client.get(f"/users/{created['id']}")
    assert retrieved_response.status_code == 200
    assert retrieved_response.json() == created


def test_list_users_paginates_with_total_metadata(client: TestClient) -> None:
    created_users = [create_user(client, str(index)) for index in range(1, 4)]

    response = client.get("/users", params={"page": 2, "page_size": 2})

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"items", "page", "page_size", "total"}
    assert [user["id"] for user in body["items"]] == [created_users[2]["id"]]
    assert (body["page"], body["page_size"], body["total"]) == (2, 2, 3)


def test_ticket_create_retrieve_update_and_delete(client: TestClient) -> None:
    user = create_user(client)
    created = create_ticket(client, user["id"], title="Account access")

    assert set(created) == {
        "id",
        "title",
        "description",
        "status",
        "priority",
        "user_id",
        "created_at",
        "updated_at",
    }
    assert created["status"] == "open"
    assert created["priority"] == "medium"
    assert created["user_id"] == user["id"]

    retrieved = client.get(f"/tickets/{created['id']}")
    assert retrieved.status_code == 200
    assert retrieved.json() == created

    updated = client.patch(
        f"/tickets/{created['id']}",
        json={"title": "Updated account access", "status": "in_progress"},
    )
    assert updated.status_code == 200
    updated_body = updated.json()
    assert updated_body["title"] == "Updated account access"
    assert updated_body["status"] == "in_progress"
    assert updated_body["user_id"] == user["id"]
    assert updated_body["id"] == created["id"]

    deleted = client.delete(f"/tickets/{created['id']}")
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert_problem(client.get(f"/tickets/{created['id']}"), 404)


def test_ticket_filters_and_pagination(client: TestClient) -> None:
    user = create_user(client)
    create_ticket(client, user["id"], title="Open high A", status="open", priority="high")
    create_ticket(client, user["id"], title="Open low", status="open", priority="low")
    create_ticket(client, user["id"], title="Resolved high", status="resolved", priority="high")
    create_ticket(client, user["id"], title="Open high B", status="open", priority="high")

    status_filtered = client.get("/tickets", params={"status": "open"})
    assert status_filtered.status_code == 200
    assert status_filtered.json()["total"] == 3
    assert all(item["status"] == "open" for item in status_filtered.json()["items"])

    priority_filtered = client.get("/tickets", params={"priority": "high"})
    assert priority_filtered.status_code == 200
    assert priority_filtered.json()["total"] == 3
    assert all(item["priority"] == "high" for item in priority_filtered.json()["items"])

    first_page = client.get(
        "/tickets",
        params={"status": "open", "priority": "high", "page": 1, "page_size": 1},
    )
    second_page = client.get(
        "/tickets",
        params={"status": "open", "priority": "high", "page": 2, "page_size": 1},
    )
    assert first_page.status_code == second_page.status_code == 200
    first_body = first_page.json()
    second_body = second_page.json()
    assert (first_body["page"], first_body["page_size"], first_body["total"]) == (1, 1, 2)
    assert (second_body["page"], second_body["page_size"], second_body["total"]) == (2, 1, 2)
    assert first_body["items"][0]["id"] != second_body["items"][0]["id"]


def test_create_and_list_comments_with_pagination(client: TestClient) -> None:
    owner = create_user(client, "owner")
    author = create_user(client, "author")
    ticket = create_ticket(client, owner["id"], title="Commented ticket")

    created_responses = [
        client.post(
            f"/tickets/{ticket['id']}/comments",
            json={"content": f"Comment {index}", "user_id": author["id"]},
        )
        for index in range(1, 3)
    ]
    assert all(response.status_code == 201 for response in created_responses)
    first_comment = created_responses[0].json()
    assert set(first_comment) == {"id", "content", "ticket_id", "user_id", "created_at"}
    assert first_comment["ticket_id"] == ticket["id"]
    assert first_comment["user_id"] == author["id"]

    first_page = client.get(
        f"/tickets/{ticket['id']}/comments",
        params={"page": 1, "page_size": 1},
    )
    second_page = client.get(
        f"/tickets/{ticket['id']}/comments",
        params={"page": 2, "page_size": 1},
    )
    assert first_page.status_code == second_page.status_code == 200
    for page_response, page_number in ((first_page, 1), (second_page, 2)):
        body = page_response.json()
        assert set(body) == {"items", "page", "page_size", "total"}
        assert (body["page"], body["page_size"], body["total"]) == (page_number, 1, 2)
        assert len(body["items"]) == 1
        assert body["items"][0]["ticket_id"] == ticket["id"]


def test_missing_users_tickets_and_comments_return_problem_details(
    client: TestClient,
) -> None:
    assert_problem(client.get("/users/999"), 404)
    assert_problem(client.get("/tickets/999"), 404)
    assert_problem(client.delete("/tickets/999"), 404)
    assert_problem(client.get("/tickets/999/comments"), 404)
    assert_problem(
        client.post(
            "/tickets/999/comments",
            json={"content": "Missing ticket", "user_id": 1},
        ),
        404,
    )


def test_invalid_foreign_key_references_return_problem_details(
    client: TestClient,
) -> None:
    invalid_ticket = client.post(
        "/tickets",
        json={
            "title": "Invalid owner",
            "description": "Owner does not exist",
            "user_id": 999,
        },
    )
    assert_problem(invalid_ticket, 400)

    user = create_user(client)
    ticket = create_ticket(client, user["id"], title="Comment reference checks")
    invalid_author = client.post(
        f"/tickets/{ticket['id']}/comments",
        json={"content": "Invalid author", "user_id": 999},
    )
    assert_problem(invalid_author, 400)


def test_invalid_request_bodies_and_parameters_return_problem_details(
    client: TestClient,
) -> None:
    invalid_user = client.post(
        "/users",
        json={"name": "", "email": "not-an-email"},
    )
    assert_problem(invalid_user, 422)

    invalid_ticket = client.post(
        "/tickets",
        json={"title": "", "description": "missing owner"},
    )
    assert_problem(invalid_ticket, 422)

    empty_update = client.patch("/tickets/1", json={})
    assert_problem(empty_update, 422)

    invalid_pagination = client.get("/users", params={"page": 0, "page_size": 101})
    assert_problem(invalid_pagination, 422)


def test_deleting_ticket_removes_its_comments(
    client: TestClient,
    test_session_factory: sessionmaker[Session],
) -> None:
    user = create_user(client)
    ticket = create_ticket(client, user["id"], title="Cascade test")
    comment = client.post(
        f"/tickets/{ticket['id']}/comments",
        json={"content": "This comment should be deleted", "user_id": user["id"]},
    )
    assert comment.status_code == 201
    comment_id = comment.json()["id"]

    deleted = client.delete(f"/tickets/{ticket['id']}")
    assert deleted.status_code == 204

    with test_session_factory() as session:
        assert session.scalar(select(Comment).where(Comment.id == comment_id)) is None
