from __future__ import annotations

from datetime import timedelta
import json
import uuid

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import utc_now
from app.models.academic import AcademicClass, EducationBoard, Subject
from app.models.assessment import (
    DifficultyLevel,
    Question,
    QuestionLanguage,
    QuestionOption,
    QuestionSourceType,
    QuestionType,
    VerificationStatus,
)
from app.models.content import Book, Chapter, ContentLanguage, ContentStatus
from app.models.funzone import FunZoneGameSession
from app.models.gamification import (
    Flashcard,
    FlashcardDeck,
    FlashcardSourceType,
    FlashcardStatus,
    FlashcardVisibility,
    StudentFlashcardProgress,
)
from app.models.student import PreferredLanguage, StudentProfile, StudentSubject, StudyMedium
from app.models.user import User, UserRole
from app.services.funzone_engine_service import (
    answers_equivalent,
    evaluate_science_simulation,
    generate_word_hunt_grid,
    normalize_urdu_word,
)


def _register_and_onboard(
    client: TestClient,
    db: Session,
    *,
    email: str,
    full_name: str,
    medium: StudyMedium,
    preferred_language: PreferredLanguage,
) -> tuple[dict[str, str], StudentProfile, list[Subject]]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": full_name},
    )
    assert reg.status_code == 201, reg.text
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    boards = client.get("/api/v1/academics/boards").json()
    classes = client.get("/api/v1/academics/classes").json()
    sessions = client.get("/api/v1/academics/sessions").json()
    cls9 = next((c for c in classes if "9" in c["name"]), classes[0])
    subjects_res = client.get("/api/v1/academics/subjects", params={"class_id": cls9["id"]}).json()
    subject_ids = [s["id"] for s in subjects_res[:5]]

    onb = client.post(
        "/api/v1/students/onboarding",
        headers=headers,
        json={
            "board_id": boards[0]["id"],
            "class_id": cls9["id"],
            "academic_session_id": sessions[0]["id"],
            "daily_study_minutes": 90,
            "medium": medium.value,
            "preferred_language": preferred_language.value,
            "subject_ids": subject_ids,
        },
    )
    assert onb.status_code in (200, 201), onb.text

    user = db.scalar(select(User).where(User.email == email))
    assert user is not None
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    assert profile is not None
    sub_objs = list(
        db.scalars(select(Subject).where(Subject.class_id == profile.class_id)).all()
    )
    return headers, profile, sub_objs


def _create_admin_headers(client: TestClient, db: Session, email: str) -> tuple[dict[str, str], User]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "AdminPass123!", "full_name": "FunZone Admin"},
    )
    assert reg.status_code == 201, reg.text
    user = db.scalar(select(User).where(User.email == email))
    assert user is not None
    user.role = UserRole.ADMIN
    db.commit()
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "AdminPass123!"},
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, user


