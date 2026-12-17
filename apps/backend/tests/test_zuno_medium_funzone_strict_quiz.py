from __future__ import annotations

from fastapi.testclient import TestClient

from tests.test_phase4_ai_tutor_rag import make_text_pdf_bytes


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register_student(
    client: TestClient,
    *,
    email: str,
    medium: str,
    preferred_language: str,
) -> tuple[str, dict]:
    client.cookies.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Zainab Noor",
            "email": email,
            "password": "StudentPass123!",
            "client_type": "mobile",
        },
    )
    assert reg.status_code == 201, reg.text
    token = reg.json()["access_token"]

    boards = client.get("/api/v1/academics/boards").json()
    classes = client.get("/api/v1/academics/classes").json()
    sessions = client.get("/api/v1/academics/sessions").json()
    board = boards[0]
    cls9 = next((c for c in classes if "9" in c["name"]), classes[0])
    sess = sessions[0]
    subjects = client.get("/api/v1/academics/subjects", params={"class_id": cls9["id"]}).json()
    math_subj = next((s for s in subjects if "math" in s["name"].lower()), subjects[0])
    phys_subj = next((s for s in subjects if "phys" in s["name"].lower()), subjects[-1])
    subject_ids = list(dict.fromkeys([math_subj["id"], phys_subj["id"]]))

    onb = client.post(
        "/api/v1/students/onboarding",
        headers=_auth(token),
        json={
            "board_id": board["id"],
            "class_id": cls9["id"],
            "academic_session_id": sess["id"],
            "subject_ids": subject_ids,
            "medium": medium,
            "preferred_language": preferred_language,
            "daily_study_minutes": 90,
            "target_exam_year": 2027,
        },
    )
    assert onb.status_code in (200, 201), onb.text
    return token, {"board": board, "cls": cls9, "session": sess, "math": math_subj, "physics": phys_subj}


def test_urdu_and_english_medium_daily_challenge_and_funzone(client: TestClient) -> None:
    # Scenario A: Urdu-medium student gets Urdu Daily Challenge, Math Puzzle, and Picture Learning
    ur_token, _ = _register_student(
        client, email="urdu_med_zuno@student.pk", medium="urdu", preferred_language="urdu"
    )
    dc_ur = client.get("/api/v1/activities/daily-challenge", headers=_auth(ur_token))
    assert dc_ur.status_code == 200, dc_ur.text
    dc_ur_data = dc_ur.json()
    assert dc_ur_data["language"] == "urdu"
    assert "چیلنج" in dc_ur_data["title"]

    math_ur = client.post(
        "/api/v1/activities/funzone/start",
        headers=_auth(ur_token),
        json={"mode": "math_puzzle", "difficulty": "medium"},
    )
    assert math_ur.status_code == 201, math_ur.text
    math_ur_data = math_ur.json()
    assert math_ur_data["language"] == "urdu"
    assert any("مساوات" in it["prompt"] or "قیمت" in it["prompt"] for it in math_ur_data["items"])

    # Complete FunZone Picture Learning and verify real score & points persistence (Scenario G)
    pic_ur = client.post(
        "/api/v1/activities/funzone/start",
        headers=_auth(ur_token),
        json={"mode": "picture_learning", "difficulty": "easy"},
    )
    assert pic_ur.status_code == 201, pic_ur.text
    pic_data = pic_ur.json()
    assert pic_data["items"][0]["diagram_id"] == "right_triangle"
    sub = client.post(
        f"/api/v1/activities/{pic_data['attempt_id']}/submit",
        headers=_auth(ur_token),
        json={
            "attempt_id": pic_data["attempt_id"],
            "answers": [
                {"item_id": it["item_id"], "answer": it["options"][0]} for it in pic_data["items"]
            ],
        },
    )
    assert sub.status_code == 200, sub.text
    assert sub.json()["points_awarded"] >= 0
    hist = client.get("/api/v1/activities/history", headers=_auth(ur_token))
    assert hist.status_code == 200
    assert len(hist.json()) >= 1

    # Scenario B: English-medium student gets English Daily Challenge & Math Puzzle
    en_token, _ = _register_student(
        client, email="eng_med_zuno@student.pk", medium="english", preferred_language="english"
    )
    dc_en = client.get("/api/v1/activities/daily-challenge", headers=_auth(en_token))
    assert dc_en.status_code == 200
    assert dc_en.json()["language"] == "english"
    assert "Daily Learning Challenge" in dc_en.json()["title"]

    math_en = client.post(
        "/api/v1/activities/funzone/start",
        headers=_auth(en_token),
        json={"mode": "math_puzzle", "difficulty": "medium"},
    )
    assert math_en.status_code == 201
    assert math_en.json()["language"] == "english"
    assert any("equation" in it["prompt"].lower() or "matrix" in it["prompt"].lower() for it in math_en.json()["items"])


