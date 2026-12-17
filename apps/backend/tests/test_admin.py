from fastapi.testclient import TestClient


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_role_permissions_and_admin_crud(client: TestClient) -> None:
    # Register a student
    student_reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Ayesha Siddiqui",
            "email": "ayesha@example.com",
            "password": "StrongPassword123",
        },
        headers={"X-Client-Type": "mobile"},
    )
    student_token = student_reg.json()["access_token"]
    student_id = student_reg.json()["user"]["id"]
    client.cookies.clear()

    # Student MUST be forbidden from accessing admin endpoints
    for path in (
        "/api/v1/admin/stats",
        "/api/v1/admin/students",
        "/api/v1/admin/boards",
        "/api/v1/admin/classes",
        "/api/v1/admin/sessions",
        "/api/v1/admin/subjects",
    ):
        resp = client.get(path, headers=_auth_header(student_token))
        assert resp.status_code == 403

    # Log in as seeded admin
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@smartstudy.pk", "password": "AdminPass123!"},
        headers={"X-Client-Type": "mobile"},
    )
    assert admin_login.status_code == 200
    admin_token = admin_login.json()["access_token"]
    assert admin_login.json()["user"]["role"] == "admin"
    client.cookies.clear()

    # Admin MUST be forbidden from student-only dashboard/profile routes
    student_dash = client.get("/api/v1/students/dashboard", headers=_auth_header(admin_token))
    assert student_dash.status_code == 403

    # Admin platform stats & student list
    stats = client.get("/api/v1/admin/stats", headers=_auth_header(admin_token))
    assert stats.status_code == 200
    assert stats.json()["total_students"] == 1
    assert stats.json()["total_boards"] == 9
    assert stats.json()["total_classes"] == 3

    students = client.get("/api/v1/admin/students", headers=_auth_header(admin_token))
    assert students.status_code == 200
    assert len(students.json()) == 1
    assert students.json()[0]["email"] == "ayesha@example.com"

    # Admin Board CRUD
    board_create = client.post(
        "/api/v1/admin/boards",
        json={"name": "Federal Board (FBISE)", "code": "FBISE", "authority_type": "Federal"},
        headers=_auth_header(admin_token),
    )
    assert board_create.status_code == 201
    board_id = board_create.json()["id"]

    board_update = client.put(
        f"/api/v1/admin/boards/{board_id}",
        json={"is_active": False},
        headers=_auth_header(admin_token),
    )
    assert board_update.status_code == 200
    assert board_update.json()["is_active"] is False

    # Admin Class CRUD
    class_create = client.post(
        "/api/v1/admin/classes",
        json={"name": "Class 11", "grade_number": 11, "is_active": True},
        headers=_auth_header(admin_token),
    )
    assert class_create.status_code == 201
    class_id = class_create.json()["id"]

    # Admin Subject CRUD (board-specific subject validation!)
    subj_create = client.post(
        "/api/v1/admin/subjects",
        json={
            "class_id": class_id,
            "board_id": board_id,
            "name": "Civics",
            "code": "CIV-11",
            "is_active": True,
        },
        headers=_auth_header(admin_token),
    )
    assert subj_create.status_code == 201
    subj_id = subj_create.json()["id"]

    # Admin Session CRUD
    sess_create = client.post(
        "/api/v1/admin/sessions",
        json={
            "name": "2027-2028",
            "start_date": "2027-04-01",
            "end_date": "2028-03-31",
            "is_active": True,
        },
        headers=_auth_header(admin_token),
    )
    assert sess_create.status_code == 201
    sess_id = sess_create.json()["id"]

    # Admin deactivate & reactivate student
    deact = client.patch(
        f"/api/v1/admin/students/{student_id}/status",
        json={"is_active": False},
        headers=_auth_header(admin_token),
    )
    assert deact.status_code == 200
    assert deact.json()["is_active"] is False

    # Clean up CRUD entities
    assert client.delete(f"/api/v1/admin/subjects/{subj_id}", headers=_auth_header(admin_token)).status_code == 200
    assert client.delete(f"/api/v1/admin/classes/{class_id}", headers=_auth_header(admin_token)).status_code == 200
    assert client.delete(f"/api/v1/admin/boards/{board_id}", headers=_auth_header(admin_token)).status_code == 200
    assert client.delete(f"/api/v1/admin/sessions/{sess_id}", headers=_auth_header(admin_token)).status_code == 200