def test_funzone_catalogue_medium_separation_memory_ownership_duplicates_and_rewards(
    client: TestClient, db_session: Session
) -> None:
    """Covers #1 catalogue, #2 session creation, #3 ownership, #4-6 scoring, #7 hints, #9-12 completion/idempotency/rewards/history, #14 Urdu medium vs English UI."""
    # Urdu-medium student using English interface -> academic content MUST be Urdu!
    headers_ur, profile_ur, _ = _register_and_onboard(
        client,
        db_session,
        email="funzone_urdu@example.com",
        full_name="Ayesha Urdu",
        medium=StudyMedium.URDU,
        preferred_language=PreferredLanguage.ENGLISH,
    )
    headers_en, _, _ = _register_and_onboard(
        client,
        db_session,
        email="funzone_eng@example.com",
        full_name="Bilal English",
        medium=StudyMedium.ENGLISH,
        preferred_language=PreferredLanguage.URDU,
    )

    # 1. Catalogue & language separation check
    dash_ur = client.get("/api/v1/funzone/dashboard", headers=headers_ur)
    assert dash_ur.status_code == 200, dash_ur.text
    d_ur = dash_ur.json()
    assert len(d_ur["activities"]) == 8
    assert d_ur["student_medium"] == "urdu"
    assert d_ur["interface_language"] == "english"
    assert d_ur["content_language"] == "urdu"

    # English-medium student using Urdu UI -> academic content MUST stay English!
    dash_en = client.get("/api/v1/funzone/dashboard", headers=headers_en)
    assert dash_en.status_code == 200
    d_en = dash_en.json()
    assert d_en["student_medium"] == "english"
    assert d_en["interface_language"] == "urdu"
    assert d_en["content_language"] == "english"

    # 2. Start Memory Match in Urdu medium
    sess_res = client.post(
        "/api/v1/funzone/sessions",
        headers=headers_ur,
        json={"activity_slug": "memory_match", "difficulty": "easy"},
    )
    assert sess_res.status_code == 201, sess_res.text
    sess = sess_res.json()
    sess_id = sess["session_id"]
    assert sess["content_language"] == "urdu"
    cards = sess["game_state"]["cards"]
    assert len(cards) == 8  # 4 pairs on easy
    # Server MUST NOT leak pair_id to client
    assert "pair_id" not in cards[0]

    # 3. Student isolation / ownership enforcement
    other_get = client.get(f"/api/v1/funzone/sessions/{sess_id}", headers=headers_en)
    assert other_get.status_code == 404
    other_ev = client.post(
        f"/api/v1/funzone/sessions/{sess_id}/event",
        headers=headers_en,
        json={"event_key": "steal_1", "event_type": "hint", "payload": {}},
    )
    assert other_ev.status_code == 404

    # 4. Zuno Hint returns matching pair card IDs & increments hints_used
    hint_res = client.post(
        f"/api/v1/funzone/sessions/{sess_id}/event",
        headers=headers_ur,
        json={"event_key": "hint_1", "event_type": "hint", "payload": {}},
    )
    assert hint_res.status_code == 200, hint_res.text
    hint_data = hint_res.json()
    pair_ids = hint_data["feedback"]["highlight_card_ids"]
    assert len(pair_ids) == 2
    assert hint_data["session"]["hints_used"] == 1

    # 5. Correct card match + duplicate event idempotency check
    match_res = client.post(
        f"/api/v1/funzone/sessions/{sess_id}/event",
        headers=headers_ur,
        json={
            "event_key": "match_pair_1",
            "event_type": "card_match",
            "payload": {"card_one_id": pair_ids[0], "card_two_id": pair_ids[1]},
        },
    )
    assert match_res.status_code == 200
    assert match_res.json()["is_correct"] is True
    assert match_res.json()["points_delta"] == 20
    assert match_res.json()["session"]["score"] == 20

    # Submitting same event_key again MUST be flagged duplicate and award 0 extra score
    dup_res = client.post(
        f"/api/v1/funzone/sessions/{sess_id}/event",
        headers=headers_ur,
        json={
            "event_key": "match_pair_1",
            "event_type": "card_match",
            "payload": {"card_one_id": pair_ids[0], "card_two_id": pair_ids[1]},
        },
    )
    assert dup_res.status_code == 200
    assert dup_res.json()["duplicate"] is True
    assert dup_res.json()["session"]["score"] == 20

    # 6. Complete session & verify idempotent reward processing
    comp1 = client.post(f"/api/v1/funzone/sessions/{sess_id}/complete", headers=headers_ur)
    assert comp1.status_code == 200, comp1.text
    c1 = comp1.json()
    assert c1["already_completed"] is False
    assert c1["session"]["points_awarded"] > 0
    pts_after_first = c1["total_student_points"]
    assert pts_after_first > 0

    # Duplicate completion call MUST NOT award double points!
    comp2 = client.post(f"/api/v1/funzone/sessions/{sess_id}/complete", headers=headers_ur)
    assert comp2.status_code == 200
    assert comp2.json()["already_completed"] is True
    assert comp2.json()["total_student_points"] == pts_after_first

    # 7. Paginated history & stats
    hist = client.get("/api/v1/funzone/history?page=1&page_size=5", headers=headers_ur)
    assert hist.status_code == 200
    assert hist.json()["total"] == 1
    assert hist.json()["items"][0]["session_id"] == sess_id

    stats = client.get("/api/v1/funzone/stats", headers=headers_ur)
    assert stats.status_code == 200
    assert stats.json()["completed_sessions"] == 1


