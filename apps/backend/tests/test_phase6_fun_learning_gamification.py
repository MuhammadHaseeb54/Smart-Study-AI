from __future__ import annotations

from datetime import datetime, timedelta, timezone
import uuid

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.content import ContentAuditLog
from app.models.gamification import (
    FlashcardMasteryStatus,
    StudentAchievement,
)
from app.models.student import StudentProfile
from app.services.gamification_service import GamificationService
from tests.test_phase5_exams_question_bank import (
    _auth_header,
    _login,
    _register_and_onboard_student,
    _seed_math_book_chapter_and_topics,
)


def test_fun_learning_activities_points_idempotency_and_daily_challenge(
    client: TestClient,
) -> None:
    admin_token = _login(client, "admin@smartstudy.pk", "AdminPass123!")
    stu_token, meta = _register_and_onboard_student(client, email="p6_fun@student.pk")
    seeded = _seed_math_book_chapter_and_topics(client, admin_token, meta)

    # Seed verified MCQ for dynamic Daily Challenge & Quick Quiz
    for idx in range(3):
        r = client.post(
            "/api/v1/admin/questions",
            headers=_auth_header(admin_token),
            json={
                "board_id": meta["board"]["id"],
                "class_id": meta["cls"]["id"],
                "subject_id": meta["math"]["id"],
                "chapter_id": seeded["chapter1"]["id"],
                "topic_id": seeded["topic_quad"]["id"],
                "question_text": f"Daily Verified MCQ {idx + 1}: 2 + {idx} = ?",
                "question_type": "mcq",
                "marks": 1,
                "explanation": f"2 + {idx} equals {2 + idx}.",
                "source_type": "admin_created",
                "verification_status": "verified",
                "options": [
                    {"option_label": "A", "option_text": str(2 + idx), "display_order": 0, "is_correct": True},
                    {"option_label": "B", "option_text": str(10 + idx), "display_order": 1, "is_correct": False},
                    {"option_label": "C", "option_text": str(20 + idx), "display_order": 2, "is_correct": False},
                    {"option_label": "D", "option_text": str(30 + idx), "display_order": 3, "is_correct": False},
                ],
            },
        )
        assert r.status_code == 201, r.text

    # 1. Admin creates Match-the-Following + True/False activity
    act_res = client.post(
        "/api/v1/admin/activities",
        headers=_auth_header(admin_token),
        json={
            "title": "Quadratic Formulas & Facts Match",
            "description": "Match key terms and check true/false statements.",
            "activity_type": "match_following",
            "class_id": meta["cls"]["id"],
            "subject_id": meta["math"]["id"],
            "topic_id": seeded["topic_quad"]["id"],
            "difficulty": "easy",
            "estimated_minutes": 4,
            "status": "published",
            "items": [
                {
                    "item_id": "m1",
                    "prompt": "Match each quadratic term with its expression",
                    "item_type": "match_pair",
                    "pairs": {"Discriminant": "b^2 - 4ac", "Degree": "2"},
                    "correct_answer": {"Discriminant": "b^2 - 4ac", "Degree": "2"},
                    "explanation": "A quadratic equation has degree 2 and discriminant b^2 - 4ac.",
                },
                {
                    "item_id": "tf1",
                    "prompt": "A quadratic equation always has coefficient a = 0.",
                    "item_type": "true_false",
                    "options": ["True", "False"],
                    "correct_answer": "False",
                    "explanation": "a must be non-zero, otherwise the equation becomes linear.",
                },
            ],
        },
    )
    assert act_res.status_code == 201, act_res.text
    activity = act_res.json()

    # 2. Student starts activity -> answer key MUST NOT be leaked!
    start = client.post(
        f"/api/v1/activities/{activity['id']}/start",
        headers=_auth_header(stu_token),
    )
    assert start.status_code == 201, start.text
    active = start.json()
    assert len(active["items"]) == 2
    assert all("correct_answer" not in it for it in active["items"])
    assert set(active["items"][0]["left_terms"]) == {"Discriminant", "Degree"}

    # 3. Submit: 1 right (m1) + 1 wrong (tf1) -> awards 10 base + 2*1 correct = 12 pts (NO points for wrong answer!)
    sub = client.post(
        f"/api/v1/activities/{activity['id']}/submit",
        headers=_auth_header(stu_token),
        json={
            "attempt_id": active["attempt_id"],
            "answers": [
                {"item_id": "m1", "answer": {"Discriminant": "b^2 - 4ac", "Degree": "2"}},
                {"item_id": "tf1", "answer": "True"},
            ],
        },
    )
    assert sub.status_code == 200, sub.text
    sub_body = sub.json()
    assert sub_body["correct_items"] == 1
    assert sub_body["total_items"] == 2
    assert sub_body["score_percentage"] == 50.0
    assert sub_body["points_awarded"] == 12  # 10 activity + 2 for 1 correct answer

    # 4. Duplicate submission MUST fail with 409 Conflict & award zero extra points!
    dup = client.post(
        f"/api/v1/activities/{activity['id']}/submit",
        headers=_auth_header(stu_token),
        json={"attempt_id": active["attempt_id"], "answers": []},
    )
    assert dup.status_code == 409

    # 5. Daily Challenge: complete once -> awards 20 + correct bonus + unlocks First Daily Challenge!
    dc_info = client.get(
        "/api/v1/activities/daily-challenge", headers=_auth_header(stu_token)
    ).json()
    assert dc_info["available"] is True
    assert dc_info["completed_today"] is False

    dc_start1 = client.post(
        "/api/v1/activities/daily-challenge/start", headers=_auth_header(stu_token)
    ).json()
    dc_sub1 = client.post(
        f"/api/v1/activities/{dc_start1['attempt_id']}/submit",
        headers=_auth_header(stu_token),
        json={
            "attempt_id": dc_start1["attempt_id"],
            "answers": [{"item_id": it["item_id"], "answer": it["options"][0]} for it in dc_start1["items"]],
        },
    )
    assert dc_sub1.status_code == 200, dc_sub1.text
    assert dc_sub1.json()["points_awarded"] >= 20
    unlocked_codes = [a["code"] for a in dc_sub1.json()["newly_unlocked_achievements"]]
    assert "first_daily_challenge" in unlocked_codes

    # Second Daily Challenge attempt on SAME day awards 0 duplicate daily challenge reward!
    dc_start2 = client.post(
        "/api/v1/activities/daily-challenge/start", headers=_auth_header(stu_token)
    ).json()
    dc_sub2 = client.post(
        f"/api/v1/activities/{dc_start2['attempt_id']}/submit",
        headers=_auth_header(stu_token),
        json={
            "attempt_id": dc_start2["attempt_id"],
            "answers": [{"item_id": it["item_id"], "answer": it["options"][0]} for it in dc_start2["items"]],
        },
    )
    assert dc_sub2.status_code == 200
    assert dc_sub2.json()["points_awarded"] == 0  # Strictly ONE daily challenge reward per day!


