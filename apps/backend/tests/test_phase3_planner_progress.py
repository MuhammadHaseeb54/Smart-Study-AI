from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
import uuid
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.content import Book, Chapter, ContentLanguage, ContentStatus, CopyrightStatus
from app.models.planner import (
    ChapterProgressStatus,
    RevisionFrequency,
    StudyPlanStatus,
    StudySession,
    StudySessionStatus,
    StudyTaskStatus,
    StudyTaskType,
)
from app.models.student import StudentProfile
from app.models.user import User
from app.services.planner_engine import (
    ChapterEngineInput,
    PreservedTaskBlock,
    SubjectEngineInput,
    compute_revision_dates,
    compute_subject_priorities,
    generate_schedule,
    intervals_overlap,
)


def _register_and_onboard_student(
    client: TestClient,
    *,
    email: str,
    full_name: str = "Haseeb Ahmad",
    subject_names: tuple[str, ...] = ("Mathematics", "Physics", "Chemistry", "Biology"),
    exam_date: date | None = None,
) -> tuple[dict[str, str], dict]:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": "StrongPassword123!",
        },
    )
    assert reg.status_code == 201, reg.text
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    boards = client.get("/api/v1/academics/boards").json()
    lahore = next(b for b in boards if b["code"] == "BISE_LHR")
    classes = client.get("/api/v1/academics/classes").json()
    class_9 = next(c for c in classes if c["grade_number"] == 9)
    sessions = client.get("/api/v1/academics/sessions").json()
    subjects = client.get(f"/api/v1/academics/subjects?class_id={class_9['id']}").json()

    selected_subjects = [s for s in subjects if s["name"] in subject_names]
    assert len(selected_subjects) >= 2

    onboard = client.post(
        "/api/v1/students/onboarding",
        headers=headers,
        json={
            "board_id": lahore["id"],
            "class_id": class_9["id"],
            "academic_session_id": sessions[0]["id"] if sessions else None,
            "medium": "english",
            "preferred_language": "roman_urdu",
            "subject_ids": [s["id"] for s in selected_subjects],
            "target_marks": 500,
            "daily_study_minutes": 180,
            "exam_date": (exam_date or (date.today() + timedelta(days=45))).isoformat(),
        },
    )
    assert onboard.status_code in (200, 201), onboard.text
    return headers, {
        "board": lahore,
        "academic_class": class_9,
        "session": sessions[0] if sessions else None,
        "subjects": selected_subjects,
        "profile": onboard.json(),
    }


def _seed_book_with_chapters(
    db: Session,
    *,
    uploader_id: uuid.UUID,
    board_id: uuid.UUID,
    class_id: uuid.UUID,
    subject_id: uuid.UUID,
    academic_session_id: uuid.UUID | None,
    title: str,
    status_val: ContentStatus = ContentStatus.PUBLISHED,
    language: ContentLanguage = ContentLanguage.ENGLISH,
    chapters_spec: list[tuple[str, str, int, int]] | None = None,
) -> tuple[Book, list[Chapter]]:
    book = Book(
        title=title,
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
        academic_session_id=academic_session_id,
        language=language,
        file_key=f"books/{uuid.uuid4().hex}.pdf",
        original_filename=f"{uuid.uuid4().hex}.pdf",
        file_size=102400,
        mime_type="application/pdf",
        copyright_status=CopyrightStatus.OFFICIAL_OPEN,
        status=status_val,
        uploaded_by=uploader_id,
        published_by=uploader_id if status_val == ContentStatus.PUBLISHED else None,
        published_at=datetime.now(timezone.utc) if status_val == ContentStatus.PUBLISHED else None,
    )
    db.add(book)
    db.flush()

    spec = chapters_spec or [
        ("1", "Matrices and Determinants", 1, 18),
        ("2", "Real and Complex Numbers", 19, 36),
        ("3", "Logarithms", 37, 54),
    ]
    created_chapters: list[Chapter] = []
    for idx, (num, ch_title, sp, ep) in enumerate(spec, start=1):
        ch = Chapter(
            book_id=book.id,
            chapter_number=num,
            title=ch_title,
            start_page=sp,
            end_page=ep,
            display_order=idx,
            is_active=True,
        )
        db.add(ch)
        created_chapters.append(ch)
    db.commit()
    return book, created_chapters