def test_word_hunt_urdu_selection_and_puzzle_master_shape_order(
    client: TestClient, db_session: Session
) -> None:
    """Covers #16 Word Hunt Urdu Unicode NFC selection & Puzzle Master order + MCQ evaluation."""
    # Direct unit test of Urdu Unicode normalization & grid placement
    assert normalize_urdu_word("  قُوَّت  ") == "قوت"
    grid_data = generate_word_hunt_grid(
        [{"word": "قوت", "clue": "Force"}, {"word": "خلیہ", "clue": "Cell"}],
        is_urdu=True,
        difficulty="easy",
    )
    assert grid_data["is_rtl"] is True
    assert len(grid_data["words"]) == 2
    for w in grid_data["words"]:
        rebuilt = "".join(grid_data["grid"][r][c] for r, c in w["coords"])
        assert rebuilt == w["normalized"]

    headers_ur, _, _ = _register_and_onboard(
        client,
        db_session,
        email="wordhunt_ur@example.com",
        full_name="Zainab Urdu",
        medium=StudyMedium.URDU,
        preferred_language=PreferredLanguage.URDU,
    )

    # Start Urdu Word Hunt session
    wh_res = client.post(
        "/api/v1/funzone/sessions",
        headers=headers_ur,
        json={"activity_slug": "word_hunt", "difficulty": "easy"},
    )
    assert wh_res.status_code == 201, wh_res.text
    wh = wh_res.json()
    assert wh["game_state"]["is_rtl"] is True
    # Read server-stored word coordinates to simulate selecting the first Urdu word in reverse order
    sess_row = db_session.get(FunZoneGameSession, uuid.UUID(wh["session_id"]))
    assert sess_row is not None
    srv_words = json.loads(sess_row.payload_json)["words"]
    target_coords_reversed = list(reversed(srv_words[0]["coords"]))

    found_ev = client.post(
        f"/api/v1/funzone/sessions/{wh['session_id']}/event",
        headers=headers_ur,
        json={
            "event_key": "find_ur_1",
            "event_type": "word_found",
            "payload": {"coords": target_coords_reversed},
        },
    )
    assert found_ev.status_code == 200
    assert found_ev.json()["is_correct"] is True
    assert found_ev.json()["points_delta"] == 20

    # Puzzle Master: test Shape Arrangement ordering & incorrect vs correct answer
    pm_res = client.post(
        "/api/v1/funzone/sessions",
        headers=headers_ur,
        json={"activity_slug": "puzzle_master", "difficulty": "medium"},
    )
    assert pm_res.status_code == 201
    pm_id = pm_res.json()["session_id"]
    order_ev = client.post(
        f"/api/v1/funzone/sessions/{pm_id}/event",
        headers=headers_ur,
        json={
            "event_key": "pz_order",
            "event_type": "answer",
            "payload": {"puzzle_id": "pz3", "order_indices": [0, 1, 2, 3]},
        },
    )
    assert order_ev.status_code == 200
    assert order_ev.json()["is_correct"] is True

    wrong_ev = client.post(
        f"/api/v1/funzone/sessions/{pm_id}/event",
        headers=headers_ur,
        json={
            "event_key": "pz_wrong",
            "event_type": "answer",
            "payload": {"puzzle_id": "pz1", "answer": "999"},
        },
    )
    assert wrong_ev.status_code == 200
    assert wrong_ev.json()["is_correct"] is False
    assert wrong_ev.json()["points_delta"] == 0


