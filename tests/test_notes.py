from sqlalchemy import select
from app.models.note import Note

def test_create_note(client):
    response = client.post(
        "/auth/register",
        json={
            "email": "testuser@example.com",
            "name": "Test User",
            "password": "TestPassword123!"
        },
    )
    assert response.status_code == 201

    login_response = client.post(
        "/auth/login",
        data={
            "username": "testuser@example.com",
            "password": "TestPassword123!",
        },
    )
    assert login_response.status_code == 200

    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    note_response = client.post(
        "/notes",
        json={
            "title": "Automated Test Note",
            "content": "Testing note creation",
            "is_pinned": False,
        },
        headers=headers,
    )

    assert note_response.status_code == 201
    assert note_response.json()["title"] == "Automated Test Note"




def test_soft_delete_and_restore_note(client):
    client.post(
        "/auth/register",
        json={
            "email": "lifecycle@example.com",
            "name": "Lifecycle User",
            "password": "TestPassword123!",
        },
    )

    login = client.post(
        "/auth/login",
        data={
            "username": "lifecycle@example.com",
            "password": "TestPassword123!",
        },
    )
    assert login.status_code == 200

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    created = client.post(
        "/notes",
        json={
            "title": "Lifecycle Test",
            "content": "Testing soft delete and restore",
            "is_pinned": False,
        },
        headers=headers,
    )
    assert created.status_code == 201
    note_id = created.json()["id"]

    deleted = client.delete(f"/notes/{note_id}", headers=headers)
    assert deleted.status_code == 204

    # Deleted notes should not be accessible through the normal GET endpoint
    get_deleted = client.get(
            f"/notes/{note_id}",
            headers=headers,
    )
    assert get_deleted.status_code == 404

    active_notes = client.get("/notes", headers=headers)
    assert all(note["id"] != note_id for note in active_notes.json())

    trash = client.get("/notes/trash", headers=headers)
    assert any(note["id"] == note_id for note in trash.json())

    restored = client.post(
        f"/notes/{note_id}/restore",
        headers=headers,
    )
    assert restored.status_code == 200

    active_notes = client.get("/notes", headers=headers)
    assert any(note["id"] == note_id for note in active_notes.json())



def test_restore_active_note_returns_409(client):
    client.post(
        "/auth/register",
        json={
            "email": "conflict@example.com",
            "name": "Conflict User",
            "password": "TestPassword123!",
        },
    )

    login = client.post(
        "/auth/login",
        data={
            "username": "conflict@example.com",
            "password": "TestPassword123!",
        },
    )
    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    created = client.post(
        "/notes",
        json={
            "title": "Active Note",
            "content": "Testing conflict",
            "is_pinned": False,
        },
        headers=headers,
    )
    note_id = created.json()["id"]

    response = client.post(
        f"/notes/{note_id}/restore",
        headers=headers,
    )

    assert response.status_code == 409



def test_permanent_delete_trashed_note(client, db_session):
    client.post(
        "/auth/register",
        json={
            "email": "permanent@example.com",
            "name": "Permanent User",
            "password": "TestPassword123!",
        },
    )

    login = client.post(
        "/auth/login",
        data={
            "username": "permanent@example.com",
            "password": "TestPassword123!",
        },
    )
    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    created = client.post(
        "/notes",
        json={
            "title": "Permanent Delete Test",
            "content": "This will be permanently deleted",
            "is_pinned": False,
        },
        headers=headers,
    )
    note_id = created.json()["id"]

    client.delete(f"/notes/{note_id}", headers=headers)

    response = client.delete(
        f"/notes/{note_id}/permanent",
        headers=headers,
    )
    assert response.status_code == 204

    trash = client.get("/notes/trash", headers=headers)
    assert all(note["id"] != note_id for note in trash.json())

    deleted_note = db_session.scalar(
        select(Note).where(Note.id == note_id)
    )

    assert deleted_note is None


def test_delete_already_trashed_note_returns_404(client):
    client.post(
        "/auth/register",
        json={
            "email": "repeated@example.com",
            "name": "Repeated Delete User",
            "password": "TestPassword123!",
        },
    )

    login = client.post(
        "/auth/login",
        data={
            "username": "repeated@example.com",
            "password": "TestPassword123!",
        },
    )
    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    created = client.post(
        "/notes",
        json={
            "title": "Repeated Delete Test",
            "content": "Testing repeated deletion",
            "is_pinned": False,
        },
        headers=headers,
    )
    note_id = created.json()["id"]

    first_delete = client.delete(f"/notes/{note_id}", headers=headers)
    assert first_delete.status_code == 204

    second_delete = client.delete(f"/notes/{note_id}", headers=headers)
    assert second_delete.status_code == 404



def test_user_cannot_access_another_users_trashed_note(client):
    # Register User A
    client.post(
        "/auth/register",
        json={
            "email": "usera@example.com",
            "name": "User A",
            "password": "TestPassword123!",
        },
    )

    login_a = client.post(
        "/auth/login",
        data={
            "username": "usera@example.com",
            "password": "TestPassword123!",
        },
    )
    headers_a = {
        "Authorization": f"Bearer {login_a.json()['access_token']}"
    }

    # User A creates and trashes a note
    created = client.post(
        "/notes",
        json={
            "title": "User A Private Note",
            "content": "Only User A should access this",
            "is_pinned": False,
        },
        headers=headers_a,
    )
    note_id = created.json()["id"]

    client.delete(f"/notes/{note_id}", headers=headers_a)

    # Register and log in User B
    client.post(
        "/auth/register",
        json={
            "email": "userb@example.com",
            "name": "User B",
            "password": "TestPassword123!",
        },
    )

    login_b = client.post(
        "/auth/login",
        data={
            "username": "userb@example.com",
            "password": "TestPassword123!",
        },
    )
    headers_b = {
        "Authorization": f"Bearer {login_b.json()['access_token']}"
    }

    # User B should not see User A's trashed note
    trash = client.get("/notes/trash", headers=headers_b)
    assert all(note["id"] != note_id for note in trash.json())

    # User B cannot restore User A's note
    restore = client.post(
        f"/notes/{note_id}/restore",
        headers=headers_b,
    )
    assert restore.status_code == 404

    # User B cannot permanently delete User A's note
    permanent_delete = client.delete(
        f"/notes/{note_id}/permanent",
        headers=headers_b,
    )
    assert permanent_delete.status_code == 404



def test_permanent_delete_active_note_returns_409(client):
    client.post(
        "/auth/register",
        json={
            "email": "activecheck@example.com",
            "name": "Active Check",
            "password": "TestPassword123!",
        },
    )

    login = client.post(
        "/auth/login",
        data={
            "username": "activecheck@example.com",
            "password": "TestPassword123!",
        },
    )
    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    created = client.post(
        "/notes",
        json={
            "title": "Active Note",
            "content": "Should not be permanently deleted",
            "is_pinned": False,
        },
        headers=headers,
    )
    note_id = created.json()["id"]

    response = client.delete(
        f"/notes/{note_id}/permanent",
        headers=headers,
    )

    assert response.status_code == 409