# =============================================================================
# 1. Pure Rule-Based Engine Unit Tests
# =============================================================================
def test_rule_based_engine_priority_schedule_no_overlaps_and_feasibility() -> None:
    math_id = uuid.uuid4()
    phys_id = uuid.uuid4()
    chem_id = uuid.uuid4()
    book_id = uuid.uuid4()

    subjects = [
        SubjectEngineInput(
            subject_id=math_id,
            subject_name="Mathematics",
            priority_level=3,
            self_estimated_difficulty=5,
            total_chapters=4,
            completed_chapters=0,
            total_study_minutes=0,
            chapters=[
                ChapterEngineInput(
                    chapter_id=uuid.uuid4(),
                    chapter_number=str(i),
                    chapter_title=f"Math Chapter {i}",
                    book_id=book_id,
                    start_page=1,
                    end_page=20,
                    status=ChapterProgressStatus.NOT_STARTED,
                    total_study_minutes=0,
                    estimated_minutes_override=None,
                    display_order=i,
                )
                for i in range(1, 5)
            ],
        ),
        SubjectEngineInput(
            subject_id=phys_id,
            subject_name="Physics",
            priority_level=2,
            self_estimated_difficulty=4,
            total_chapters=2,
            completed_chapters=1,
            total_study_minutes=60,
            chapters=[
                ChapterEngineInput(
                    chapter_id=uuid.uuid4(),
                    chapter_number="1",
                    chapter_title="Physical Quantities",
                    book_id=book_id,
                    start_page=1,
                    end_page=12,
                    status=ChapterProgressStatus.COMPLETED,
                    total_study_minutes=60,
                    estimated_minutes_override=None,
                    display_order=1,
                ),
                ChapterEngineInput(
                    chapter_id=uuid.uuid4(),
                    chapter_number="2",
                    chapter_title="Kinematics",
                    book_id=book_id,
                    start_page=13,
                    end_page=28,
                    status=ChapterProgressStatus.NOT_STARTED,
                    total_study_minutes=0,
                    estimated_minutes_override=None,
                    display_order=2,
                ),
            ],
        ),
        # Subject with NO chapters yet (graceful fallback)
        SubjectEngineInput(
            subject_id=chem_id,
            subject_name="Chemistry",
            priority_level=1,
            self_estimated_difficulty=2,
            total_chapters=0,
            completed_chapters=0,
            total_study_minutes=0,
            chapters=[],
        ),
    ]

    priorities = compute_subject_priorities(subjects, days_until_exam=10)
    assert priorities[0].subject_name == "Mathematics"
    assert priorities[0].is_initial_estimate is True
    assert "Initial estimate" in priorities[0].explanation
    assert priorities[0].priority_score > priorities[1].priority_score > priorities[2].priority_score

    # Start on a Monday (2026-05-04) and study Mon-Sat only (skip Sunday 2026-05-10)
    monday = date(2026, 5, 4)
    sunday = date(2026, 5, 10)
    preserved = [
        PreservedTaskBlock(
            scheduled_date=monday,
            start_time=time(16, 0),
            end_time=time(16, 45),
            duration_minutes=45,
            task_type=StudyTaskType.LEARNING,
            chapter_id=None,
        )
    ]

    result = generate_schedule(
        start_date=monday,
        end_date=sunday,
        study_days=["mon", "tue", "wed", "thu", "fri", "sat"],
        preferred_start_time=time(16, 0),
        preferred_end_time=time(21, 0),
        daily_target_minutes=180,
        preferred_session_minutes=45,
        break_duration_minutes=10,
        subjects=subjects,
        exam_date=monday + timedelta(days=2),  # Tight exam date -> triggers feasibility warning
        preserved_tasks=preserved,
        today_date=monday,
    )

    assert len(result.tasks) > 0
    assert result.feasibility_warning is not None
    # No Sunday tasks scheduled
    assert all(t.scheduled_date != sunday for t in result.tasks)

    # Check ZERO overlaps within every day (including against preserved block)
    by_day: dict[date, list[tuple[time, time]]] = {monday: [(time(16, 0), time(16, 45))]}
    for task in result.tasks:
        assert task.start_time >= time(16, 0)
        assert task.end_time <= time(21, 0)
        slots = by_day.setdefault(task.scheduled_date, [])
        for existing_s, existing_e in slots:
            assert not intervals_overlap(task.start_time, task.end_time, existing_s, existing_e)
        slots.append((task.start_time, task.end_time))

    # Revision dates helper check
    rev_dates = compute_revision_dates(monday, RevisionFrequency.SPACED_1_3_7)
    assert rev_dates == [monday + timedelta(days=1), monday + timedelta(days=3), monday + timedelta(days=7)]