def test_math_sprint_strict_textbook_source_numeric_equivalence_and_timer(
    client: TestClient, db_session: Session
) -> None:
    """Covers #8 timer enforcement, #13 strict verified textbook validation (no fake fallback!), and equivalent numeric validation."""
    assert answers_equivalent("1/2", "0.5") is True
    assert answers_equivalent("x = 5", "5.0") is True
    assert answers_equivalent("-3", "-3.0") is True
    assert answers_equivalent("7", "5") is False

    admin_headers, admin_user = _create_admin_headers(client, db_session, "math_admin@example.com")
    headers_en, profile_en, subjects = _register_and_onboard(
        client,
        db_session,
        email="math_student@example.com",
        full_name="Hamza Math",
        medium=StudyMedium.ENGLISH,
        preferred_language=PreferredLanguage.ENGLISH,
    )
    math_sub = next((s for s in subjects if "math" in s.name.lower()), subjects[0])

    # Create a real textbook & two chapters: Ch 1 has a verified numeric question, Ch 2 has NONE!
    book = Book(
        board_id=profile_en.board_id,
        class_id=profile_en.class_id,
        subject_id=math_sub.id,
        title="PTB Mathematics Class 9",
        language=ContentLanguage.ENGLISH,
        file_key=f"books/math9_{uuid.uuid4().hex[:6]}.pdf",
        original_filename="math9.pdf",
        file_size=1024,
        status=ContentStatus.PUBLISHED,
        uploaded_by=admin_user.id,
    )
    db_session.add(book)
    db_session.flush()
    ch1 = Chapter(book_id=book.id, chapter_number=1, title="Matrices and Determinants")
    ch2 = Chapter(book_id=book.id, chapter_number=2, title="Empty Unverified Chapter")
    db_session.add_all([ch1, ch2])
    db_session.flush()

    q = Question(
        board_id=profile_en.board_id,
        class_id=profile_en.class_id,
        subject_id=math_sub.id,
        chapter_id=ch1.id,
        source_book_id=book.id,
        source_page=14,
        question_type=QuestionType.NUMERICAL,
        question_text="Solve for x: 2x = 1",
        correct_answer="0.5",
        explanation="Divide both sides by 2: x = 1/2 = 0.5.",
        difficulty_level=DifficultyLevel.EASY,
        language=QuestionLanguage.ENGLISH,
        source_type=QuestionSourceType.ADMIN_CREATED,
        content_hash=uuid.uuid4().hex,
        verification_status=VerificationStatus.VERIFIED,
        is_active=True,
        marks=1.0,
        created_by=admin_user.id,
    )
    db_session.add(q)
    db_session.commit()

    # Empty chapter MUST return 404 (never silently fabricate LLM questions!)
    empty_res = client.post(
        "/api/v1/funzone/sessions",
        headers=headers_en,
        json={
            "activity_slug": "math_sprint",
            "subject_id": str(math_sub.id),
            "book_id": str(book.id),
            "chapter_id": str(ch2.id),
        },
    )
    assert empty_res.status_code == 404
    assert "No verified mathematics textbook questions" in empty_res.json()["detail"]

    # Verified chapter succeeds & accepts equivalent fraction "1/2" for expected "0.5"!
    ok_res = client.post(
        "/api/v1/funzone/sessions",
        headers=headers_en,
        json={
            "activity_slug": "math_sprint",
            "subject_id": str(math_sub.id),
            "book_id": str(book.id),
            "chapter_id": str(ch1.id),
            "is_timed": True,
            "time_limit_seconds": 60,
        },
    )
    assert ok_res.status_code == 201, ok_res.text
    ms = ok_res.json()
    assert ms["game_state"]["questions"][0]["source_page"] == 14

    ans_res = client.post(
        f"/api/v1/funzone/sessions/{ms['session_id']}/event",
        headers=headers_en,
        json={
            "event_key": "math_ans_1",
            "event_type": "answer",
            "payload": {"question_id": str(q.id), "answer": "x = 1/2"},
        },
    )
    assert ans_res.status_code == 200
    assert ans_res.json()["is_correct"] is True

    # Simulate server-side timer expiration -> subsequent answer MUST be rejected (400)
    sess_row = db_session.get(FunZoneGameSession, uuid.UUID(ms["session_id"]))
    assert sess_row is not None
    sess_row.started_at = utc_now() - timedelta(seconds=120)
    db_session.commit()
    expired_ev = client.post(
        f"/api/v1/funzone/sessions/{ms['session_id']}/event",
        headers=headers_en,
        json={"event_key": "after_expiry", "event_type": "hint", "payload": {}},
    )
    assert expired_ev.status_code == 400
    assert "Timer expired" in expired_ev.json()["detail"]