def test_flashcards_spaced_repetition_authorization_and_ai_generation(
    client: TestClient,
) -> None:
    admin_token = _login(client, "admin@smartstudy.pk", "AdminPass123!")
    stu1_token, meta = _register_and_onboard_student(client, email="p6_fc1@student.pk")
    stu2_token, _ = _register_and_onboard_student(
        client, email="p6_fc2@student.pk", full_name="Hamza Noor"
    )
    seeded = _seed_math_book_chapter_and_topics(client, admin_token, meta)

    # Index textbook for RAG AI flashcard generation
    assert (
        client.post(
            f"/api/v1/admin/ai-knowledge-base/resources/{seeded['book']['id']}/index",
            headers=_auth_header(admin_token),
        ).status_code
        == 202
    )

    # Admin creates 1 PUBLISHED shared deck and 1 DRAFT shared deck
    pub_deck = client.post(
        "/api/v1/admin/flashcards/decks",
        headers=_auth_header(admin_token),
        json={
            "title": "Quadratic Definitions",
            "class_id": meta["cls"]["id"],
            "subject_id": meta["math"]["id"],
            "chapter_id": seeded["chapter1"]["id"],
            "status": "published",
            "cards": [
                {
                    "question": "What is the discriminant formula?",
                    "answer": "b^2 - 4ac",
                    "explanation": "Determines whether roots are real, equal, or imaginary.",
                }
            ],
        },
    ).json()

    draft_deck = client.post(
        "/api/v1/admin/flashcards/decks",
        headers=_auth_header(admin_token),
        json={
            "title": "Unpublished Draft Deck",
            "class_id": meta["cls"]["id"],
            "subject_id": meta["math"]["id"],
            "status": "draft",
            "cards": [{"question": "Secret draft", "answer": "Hidden"}],
        },
    ).json()

    # Student 1 creates a personal deck
    personal_deck = client.post(
        "/api/v1/flashcards/decks",
        headers=_auth_header(stu1_token),
        json={
            "title": "My Private Math Notes",
            "subject_id": meta["math"]["id"],
            "cards": [{"question": "Roots of x^2 = 16?", "answer": "+4 and -4"}],
        },
    ).json()

    # Authorization: Student 2 can ONLY see published shared deck — NOT draft or Student 1's personal deck!
    stu2_decks = client.get(
        "/api/v1/flashcards/decks", headers=_auth_header(stu2_token)
    ).json()
    stu2_deck_ids = {d["id"] for d in stu2_decks}
    assert pub_deck["id"] in stu2_deck_ids
    assert draft_deck["id"] not in stu2_deck_ids
    assert personal_deck["id"] not in stu2_deck_ids
    assert (
        client.get(
            f"/api/v1/flashcards/decks/{personal_deck['id']}",
            headers=_auth_header(stu2_token),
        ).status_code
        == 404
    )

    # AI-assisted textbook flashcard generation -> clearly labeled 'ai_generated'
    ai_deck = client.post(
        "/api/v1/flashcards/decks/generate-ai",
        headers=_auth_header(stu1_token),
        json={
            "subject_id": meta["math"]["id"],
            "chapter_id": seeded["chapter1"]["id"],
            "card_count": 3,
            "visibility": "personal",
        },
    )
    assert ai_deck.status_code == 201, ai_deck.text
    assert ai_deck.json()["source_type"] == "ai_generated"
    assert len(ai_deck.json()["cards"]) >= 1

    # Spaced repetition scheduling verification across Again / Difficult / Good / Easy
    card_id = pub_deck["cards"][0]["id"]
    rev_again = client.post(
        f"/api/v1/flashcards/{card_id}/review",
        headers=_auth_header(stu1_token),
        json={"rating": "again"},
    ).json()
    assert rev_again["review_count"] == 1
    assert rev_again["interval_days"] < 0.05  # ~10 minutes
    assert rev_again["mastery_status"] == FlashcardMasteryStatus.LEARNING.value
    assert rev_again["points_awarded"] == 5
    assert any(a["code"] == "first_flashcard" for a in rev_again["newly_unlocked_achievements"])

    rev_diff = client.post(
        f"/api/v1/flashcards/{card_id}/review",
        headers=_auth_header(stu1_token),
        json={"rating": "difficult"},
    ).json()
    assert rev_diff["interval_days"] == 1.0
    # Achievement MUST NOT unlock a second time!
    assert not any(a["code"] == "first_flashcard" for a in rev_diff["newly_unlocked_achievements"])

    rev_good = client.post(
        f"/api/v1/flashcards/{card_id}/review",
        headers=_auth_header(stu1_token),
        json={"rating": "good"},
    ).json()
    assert rev_good["interval_days"] == 3.0

    rev_easy = client.post(
        f"/api/v1/flashcards/{card_id}/review",
        headers=_auth_header(stu1_token),
        json={"rating": "easy"},
    ).json()
    assert rev_easy["interval_days"] >= 7.0
    assert rev_easy["mastery_status"] == FlashcardMasteryStatus.MASTERED.value