# =============================================================================
# 2. Study Preferences, Validation & Plan Generation API Tests
# =============================================================================
def test_study_preferences_validation_and_plan_lifecycle(
    client: TestClient, db_session: Session
) -> None:
    headers, ctx = _register_and_onboard_student(client, email="planner1@smartstudy.pk")
    admin = db_session.query(User).filter(User.email == "admin@smartstudy.pk").first()
    assert admin is not None

    math_subj = next(s for s in ctx["subjects"] if s["name"] == "Mathematics")
    phys_subj = next(s for s in ctx["subjects"] if s["name"] == "Physics")

    _seed_book_with_chapters(
        db_session,
        uploader_id=admin.id,
        board_id=uuid.UUID(ctx["board"]["id"]),
        class_id=uuid.UUID(ctx["academic_class"]["id"]),
        subject_id=uuid.UUID(math_subj["id"]),
        academic_session_id=uuid.UUID(ctx["session"]["id"]) if ctx["session"] else None,
        title="Mathematics Class 9 PTB",
    )

    # Auto-created defaults
    pref_get = client.get("/api/v1/study-preferences", headers=headers)
    assert pref_get.status_code == 200
    assert pref_get.json()["timezone"] == "Asia/Karachi"

    # Invalid window (end <= start) rejected
    bad_window = client.put(
        "/api/v1/study-preferences",
        headers=headers,
        json={
            "daily_target_minutes": 120,
            "preferred_start_time": "20:00:00",
            "preferred_end_time": "18:00:00",
            "preferred_session_minutes": 45,
            "break_duration_minutes": 10,
            "study_days": ["mon", "tue"],
            "revision_frequency": "spaced_1_3_7",
            "priority_subjects": [],
        },
    )
    assert bad_window.status_code == 422

    # Daily target exceeding study window rejected
    bad_target = client.put(
        "/api/v1/study-preferences",
        headers=headers,
        json={
            "daily_target_minutes": 240,
            "preferred_start_time": "16:00:00",
            "preferred_end_time": "18:00:00",
            "preferred_session_minutes": 45,
            "break_duration_minutes": 10,
            "study_days": ["mon", "tue"],
            "revision_frequency": "spaced_1_3_7",
            "priority_subjects": [],
        },
    )
    assert bad_target.status_code == 422

    # Unselected subject in priority_subjects rejected
    bad_subj = client.put(
        "/api/v1/study-preferences",
        headers=headers,
        json={
            "daily_target_minutes": 120,
            "preferred_start_time": "16:00:00",
            "preferred_end_time": "21:00:00",
            "preferred_session_minutes": 45,
            "break_duration_minutes": 10,
            "study_days": ["mon", "tue", "wed", "thu", "fri", "sat"],
            "revision_frequency": "spaced_1_3_7",
            "priority_subjects": [
                {
                    "subject_id": str(uuid.uuid4()),
                    "priority_level": 3,
                    "self_estimated_difficulty": 5,
                }
            ],
        },
    )
    assert bad_subj.status_code == 400

    # Valid update
    exam_target = date.today() + timedelta(days=30)
    pref_put = client.put(
        "/api/v1/study-preferences",
        headers=headers,
        json={
            "daily_target_minutes": 180,
            "preferred_start_time": "16:00:00",
            "preferred_end_time": "21:00:00",
            "preferred_session_minutes": 45,
            "break_duration_minutes": 10,
            "study_days": ["mon", "tue", "wed", "thu", "fri", "sat", "sun"],
            "revision_frequency": "spaced_1_3_7",
            "timezone": "Asia/Karachi",
            "exam_date": exam_target.isoformat(),
            "min_streak_minutes": 15,
            "notifications_enabled": True,
            "priority_subjects": [
                {
                    "subject_id": math_subj["id"],
                    "priority_level": 3,
                    "self_estimated_difficulty": 5,
                },
                {
                    "subject_id": phys_subj["id"],
                    "priority_level": 2,
                    "self_estimated_difficulty": 4,
                },
            ],
        },
    )
    assert pref_put.status_code == 200, pref_put.text
    assert len(pref_put.json()["priority_subjects"]) == 2

    # Generate active 7-day plan
    gen = client.post("/api/v1/study-plans/generate", headers=headers, json={"days_count": 7})
    assert gen.status_code == 201, gen.text
    plan = gen.json()
    assert plan["status"] == StudyPlanStatus.ACTIVE.value
    assert len(plan["tasks"]) > 0
    assert plan["priority_breakdown"][0]["subject_name"] == "Mathematics"

    # Pause & Resume plan
    paused = client.post(f"/api/v1/study-plans/{plan['id']}/pause", headers=headers)
    assert paused.status_code == 200
    assert paused.json()["status"] == StudyPlanStatus.PAUSED.value

    resumed = client.post(f"/api/v1/study-plans/{plan['id']}/resume", headers=headers)
    assert resumed.status_code == 200
    assert resumed.json()["status"] == StudyPlanStatus.ACTIVE.value

    # Complete first task on today, then regenerate today -> completed task MUST remain preserved
    today_tasks = client.get("/api/v1/study-tasks/today", headers=headers).json()
    assert len(today_tasks) >= 2
    first_task = today_tasks[0]
    second_task = today_tasks[1]

    # Rescheduling second_task onto first_task's exact slot -> 409 Conflict
    overlap_res = client.post(
        f"/api/v1/study-tasks/{second_task['id']}/reschedule",
        headers=headers,
        json={
            "scheduled_date": first_task["scheduled_date"],
            "start_time": first_task["start_time"],
            "end_time": first_task["end_time"],
        },
    )
    assert overlap_res.status_code == 409

    # Complete first task
    comp = client.post(
        f"/api/v1/study-tasks/{first_task['id']}/complete",
        headers=headers,
        json={"actual_duration_minutes": 45},
    )
    assert comp.status_code == 200
    assert comp.json()["status"] == StudyTaskStatus.COMPLETED.value

    # Regenerate today -> completed task preserved and no overlaps
    regen = client.post(
        f"/api/v1/study-plans/{plan['id']}/regenerate-day",
        headers=headers,
        json={"target_date": first_task["scheduled_date"]},
    )
    assert regen.status_code == 200
    regen_today = [
        t for t in regen.json()["tasks"] if t["scheduled_date"] == first_task["scheduled_date"]
    ]
    assert any(
        t["id"] == first_task["id"] and t["status"] == StudyTaskStatus.COMPLETED.value
        for t in regen_today
    )

    # Generating a brand-new plan archives old plan (preserving history)
    gen2 = client.post("/api/v1/study-plans/generate", headers=headers, json={"days_count": 5})
    assert gen2.status_code == 201
    all_plans = client.get("/api/v1/study-plans", headers=headers).json()
    assert len(all_plans) == 2
    assert any(p["id"] == plan["id"] and p["status"] == "archived" for p in all_plans)


