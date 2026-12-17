from __future__ import annotations

from datetime import date, timedelta

from fastapi.testclient import TestClient

from tests.test_phase3_planner_progress import _register_and_onboard_student


def test_manual_study_task_crud_overlap_and_isolation(client: TestClient) -> None:
    headers_a, ctx_a = _register_and_onboard_student(
        client, email="timetable.a@example.com", full_name="Ayesha Tariq"
    )
    headers_b, _ = _register_and_onboard_student(
        client, email="timetable.b@example.com", full_name="Usman Ali"
    )

    math_subj = next(s for s in ctx_a["subjects"] if s["name"] == "Mathematics")
    target_day = (date.today() + timedelta(days=1)).isoformat()

    # 1. Create a manual study task (auto-creates an active custom plan if none exists)
    create_resp = client.post(
        "/api/v1/study-tasks",
        headers=headers_a,
        json={
            "subject_id": math_subj["id"],
            "task_title": "Practice Quadratic Equations Exercise 1.1",
            "task_type": "practice",
            "scheduled_date": target_day,
            "start_time": "16:00:00",
            "end_time": "16:45:00",
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    created = create_resp.json()
    assert created["task_title"] == "Practice Quadratic Equations Exercise 1.1"
    assert created["estimated_duration_minutes"] == 45

    # 2. Overlapping slot on the same date is rejected cleanly
    overlap_resp = client.post(
        "/api/v1/study-tasks",
        headers=headers_a,
        json={
            "subject_id": math_subj["id"],
            "task_title": "Overlapping Revision",
            "task_type": "revision",
            "scheduled_date": target_day,
            "start_time": "16:15:00",
            "end_time": "17:00:00",
        },
    )
    assert overlap_resp.status_code == 409

    # 3. Student B cannot edit or delete Student A's study task
    other_patch = client.patch(
        f"/api/v1/study-tasks/{created['id']}",
        headers=headers_b,
        json={"task_title": "Hijacked Title"},
    )
    assert other_patch.status_code == 404

    other_delete = client.delete(
        f"/api/v1/study-tasks/{created['id']}",
        headers=headers_b,
    )
    assert other_delete.status_code == 404

    # 4. Student A edits and deletes their own task cleanly
    patch_resp = client.patch(
        f"/api/v1/study-tasks/{created['id']}",
        headers=headers_a,
        json={"task_title": "Revise Quadratic Formula & Discriminant"},
    )
    assert patch_resp.status_code == 200, patch_resp.text
    assert patch_resp.json()["task_title"] == "Revise Quadratic Formula & Discriminant"

    del_resp = client.delete(
        f"/api/v1/study-tasks/{created['id']}",
        headers=headers_a,
    )
    assert del_resp.status_code == 204

    active_plan = client.get("/api/v1/study-plans/active", headers=headers_a).json()
    assert active_plan is not None
    assert all(t["id"] != created["id"] for t in active_plan["tasks"])