def test_timezone_streaks_achievements_and_admin_reversal_audit(
    client: TestClient, db_session: Session
) -> None:
    admin_token = _login(client, "admin@smartstudy.pk", "AdminPass123!")
    stu_token, _ = _register_and_onboard_student(client, email="p6_streak@student.pk")

    # RBAC: student cannot access admin gamification APIs; unauthenticated gets 401
    client.cookies.clear()
    assert client.get("/api/v1/admin/gamification/rules").status_code == 401
    assert (
        client.get(
            "/api/v1/admin/gamification/rules", headers=_auth_header(stu_token)
        ).status_code
        == 403
    )

    profile = db_session.scalar(select(StudentProfile).limit(1))
    assert profile is not None
    gamif = GamificationService(db_session)

    # Timezone boundary test (Asia/Karachi = UTC+5):
    # Day 1: 2026-12-06 10:00 UTC -> 2026-12-06 15:00 PKT
    # Day 2: 2026-12-07 10:00 UTC -> 2026-12-07 15:00 PKT
    # Day 3: 2026-12-07 19:30 UTC -> 2026-12-08 00:30 PKT (crosses midnight in PKT even though same UTC date as Day 2!)
    # Duplicate on Day 3: 2026-12-08 05:00 UTC -> 2026-12-08 10:00 PKT (must NOT count as Day 4!)
    gamif.record_learning_event(
        student_id=profile.id,
        activity_type="study_session",
        source_id="s-day1",
        occurred_at=datetime(2026, 12, 6, 10, 0, tzinfo=timezone.utc),
        tz_override="Asia/Karachi",
    )
    gamif.record_learning_event(
        student_id=profile.id,
        activity_type="study_session",
        source_id="s-day2",
        occurred_at=datetime(2026, 12, 7, 10, 0, tzinfo=timezone.utc),
        tz_override="Asia/Karachi",
    )
    gamif.record_learning_event(
        student_id=profile.id,
        activity_type="quiz",
        source_id="q-day3-after-pkt-midnight",
        occurred_at=datetime(2026, 12, 7, 19, 30, tzinfo=timezone.utc),
        tz_override="Asia/Karachi",
    )
    streak = gamif.record_learning_event(
        student_id=profile.id,
        activity_type="flashcard_review",
        source_id="fc-day3-same-day",
        occurred_at=datetime(2026, 12, 8, 5, 0, tzinfo=timezone.utc),
        tz_override="Asia/Karachi",
    )
    unlocked = gamif.evaluate_achievements(profile.id, commit=True)
    assert streak.current_streak == 3
    assert streak.total_active_days == 3
    assert any(a.code == "streak_3" for a in unlocked)

    # Ensure streak_3 cannot be awarded twice!
    re_eval = gamif.evaluate_achievements(profile.id, commit=True)
    assert not any(a.code == "streak_3" for a in re_eval)
    unlock_rows = db_session.scalars(
        select(StudentAchievement).where(StudentAchievement.student_id == profile.id)
    ).all()
    assert len(unlock_rows) == len({r.achievement_id for r in unlock_rows})

    # Admin points transaction reversal + audit log verification
    txs = client.get(
        "/api/v1/admin/points-transactions", headers=_auth_header(admin_token)
    ).json()
    pos_tx = next(t for t in txs if t["points"] > 0)
    before_total = client.get(
        "/api/v1/gamification/summary", headers=_auth_header(stu_token)
    ).json()["total_points"]

    rev = client.post(
        f"/api/v1/admin/points-transactions/{pos_tx['id']}/reverse",
        headers=_auth_header(admin_token),
        json={"reason": "Duplicate manual test award correction"},
    )
    assert rev.status_code == 200, rev.text
    assert rev.json()["points"] == -pos_tx["points"]

    after_total = client.get(
        "/api/v1/gamification/summary", headers=_auth_header(stu_token)
    ).json()["total_points"]
    assert after_total == before_total - pos_tx["points"]

    # Double reversal blocked (409)
    assert (
        client.post(
            f"/api/v1/admin/points-transactions/{pos_tx['id']}/reverse",
            headers=_auth_header(admin_token),
            json={"reason": "Attempt second reversal"},
        ).status_code
        == 409
    )

    # Audit log entry created
    audit = db_session.scalar(
        select(ContentAuditLog).where(
            ContentAuditLog.resource_type == "points_transaction",
            ContentAuditLog.resource_id == uuid.UUID(pos_tx["id"]),
            ContentAuditLog.action == "points_transaction_reversed",
        )
    )
    assert audit is not None