# =============================================================================
# 3. Study Session Timer Integrity & Progress Isolation Tests
# =============================================================================
def test_study_session_timer_excludes_paused_time_and_does_not_autocomplete_chapter(
    client: TestClient, db_session: Session
) -> None:
    headers, ctx = _register_and_onboard_student(client, email="timer@smartstudy.pk")
    admin = db_session.query(User).filter(User.email == "admin@smartstudy.pk").first()
    assert admin is not None
    math_subj = next(s for s in ctx["subjects"] if s["name"] == "Mathematics")

    _, chapters = _seed_book_with_chapters(
        db_session,
        uploader_id=admin.id,
        board_id=uuid.UUID(ctx["board"]["id"]),
        class_id=uuid.UUID(ctx["academic_class"]["id"]),
        subject_id=uuid.UUID(math_subj["id"]),
        academic_session_id=uuid.UUID(ctx["session"]["id"]) if ctx["session"] else None,
        title="Math 9 PTB",
    )
    ch1 = chapters[0]

    # Start session
    start_res = client.post(
        "/api/v1/study-sessions/start",
        headers=headers,
        json={"subject_id": math_subj["id"], "chapter_id": str(ch1.id)},
    )
    assert start_res.status_code == 201, start_res.text
    sess_id = start_res.json()["id"]

    # Starting a second active session MUST fail with 409
    dup_res = client.post(
        "/api/v1/study-sessions/start",
        headers=headers,
        json={"subject_id": math_subj["id"]},
    )
    assert dup_res.status_code == 409

    # Backdate last_resumed_at by 20 minutes (keeping started_at inside today's Asia/Karachi date
    # even when the test runs right after midnight PKT) to deterministically test active time.
    db_sess = db_session.get(StudySession, uuid.UUID(sess_id))
    assert db_sess is not None
    now_utc = datetime.now(timezone.utc)
    twenty_mins_ago = now_utc - timedelta(minutes=20)
    pkt_midnight_utc = (
        now_utc.astimezone(ZoneInfo("Asia/Karachi"))
        .replace(hour=0, minute=0, second=5, microsecond=0)
        .astimezone(timezone.utc)
    )
    db_sess.started_at = max(twenty_mins_ago, pkt_midnight_utc)
    db_sess.last_resumed_at = twenty_mins_ago
    db_session.commit()

    # Pause -> active time ~1200s captured
    pause_res = client.post(f"/api/v1/study-sessions/{sess_id}/pause", headers=headers)
    assert pause_res.status_code == 200
    assert pause_res.json()["status"] == StudySessionStatus.PAUSED.value
    paused_elapsed = pause_res.json()["elapsed_active_seconds"]
    assert 1190 <= paused_elapsed <= 1215

    # Simulate being paused for 2 hours (backdate paused_at) -> MUST NOT add to active seconds
    db_sess = db_session.get(StudySession, uuid.UUID(sess_id))
    assert db_sess is not None
    db_sess.paused_at = datetime.now(timezone.utc) - timedelta(hours=2)
    db_session.commit()

    # Resume and backdate last_resumed_at by 10 minutes
    resume_res = client.post(f"/api/v1/study-sessions/{sess_id}/resume", headers=headers)
    assert resume_res.status_code == 200
    db_sess = db_session.get(StudySession, uuid.UUID(sess_id))
    assert db_sess is not None
    db_sess.last_resumed_at = datetime.now(timezone.utc) - timedelta(minutes=10)
    db_session.commit()

    # Finish session -> total active time should be ~30 minutes (~1800s), NOT 2h30m!
    finish_res = client.post(
        f"/api/v1/study-sessions/{sess_id}/finish",
        headers=headers,
        json={"notes": "Completed exercise 1.1 and 1.2"},
    )
    assert finish_res.status_code == 200, finish_res.text
    finished = finish_res.json()
    assert finished["status"] == StudySessionStatus.COMPLETED.value
    assert 1785 <= finished["duration_seconds"] <= 1820

    # Daily goal updated with ~30 minutes
    goal = client.get("/api/v1/daily-goals/today", headers=headers).json()
    assert 29 <= goal["completed_minutes"] <= 31

    # Chapter progress moved to in_progress with ~30 study minutes, NEVER auto-completed!
    ch_prog_list = client.get(
        f"/api/v1/progress/chapters?subject_id={math_subj['id']}", headers=headers
    ).json()
    ch1_prog = next(item for item in ch_prog_list if item["chapter_id"] == str(ch1.id))
    assert ch1_prog["status"] == ChapterProgressStatus.IN_PROGRESS.value
    assert ch1_prog["completed_manually"] is False
    assert 29 <= ch1_prog["total_study_minutes"] <= 31