def test_diagram_flashcard_treasure_lab_and_admin_verification_workflow(
    client: TestClient, db_session: Session
) -> None:
    """Covers #17 Diagram positioning, #18 Flashcard persistence, #19 Treasure Hunt checkpoints, #20 Virtual Science Lab & Admin CMS workflow."""
    admin_headers, admin_user = _create_admin_headers(client, db_session, "cms_admin@example.com")
    headers_st, profile_st, subjects = _register_and_onboard(
        client,
        db_session,
        email="explorer_student@example.com",
        full_name="Usman Explorer",
        medium=StudyMedium.ENGLISH,
        preferred_language=PreferredLanguage.ENGLISH,
    )

    # 17. LABEL THE DIAGRAM: normalized 0..100 coordinates & verification
    diag_res = client.post(
        "/api/v1/funzone/sessions",
        headers=headers_st,
        json={"activity_slug": "label_diagram"},
    )
    assert diag_res.status_code == 201, diag_res.text
    diag = diag_res.json()
    markers = diag["game_state"]["markers"]
    assert len(markers) >= 4
    for m in markers:
        assert 0 <= m["x"] <= 100 and 0 <= m["y"] <= 100
    # Place correct labels (in seed, label_id == marker_id)
    placements = {m["id"]: m["id"] for m in markers}
    chk = client.post(
        f"/api/v1/funzone/sessions/{diag['session_id']}/event",
        headers=headers_st,
        json={
            "event_key": "diag_verify",
            "event_type": "diagram_check",
            "payload": {"placements": placements},
        },
    )
    assert chk.status_code == 200
    assert chk.json()["is_correct"] is True
    assert chk.json()["feedback"]["correct_count"] == len(markers)

    # 18. FLASHCARD ARENA: review persistence to StudentFlashcardProgress & favorite bookmark
    deck = FlashcardDeck(
        title="Test Physics Deck",
        class_id=profile_st.class_id,
        subject_id=subjects[0].id,
        created_by=admin_user.id,
        visibility=FlashcardVisibility.SHARED,
        source_type=FlashcardSourceType.ADMIN_CREATED,
        status=FlashcardStatus.PUBLISHED,
    )
    db_session.add(deck)
    db_session.flush()
    fc = Flashcard(
        deck_id=deck.id,
        question="What is F?",
        answer="F = ma",
        source_reference="PTB Physics Ch 3",
        source_type=FlashcardSourceType.ADMIN_CREATED,
        status=FlashcardStatus.PUBLISHED,
    )
    db_session.add(fc)
    db_session.commit()

    fc_sess = client.post(
        "/api/v1/funzone/sessions",
        headers=headers_st,
        json={"activity_slug": "flashcard_arena", "deck_id": str(deck.id)},
    )
    assert fc_sess.status_code == 201, fc_sess.text
    fc_sid = fc_sess.json()["session_id"]

    fav_ev = client.post(
        f"/api/v1/funzone/sessions/{fc_sid}/event",
        headers=headers_st,
        json={
            "event_key": "fav_1",
            "event_type": "flashcard_favorite",
            "payload": {"card_id": str(fc.id), "is_favorite": True},
        },
    )
    assert fav_ev.status_code == 200
    rev_ev = client.post(
        f"/api/v1/funzone/sessions/{fc_sid}/event",
        headers=headers_st,
        json={
            "event_key": "rev_1",
            "event_type": "flashcard_review",
            "payload": {"card_id": str(fc.id), "rating": "difficult"},
        },
    )
    assert rev_ev.status_code == 200
    prog_row = db_session.scalar(
        select(StudentFlashcardProgress).where(
            StudentFlashcardProgress.student_id == profile_st.id,
            StudentFlashcardProgress.flashcard_id == fc.id,
        )
    )
    assert prog_row is not None
    assert prog_row.review_count == 1
    assert prog_row.is_favorite is True

    # 19. KNOWLEDGE TREASURE HUNT: sequential lock + checkpoint persistence
    th_sess = client.post(
        "/api/v1/funzone/sessions",
        headers=headers_st,
        json={"activity_slug": "treasure_hunt"},
    )
    assert th_sess.status_code == 201
    th_sid = th_sess.json()["session_id"]
    # Trying to skip to Stage 3 before clearing Stage 1 MUST fail (400)
    skip_res = client.post(
        f"/api/v1/funzone/sessions/{th_sid}/event",
        headers=headers_st,
        json={
            "event_key": "skip_s3",
            "event_type": "checkpoint",
            "payload": {"stage_number": 3, "answer": "Water"},
        },
    )
    assert skip_res.status_code == 400
    # Clearing Stage 1 unlocks Stage 2 and persists when session is fetched fresh!
    st1_res = client.post(
        f"/api/v1/funzone/sessions/{th_sid}/event",
        headers=headers_st,
        json={
            "event_key": "clear_s1",
            "event_type": "checkpoint",
            "payload": {"stage_number": 1, "answer": "Newton (N)"},
        },
    )
    assert st1_res.status_code == 200
    assert st1_res.json()["is_correct"] is True
    reloaded_th = client.get(f"/api/v1/funzone/sessions/{th_sid}", headers=headers_st).json()
    assert reloaded_th["progress_state"]["unlocked_stage"] == 2
    assert 1 in reloaded_th["progress_state"]["cleared_stages"]

    # 20. VIRTUAL SCIENCE LAB: deterministic scientific rules + session step + assessment
    sim_ohm = evaluate_science_simulation(
        "circuit_builder", {"voltage": 12, "resistance": 4, "switch_closed": True}
    )
    assert sim_ohm["current_a"] == 3.0
    sim_open = evaluate_science_simulation(
        "circuit_builder", {"voltage": 12, "resistance": 4, "switch_closed": False}
    )
    assert sim_open["current_a"] == 0.0
    sim_ice = evaluate_science_simulation("states_of_matter", {"temperature_c": -10})
    assert sim_ice["state"] == "solid"
    sim_steam = evaluate_science_simulation("states_of_matter", {"temperature_c": 110})
    assert sim_steam["state"] == "gas"
    sim_ph = evaluate_science_simulation("acid_base_lab", {"acid_drops": 4, "base_drops": 4})
    assert sim_ph["ph"] == 7.0
    assert sim_ph["nature"] == "neutral"

    lab_sess = client.post(
        "/api/v1/funzone/sessions",
        headers=headers_st,
        json={"activity_slug": "science_lab", "difficulty": "easy"},
    )
    assert lab_sess.status_code == 201
    lab_sid = lab_sess.json()["session_id"]
    step_ev = client.post(
        f"/api/v1/funzone/sessions/{lab_sid}/event",
        headers=headers_st,
        json={
            "event_key": "sim_1",
            "event_type": "simulation_step",
            "payload": {"controls": {"voltage": 12, "resistance": 4, "switch_closed": True}},
        },
    )
    assert step_ev.status_code == 200
    assert step_ev.json()["feedback"]["simulation"]["current_a"] == 3.0

    # Admin RBAC & Verification Workflow: Students get 403, Admin cannot publish Draft before verifying!
    st_admin_try = client.get("/api/v1/funzone/admin/packs", headers=headers_st)
    assert st_admin_try.status_code == 403

    draft_pack = client.post(
        "/api/v1/funzone/admin/packs",
        headers=admin_headers,
        json={
            "activity_slug": "memory_match",
            "code": "test_pack_verify_flow",
            "title_en": "Draft Physics Pack",
            "title_ur": "مسودہ فزکس پیک",
            "difficulty": "easy",
            "is_general_brain_game": False,
            "content": {"pairs": []},
            "verification_status": "draft",
            "is_published": False,
        },
    )
    assert draft_pack.status_code == 201
    pid = draft_pack.json()["id"]

    # Publishing unverified draft MUST fail (400)
    bad_pub = client.patch(
        f"/api/v1/funzone/admin/packs/{pid}",
        headers=admin_headers,
        json={"is_published": True},
    )
    assert bad_pub.status_code == 400

    # Verify then publish succeeds
    ver = client.patch(
        f"/api/v1/funzone/admin/packs/{pid}",
        headers=admin_headers,
        json={"verification_status": "verified", "is_published": True},
    )
    assert ver.status_code == 200
    assert ver.json()["is_published"] is True