def test_strict_book_based_quiz_generation_refuses_unindexed_content(client: TestClient) -> None:
    # Scenario C: Unindexed subject/chapter MUST refuse to fabricate random fallback questions
    token, meta = _register_student(
        client, email="strict_book_quiz@student.pk", medium="english", preferred_language="english"
    )
    refusal = client.post(
        "/api/v1/practice/generate",
        headers=_auth(token),
        json={
            "subject_id": meta["physics"]["id"],
            "question_type": "mcq",
            "difficulty": "medium",
            "language": "english",
            "question_count": 3,
        },
    )
    assert refusal.status_code == 404, refusal.text
    assert "No verified textbook content is available for this chapter yet" in refusal.json()["detail"]

    # Now upload, publish, and index an approved Physics textbook and verify strict book-based quiz succeeds
    client.cookies.clear()
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@smartstudy.pk", "password": "AdminPass123!", "client_type": "mobile"},
    )
    assert admin_login.status_code == 200
    admin_token = admin_login.json()["access_token"]

    pdf_bytes = make_text_pdf_bytes(
        [
            (
                "Chapter 3: Dynamics\n"
                "Force is defined as an agency that changes or tends to change the state of rest or uniform motion of a body.\n"
                "Newton's Second Law states that net force produces acceleration proportional to the force F = ma.\n"
                "Momentum is defined as the product of mass and velocity of a moving body p = mv.\n"
                "Inertia is defined as the property of a body by virtue of which it resists any change in its state of rest or motion."
            )
        ]
    )
    up = client.post(
        "/api/v1/admin/books",
        headers=_auth(admin_token),
        data={
            "title": "Physics 9 PTB Strict Test",
            "board_id": meta["board"]["id"],
            "class_id": meta["cls"]["id"],
            "subject_id": meta["physics"]["id"],
            "academic_session_id": meta["session"]["id"],
            "language": "english",
            "copyright_status": "official_open",
        },
        files={"file": ("phys9_strict.pdf", pdf_bytes, "application/pdf")},
    )
    assert up.status_code == 201, up.text
    book_id = up.json()["id"]

    pub = client.post(f"/api/v1/admin/books/{book_id}/publish", headers=_auth(admin_token))
    assert pub.status_code == 200, pub.text

    idx = client.post(
        f"/api/v1/admin/ai-knowledge-base/resources/{book_id}/index",
        headers=_auth(admin_token),
        json={"resource_type": "book", "force_reprocess": True},
    )
    assert idx.status_code in (200, 201, 202), idx.text

    gen = client.post(
        "/api/v1/practice/generate",
        headers=_auth(token),
        json={
            "subject_id": meta["physics"]["id"],
            "question_type": "mcq",
            "difficulty": "medium",
            "language": "english",
            "question_count": 3,
        },
    )
    assert gen.status_code == 201, gen.text
    data = gen.json()
    assert len(data["questions"]) >= 1
    assert all(q["source_type"] == "ai_generated" for q in data["questions"])


def test_zuno_ai_tutor_responds_in_urdu_for_general_and_out_of_book_questions(
    client: TestClient,
) -> None:
    ur_token, meta = _register_student(
        client, email="urdu_chatbot_zuno@student.pk", medium="urdu", preferred_language="urdu"
    )
    conv = client.post(
        "/api/v1/ai-tutor/conversations",
        headers=_auth(ur_token),
        json={
            "subject_id": meta["physics"]["id"],
            "preferred_language": "urdu",
        },
    )
    assert conv.status_code == 201, conv.text
    conv_id = conv.json()["id"]

    # Ask an out-of-book general question in English while Urdu is selected -> MUST answer in Urdu script!
    msg1 = client.post(
        f"/api/v1/ai-tutor/conversations/{conv_id}/messages",
        headers=_auth(ur_token),
        json={
            "content": "What is gravity and solar system?",
            "language": "urdu",
            "tutor_mode": "explain",
            "subject_id": meta["physics"]["id"],
        },
    )
    assert msg1.status_code == 201, msg1.text
    ans1 = msg1.json()["assistant_message"]
    assert ans1["response_language"] == "urdu"
    assert any("\u0600" <= ch <= "\u06FF" for ch in ans1["content"]), ans1["content"]

    # Ask an open-ended general question not in any textbook -> MUST reply like a chatbot in Urdu script!
    msg2 = client.post(
        f"/api/v1/ai-tutor/conversations/{conv_id}/messages",
        headers=_auth(ur_token),
        json={
            "content": "مجھے امتحان کی تیاری کے طریقے بتائیں",
            "language": "urdu",
            "tutor_mode": "explain",
            "subject_id": meta["physics"]["id"],
        },
    )
    assert msg2.status_code == 201, msg2.text
    ans2 = msg2.json()["assistant_message"]
    assert ans2["response_language"] == "urdu"
    assert "بورڈ" in ans2["content"] or "زونو" in ans2["content"]