# =============================================================================
# 4. Canonical Textbook Progress & Revision Triggering (No Double-Counting)
# =============================================================================
def test_canonical_textbook_progress_and_manual_completion_revisions(
    client: TestClient, db_session: Session
) -> None:
    headers, ctx = _register_and_onboard_student(client, email="progress@smartstudy.pk")
    admin = db_session.query(User).filter(User.email == "admin@smartstudy.pk").first()
    assert admin is not None
    math_subj = next(s for s in ctx["subjects"] if s["name"] == "Mathematics")
    board_id = uuid.UUID(ctx["board"]["id"])
    class_id = uuid.UUID(ctx["academic_class"]["id"])
    session_id = uuid.UUID(ctx["session"]["id"]) if ctx["session"] else None

    # Seed canonical English published book (3 chapters)
    canonical_book, canonical_chapters = _seed_book_with_chapters(
        db_session,
        uploader_id=admin.id,
        board_id=board_id,
        class_id=class_id,
        subject_id=uuid.UUID(math_subj["id"]),
        academic_session_id=session_id,
        title="Math 9 Canonical Edition",
        language=ContentLanguage.ENGLISH,
    )
    # Seed a SECOND published edition in Urdu (should NOT be double-counted!)
    _seed_book_with_chapters(
        db_session,
        uploader_id=admin.id,
        board_id=board_id,
        class_id=class_id,
        subject_id=uuid.UUID(math_subj["id"]),
        academic_session_id=session_id,
        title="Math 9 Urdu Edition",
        language=ContentLanguage.URDU,
        chapters_spec=[("1", "U1", 1, 10), ("2", "U2", 11, 20)],
    )
    # Seed a DRAFT book (should NEVER be counted!)
    _seed_book_with_chapters(
        db_session,
        uploader_id=admin.id,
        board_id=board_id,
        class_id=class_id,
        subject_id=uuid.UUID(math_subj["id"]),
        academic_session_id=session_id,
        title="Math 9 Draft Edition",
        status_val=ContentStatus.DRAFT,
    )

    subj_prog = client.get("/api/v1/progress/subjects", headers=headers).json()
    math_prog = next(s for s in subj_prog if s["subject_id"] == math_subj["id"])
    assert math_prog["canonical_book_id"] == str(canonical_book.id)
    assert math_prog["total_chapters"] == 3  # NOT 8!

    # Generate active plan first so chapter completion schedules spaced revision tasks
    plan_res = client.post("/api/v1/study-plans/generate", headers=headers, json={"days_count": 7})
    assert plan_res.status_code == 201

    # Manually complete chapter 1
    comp = client.post(
        f"/api/v1/progress/chapters/{canonical_chapters[0].id}/complete",
        headers=headers,
        json={"schedule_revisions": True},
    )
    assert comp.status_code == 200
    assert comp.json()["status"] == ChapterProgressStatus.COMPLETED.value
    assert comp.json()["completed_manually"] is True

    # Calling complete a second time MUST NOT create duplicate revision tasks
    comp2 = client.post(
        f"/api/v1/progress/chapters/{canonical_chapters[0].id}/complete",
        headers=headers,
        json={"schedule_revisions": True},
    )
    assert comp2.status_code == 200

    active_plan = client.get("/api/v1/study-plans/active", headers=headers).json()
    revisions = [
        t
        for t in active_plan["tasks"]
        if t["task_type"] == StudyTaskType.REVISION.value
        and t["chapter_id"] == str(canonical_chapters[0].id)
    ]
    assert len(revisions) == 3  # Spaced +1, +3, +7 days — no duplicates!

    # Subject progress reflects 1/3 completed (33.3%)
    subj_prog_after = client.get("/api/v1/progress/subjects", headers=headers).json()
    math_after = next(s for s in subj_prog_after if s["subject_id"] == math_subj["id"])
    assert math_after["completed_chapters"] == 1
    assert abs(math_after["completion_percentage"] - 33.3) < 0.2