def test_leaderboards_privacy_and_deterministic_recommendations(
    client: TestClient,
) -> None:
    admin_token = _login(client, "admin@smartstudy.pk", "AdminPass123!")
    stu1_token, meta = _register_and_onboard_student(
        client, email="p6_lb1@student.pk", full_name="Fatima Zahra"
    )
    stu2_token, _ = _register_and_onboard_student(
        client, email="p6_lb2@student.pk", full_name="Usman Ali"
    )
    stu3_token, _ = _register_and_onboard_student(
        client, email="p6_lb3@student.pk", full_name="Hidden Student"
    )
    seeded = _seed_math_book_chapter_and_topics(client, admin_token, meta)

    # Seed 4 verified MCQs: 3 on topic_quad, 1 on topic_mat
    q_ids = []
    for i in range(4):
        is_quad = i < 3
        q = client.post(
            "/api/v1/admin/questions",
            headers=_auth_header(admin_token),
            json={
                "board_id": meta["board"]["id"],
                "class_id": meta["cls"]["id"],
                "subject_id": meta["math"]["id"],
                "chapter_id": seeded["chapter1"]["id"] if is_quad else seeded["chapter2"]["id"],
                "topic_id": seeded["topic_quad"]["id"] if is_quad else seeded["topic_mat"]["id"],
                "question_text": f"Rec Test Q{i + 1}: Choose option A.",
                "question_type": "mcq",
                "marks": 1,
                "source_type": "admin_created",
                "verification_status": "verified",
                "options": [
                    {"option_label": "A", "option_text": "Correct", "display_order": 0, "is_correct": True},
                    {"option_label": "B", "option_text": "Wrong", "display_order": 1, "is_correct": False},
                ],
            },
        ).json()
        q_ids.append(q["id"])

    quiz = client.post(
        "/api/v1/admin/quizzes",
        headers=_auth_header(admin_token),
        json={
            "title": "Leaderboard & Recs Quiz",
            "board_id": meta["board"]["id"],
            "class_id": meta["cls"]["id"],
            "subject_id": meta["math"]["id"],
            "quiz_type": "chapter_quiz",
            "questions": [{"question_id": qid, "display_order": i, "marks": 1} for i, qid in enumerate(q_ids)],
        },
    ).json()
    client.post(f"/api/v1/admin/quizzes/{quiz['id']}/publish", headers=_auth_header(admin_token))

    # Student 1 sets nickname & takes quiz: 1/3 right on topic_quad (WEAK), 0/1 right on topic_mat (NOT WEAK!)
    client.put(
        "/api/v1/leaderboards/preferences",
        headers=_auth_header(stu1_token),
        json={"display_name": "MathStar", "is_visible": True},
    )
    att1 = client.post(
        "/api/v1/practice/start",
        headers=_auth_header(stu1_token),
        json={"subject_id": meta["math"]["id"], "quiz_id": quiz["id"], "shuffle_questions": False, "shuffle_options": False},
    ).json()
    for idx, q in enumerate(att1["questions"]):
        opt = q["options"][0]["id"] if idx == 0 else q["options"][1]["id"]
        client.post(
            f"/api/v1/practice/{att1['attempt_id']}/answers",
            headers=_auth_header(stu1_token),
            json={"question_id": q["question_id"], "selected_option_id": opt},
        )
    client.post(f"/api/v1/practice/{att1['attempt_id']}/submit", headers=_auth_header(stu1_token))

    # Student 2 takes quiz & gets 4/4 (scores higher than Student 1!)
    att2 = client.post(
        "/api/v1/practice/start",
        headers=_auth_header(stu2_token),
        json={"subject_id": meta["math"]["id"], "quiz_id": quiz["id"], "shuffle_questions": False, "shuffle_options": False},
    ).json()
    for q in att2["questions"]:
        client.post(
            f"/api/v1/practice/{att2['attempt_id']}/answers",
            headers=_auth_header(stu2_token),
            json={"question_id": q["question_id"], "selected_option_id": q["options"][0]["id"]},
        )
    client.post(f"/api/v1/practice/{att2['attempt_id']}/submit", headers=_auth_header(stu2_token))

    # Student 3 hides profile from public leaderboard & takes quiz
    client.put(
        "/api/v1/leaderboards/preferences",
        headers=_auth_header(stu3_token),
        json={"display_name": "SecretLearner", "is_visible": False},
    )
    att3 = client.post(
        "/api/v1/practice/start",
        headers=_auth_header(stu3_token),
        json={"subject_id": meta["math"]["id"], "quiz_id": quiz["id"], "shuffle_questions": False, "shuffle_options": False},
    ).json()
    client.post(f"/api/v1/practice/{att3['attempt_id']}/submit", headers=_auth_header(stu3_token))

    # Verify weekly, monthly, all-time leaderboards: privacy + real points order + no emails!
    for ep in ("weekly", "monthly", "all-time"):
        lb = client.get(
            f"/api/v1/leaderboards/{ep}", headers=_auth_header(stu1_token)
        ).json()
        names = [e["display_name"] for e in lb["entries"]]
        assert "SecretLearner" not in names
        assert "Hidden Student" not in names
        assert "MathStar" in names
        assert all("@" not in n for n in names)
        assert lb["entries"][0]["points"] >= lb["entries"][1]["points"]
        assert lb["current_student_entry"]["display_name"] == "MathStar"

    # Verify deterministic recommendations for Student 1:
    recs = client.get("/api/v1/recommendations", headers=_auth_header(stu1_token)).json()
    weak_topic_ids = [r["topic_id"] for r in recs if r["recommendation_type"] == "weak_topic"]
    assert seeded["topic_quad"]["id"] in weak_topic_ids
    assert seeded["topic_mat"]["id"] not in weak_topic_ids  # Only 1 attempt -> NEVER weak!

    # Calling GET /recommendations twice MUST NOT duplicate recommendations!
    recs_again = client.get("/api/v1/recommendations", headers=_auth_header(stu1_token)).json()
    assert len(recs_again) == len(recs)

    # Add recommendation to Phase 3 Study Planner + complete recommendation
    weak_rec = next(r for r in recs if r["recommendation_type"] == "weak_topic")
    plan_res = client.post(
        f"/api/v1/recommendations/{weak_rec['id']}/add-to-study-plan",
        headers=_auth_header(stu1_token),
    )
    assert plan_res.status_code == 200, plan_res.text
    assert plan_res.json()["created"] is True

    comp = client.post(
        f"/api/v1/recommendations/{weak_rec['id']}/complete",
        headers=_auth_header(stu1_token),
    )
    assert comp.status_code == 200
    assert comp.json()["status"] == "completed"
