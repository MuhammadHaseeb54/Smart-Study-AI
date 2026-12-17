from datetime import date, timedelta

from fastapi.testclient import TestClient


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_academic_seed_data_retrieval(client: TestClient) -> None:
    boards = client.get("/api/v1/academics/boards")
    assert boards.status_code == 200
    board_names = {b["name"] for b in boards.json()}
    assert len(board_names) >= 9
    assert "BISE Lahore" in board_names
    assert "BISE Sahiwal" in board_names

    classes = client.get("/api/v1/academics/classes")
    assert classes.status_code == 200
    grades = [c["grade_number"] for c in classes.json()]
    assert grades == [8, 9, 10]

    sessions = client.get("/api/v1/academics/sessions")
    assert sessions.status_code == 200
    assert len(sessions.json()) >= 2

    class_9 = next(c for c in classes.json() if c["grade_number"] == 9)
    bise_lahore = next(b for b in boards.json() if b["code"] == "BISE_LHR")

    subjects = client.get(
        f"/api/v1/academics/subjects?class_id={class_9['id']}&board_id={bise_lahore['id']}"
    )
    assert subjects.status_code == 200
    subject_names = {s["name"] for s in subjects.json()}
    assert "Mathematics" in subject_names
    assert "Physics" in subject_names


def test_student_onboarding_subject_validation_and_profile_update(client: TestClient) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Usman Raza",
            "email": "usman@example.com",
            "password": "StrongPassword123",
        },
        headers={"X-Client-Type": "mobile"},
    )
    token = reg.json()["access_token"]
    client.cookies.clear()

    boards = client.get("/api/v1/academics/boards").json()
    classes = client.get("/api/v1/academics/classes").json()
    sessions = client.get("/api/v1/academics/sessions").json()

    bise_lahore = next(b for b in boards if b["code"] == "BISE_LHR")
    class_8 = next(c for c in classes if c["grade_number"] == 8)
    class_9 = next(c for c in classes if c["grade_number"] == 9)
    session = sessions[0]

    class_8_subjects = client.get(
        f"/api/v1/academics/subjects?class_id={class_8['id']}&board_id={bise_lahore['id']}"
    ).json()
    class_9_subjects = client.get(
        f"/api/v1/academics/subjects?class_id={class_9['id']}&board_id={bise_lahore['id']}"
    ).json()

    # Reject subject belonging to Class 8 when onboarding for Class 9
    invalid_resp = client.post(
        "/api/v1/students/onboarding",
        json={
            "board_id": bise_lahore["id"],
            "class_id": class_9["id"],
            "academic_session_id": session["id"],
            "medium": "english",
            "preferred_language": "roman_urdu",
            "subject_ids": [class_8_subjects[0]["id"]],
            "daily_study_minutes": 90,
            "target_marks": 510,
        },
        headers=_auth_header(token),
    )
    assert invalid_resp.status_code == 400
    assert "does not belong" in invalid_resp.json()["detail"]

    # Valid onboarding with duplicate subject IDs automatically deduplicated
    chosen_ids = [class_9_subjects[0]["id"], class_9_subjects[1]["id"], class_9_subjects[0]["id"]]
    future_exam = (date.today() + timedelta(days=45)).isoformat()
    ok_resp = client.post(
        "/api/v1/students/onboarding",
        json={
            "board_id": bise_lahore["id"],
            "class_id": class_9["id"],
            "academic_session_id": session["id"],
            "medium": "english",
            "preferred_language": "roman_urdu",
            "subject_ids": chosen_ids,
            "daily_study_minutes": 120,
            "target_marks": 520,
            "exam_date": future_exam,
        },
        headers=_auth_header(token),
    )
    assert ok_resp.status_code == 201
    profile = ok_resp.json()
    assert profile["onboarding_completed"] is True
    assert len(profile["subjects"]) == 2
    assert profile["board"]["name"] == "BISE Lahore"
    assert profile["academic_class"]["name"] == "Class 9"
    assert profile["preferred_language"] == "roman_urdu"

    # Dashboard returns greeting, countdown, subjects, and 100% profile completion
    dash = client.get("/api/v1/students/dashboard", headers=_auth_header(token))
    assert dash.status_code == 200
    dash_data = dash.json()
    assert dash_data["first_name"] == "Usman"
    assert dash_data["days_until_exam"] == 45
    assert dash_data["profile_completion_percentage"] == 100
    assert len(dash_data["subjects"]) == 2

    # Update profile (name, language, subjects)
    updated = client.put(
        "/api/v1/students/profile",
        json={
            "full_name": "Usman Raza Khan",
            "preferred_language": "urdu",
            "daily_study_minutes": 150,
            "subject_ids": [
                class_9_subjects[0]["id"],
                class_9_subjects[1]["id"],
                class_9_subjects[2]["id"],
            ],
        },
        headers=_auth_header(token),
    )
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Usman Raza Khan"
    assert updated.json()["preferred_language"] == "urdu"
    assert len(updated.json()["subjects"]) == 3

    # /students/subjects returns selected subjects
    subs = client.get("/api/v1/students/subjects", headers=_auth_header(token))
    assert subs.status_code == 200
    assert len(subs.json()) == 3