# =============================================================================
# 5. Streaks, Analytics, Notifications & Cross-Student Security Isolation
# =============================================================================
def test_streaks_analytics_notifications_and_security_isolation(
    client: TestClient, db_session: Session
) -> None:
    headers_a, ctx_a = _register_and_onboard_student(client, email="student_a@smartstudy.pk")
    headers_b, _ = _register_and_onboard_student(client, email="student_b@smartstudy.pk")

    # Seed 3 consecutive qualifying finished sessions for Student A (today, yesterday, 2 days ago)
    profile_a = (
        db_session.query(StudentProfile)
        .filter(StudentProfile.id == uuid.UUID(ctx_a["profile"]["id"]))
        .first()
    )
    assert profile_a is not None
    math_id = uuid.UUID(ctx_a["subjects"][0]["id"])
    now_utc = datetime.now(timezone.utc)
    pkt_now = now_utc.astimezone(ZoneInfo("Asia/Karachi"))
    pkt_today_start_utc = pkt_now.replace(hour=0, minute=0, second=5, microsecond=0).astimezone(
        timezone.utc
    )
    for days_back in (0, 1, 2):
        if days_back == 0:
            # Anchor safely inside today's Asia/Karachi date even right after midnight PKT
            ts = max(now_utc - timedelta(minutes=40), pkt_today_start_utc)
            end_ts = min(ts + timedelta(minutes=30), now_utc)
        else:
            ts = (
                pkt_now.replace(hour=12, minute=0, second=0, microsecond=0)
                - timedelta(days=days_back)
            ).astimezone(timezone.utc)
            end_ts = ts + timedelta(minutes=30)
        db_session.add(
            StudySession(
                student_id=profile_a.id,
                subject_id=math_id,
                started_at=ts,
                ended_at=end_ts,
                accumulated_active_seconds=1800,
                duration_seconds=1800,
                status=StudySessionStatus.COMPLETED,
            )
        )
    # Also seed a future session -> MUST be ignored in streak calculation!
    future_ts = now_utc + timedelta(days=2)
    db_session.add(
        StudySession(
            student_id=profile_a.id,
            subject_id=math_id,
            started_at=future_ts,
            ended_at=future_ts + timedelta(minutes=30),
            accumulated_active_seconds=1800,
            duration_seconds=1800,
            status=StudySessionStatus.COMPLETED,
        )
    )
    db_session.commit()

    # Generate plan for Student A
    plan_a = client.post("/api/v1/study-plans/generate", headers=headers_a, json={"days_count": 7}).json()
    task_a_id = plan_a["tasks"][0]["id"]

    # Dashboard & Analytics checks
    dash = client.get("/api/v1/analytics/dashboard", headers=headers_a)
    assert dash.status_code == 200, dash.text
    dash_data = dash.json()
    assert dash_data["streak"]["current_streak"] == 3
    assert dash_data["streak"]["longest_streak"] == 3
    assert dash_data["streak"]["total_active_days"] == 3
    assert dash_data["streak"]["studied_today"] is True

    time_analytics = client.get("/api/v1/analytics/study-time", headers=headers_a).json()
    assert time_analytics["weekly_total_minutes"] == 90
    assert len(time_analytics["last_7_days"]) == 7

    subj_analytics = client.get("/api/v1/analytics/subjects", headers=headers_a).json()
    assert "not quiz or exam scores" in subj_analytics["methodology_note"]

    task_analytics = client.get("/api/v1/analytics/tasks", headers=headers_a).json()
    assert task_analytics["total_tasks"] == len(plan_a["tasks"])

    # Notifications deduplication & read/read-all
    notifs_1 = client.get("/api/v1/notifications", headers=headers_a).json()
    notifs_2 = client.get("/api/v1/notifications", headers=headers_a).json()
    assert len(notifs_1) == len(notifs_2)
    assert len(notifs_1) >= 1
    first_notif_id = notifs_1[0]["id"]

    read_one = client.post(f"/api/v1/notifications/{first_notif_id}/read", headers=headers_a)
    assert read_one.status_code == 200
    assert read_one.json()["read_at"] is not None

    read_all = client.post("/api/v1/notifications/read-all", headers=headers_a)
    assert read_all.status_code == 200
    unread_after = client.get("/api/v1/notifications?unread_only=true", headers=headers_a).json()
    assert len(unread_after) == 0

    # SECURITY: Unauthenticated -> 401 (clear TestClient cookie jar from earlier logins)
    client.cookies.clear()
    assert client.get("/api/v1/analytics/dashboard").status_code == 401
    assert client.get("/api/v1/study-plans/active").status_code == 401

    # SECURITY: Admin trying student-only planner endpoints -> 403
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@smartstudy.pk", "password": "AdminPass123!"},
    )
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
    assert client.get("/api/v1/analytics/dashboard", headers=admin_headers).status_code == 403

    # SECURITY: Student B cannot access/mutate Student A's plan, task, or notification -> 404
    assert client.get(f"/api/v1/study-plans/{plan_a['id']}", headers=headers_b).status_code == 404
    assert client.post(f"/api/v1/study-plans/{plan_a['id']}/pause", headers=headers_b).status_code == 404
    assert client.post(f"/api/v1/study-tasks/{task_a_id}/complete", headers=headers_b).status_code == 404
    assert client.post(f"/api/v1/notifications/{first_notif_id}/read", headers=headers_b).status_code == 404
