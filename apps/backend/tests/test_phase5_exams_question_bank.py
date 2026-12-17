from __future__ import annotations

from datetime import timedelta
import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import utc_now
from app.models.assessment import (
    AttemptStatus,
    PastPaperProcessingStatus,
    Question,
    QuizAttempt,
    VerificationStatus,
)
from app.models.planner import StudyPlanTask
from tests.test_phase4_ai_tutor_rag import make_text_pdf_bytes


def _login(client: TestClient, email: str, password: str) -> str:
    client.cookies.clear()
    res = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password, "client_type": "mobile"},
    )
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register_and_onboard_student(
    client: TestClient,
    *,
    email: str,
    full_name: str = "Ayesha Tariq",
) -> tuple[str, dict]:
    client.cookies.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": full_name,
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
    board = next((b for b in boards if "lahore" in b["name"].lower()), boards[0])
    cls9 = next((c for c in classes if "9" in c["name"]), classes[0])
    sess = sessions[0]
    subjects = client.get(
        "/api/v1/academics/subjects", params={"class_id": cls9["id"]}
    ).json()
    math_subj = next((s for s in subjects if "math" in s["name"].lower()), subjects[0])
    phys_subj = next(
        (s for s in subjects if "phys" in s["name"].lower()),
        subjects[1] if len(subjects) > 1 else subjects[0],
    )
    subject_ids = list(dict.fromkeys([math_subj["id"], phys_subj["id"]]))

    onb = client.post(
        "/api/v1/students/onboarding",
        headers=_auth_header(token),
        json={
            "board_id": board["id"],
            "class_id": cls9["id"],
            "academic_session_id": sess["id"],
            "subject_ids": subject_ids,
            "medium": "english",
            "preferred_language": "english",
            "daily_study_minutes": 120,
            "target_exam_year": 2027,
        },
    )
    assert onb.status_code in (200, 201), onb.text
    return token, {
        "board": board,
        "cls": cls9,
        "session": sess,
        "math": math_subj,
        "physics": phys_subj,
    }


def _seed_math_book_chapter_and_topics(
    client: TestClient, admin_token: str, meta: dict
) -> dict:
    book_pdf = make_text_pdf_bytes(
        [
            (
                "Chapter 1: Quadratic Equations\n"
                "Quadratic Equation is defined as an equation of the form ax^2 + bx + c = 0 where a is not equal to zero.\n"
                "Discriminant is defined as D = b^2 - 4ac which determines the nature of roots.\n"
                "Quadratic Formula is defined as x = (-b +/- sqrt(b^2 - 4ac)) / 2a.\n"
                "Factorization is a method of solving quadratic equations by splitting the middle term."
            ),
            (
                "Chapter 2: Matrices and Determinants\n"
                "Matrix is defined as a rectangular array of numbers enclosed in brackets.\n"
                "Determinant is defined as ad - bc for a 2 by 2 square matrix."
            ),
        ]
    )
    up = client.post(
        "/api/v1/admin/books",
        headers=_auth_header(admin_token),
        data={
            "title": "Mathematics 9 Punjab Textbook",
            "board_id": meta["board"]["id"],
            "class_id": meta["cls"]["id"],
            "subject_id": meta["math"]["id"],
            "academic_session_id": meta["session"]["id"],
            "language": "english",
            "copyright_status": "official_open",
        },
        files={"file": ("math9.pdf", book_pdf, "application/pdf")},
    )
    assert up.status_code == 201, up.text
    book = up.json()

    ch1 = client.post(
        "/api/v1/admin/chapters",
        headers=_auth_header(admin_token),
        json={
            "book_id": book["id"],
            "title": "Quadratic Equations",
            "chapter_number": "1",
            "start_page": 1,
            "end_page": 1,
            "display_order": 1,
        },
    )
    assert ch1.status_code == 201, ch1.text
    chapter1 = ch1.json()

    ch2 = client.post(
        "/api/v1/admin/chapters",
        headers=_auth_header(admin_token),
        json={
            "book_id": book["id"],
            "title": "Matrices and Determinants",
            "chapter_number": "2",
            "start_page": 2,
            "end_page": 2,
            "display_order": 2,
        },
    )
    assert ch2.status_code == 201, ch2.text
    chapter2 = ch2.json()

    pub = client.post(
        f"/api/v1/admin/books/{book['id']}/publish",
        headers=_auth_header(admin_token),
    )
    assert pub.status_code == 200, pub.text

    t1 = client.post(
        "/api/v1/admin/topics",
        headers=_auth_header(admin_token),
        json={
            "subject_id": meta["math"]["id"],
            "chapter_id": chapter1["id"],
            "topic_name": "Quadratic Formula and Discriminant",
            "description": "Quadratic equation roots, discriminant b^2 - 4ac, factorization",
            "display_order": 1,
        },
    )
    assert t1.status_code == 201, t1.text

    t2 = client.post(
        "/api/v1/admin/topics",
        headers=_auth_header(admin_token),
        json={
            "subject_id": meta["math"]["id"],
            "chapter_id": chapter2["id"],
            "topic_name": "Matrix Determinants",
            "description": "Square matrix determinant ad - bc and inverse",
            "display_order": 1,
        },
    )
    assert t2.status_code == 201, t2.text

    return {
        "book": book,
        "chapter1": chapter1,
        "chapter2": chapter2,
        "topic_quad": t1.json(),
        "topic_mat": t2.json(),
    }


def _upload_and_publish_past_paper(
    client: TestClient,
    admin_token: str,
    meta: dict,
    *,
    title: str,
    exam_year: int,
    pages_text: list[str],
    publish: bool = True,
) -> dict:
    pdf_bytes = make_text_pdf_bytes(pages_text)
    res = client.post(
        "/api/v1/admin/past-papers",
        headers=_auth_header(admin_token),
        data={
            "title": title,
            "board_id": meta["board"]["id"],
            "class_id": meta["cls"]["id"],
            "subject_id": meta["math"]["id"],
            "exam_year": str(exam_year),
            "exam_type": "annual",
            "paper_type": "combined",
            "language": "english",
            "copyright_status": "official_open",
        },
        files={"file": (f"math_{exam_year}.pdf", pdf_bytes, "application/pdf")},
    )
    assert res.status_code == 201, res.text
    paper = res.json()
    if publish:
        pub = client.post(
            f"/api/v1/admin/past-papers/{paper['id']}/publish",
            headers=_auth_header(admin_token),
        )
        assert pub.status_code == 200, pub.text
        paper = pub.json()
    return paper


def test_past_paper_extraction_review_and_deduplication(
    client: TestClient, db_session: Session
) -> None:
    admin_token = _login(client, "admin@smartstudy.pk", "AdminPass123!")
    _, meta = _register_and_onboard_student(client, email="p5_extract@student.pk")
    seeded = _seed_math_book_chapter_and_topics(client, admin_token, meta)

    # 1. Unpublished past paper must NOT be processed
    draft_paper = _upload_and_publish_past_paper(
        client,
        admin_token,
        meta,
        title="BISE Lahore Math 2022 Draft",
        exam_year=2022,
        pages_text=["1. Define quadratic equation. [2]"],
        publish=False,
    )
    draft_proc = client.post(
        f"/api/v1/admin/past-papers/{draft_paper['id']}/process",
        headers=_auth_header(admin_token),
    )
    assert draft_proc.status_code == 400

    # 2. Publish 2023 & 2024 past papers sharing an identical repeated question + diagram question
    paper_2023 = _upload_and_publish_past_paper(
        client,
        admin_token,
        meta,
        title="BISE Lahore Mathematics 2023 Annual",
        exam_year=2023,
        pages_text=[
            (
                "Board of Intermediate and Secondary Education Lahore\n"
                "Time Allowed: 2 Hours\n"
                "Total Marks: 75\n"
                "Section A - Objective\n"
                "1. The discriminant of quadratic equation ax^2 + bx + c = 0 is: [1]\n"
                "(A) b^2 - 4ac\n"
                "(B) b^2 + 4ac\n"
                "(C) 4ac - b^2\n"
                "(D) b - 4ac\n"
                "2. A square matrix with determinant equal to zero is called: [1]\n"
                "(A) Singular matrix (B) Identity matrix (C) Scalar matrix (D) Diagonal matrix\n"
            ),
            (
                "Section B - Short Questions\n"
                "3. Define quadratic formula and write its standard form. (2 marks)\n"
                "4. Using the graph shown in the diagram below, identify the vertex of the parabola. (2 marks)\n"
                "Section C - Long Questions\n"
                "5. Derive the quadratic formula by completing the square method. [5]\n"
            ),
        ],
    )

    proc23 = client.post(
        f"/api/v1/admin/past-papers/{paper_2023['id']}/process",
        headers=_auth_header(admin_token),
    )
    assert proc23.status_code == 202, proc23.text

    st23 = client.get(
        f"/api/v1/admin/past-papers/{paper_2023['id']}/processing-status",
        headers=_auth_header(admin_token),
    )
    assert st23.status_code == 200
    st23_body = st23.json()
    assert st23_body["status"] == PastPaperProcessingStatus.NEEDS_REVIEW.value
    assert st23_body["total_pages"] == 2
    assert st23_body["extracted_questions_count"] == 5
    assert st23_body["verified_questions_count"] == 0  # NEVER auto-verified!

    extracted23 = client.get(
        f"/api/v1/admin/past-papers/{paper_2023['id']}/extracted-questions",
        headers=_auth_header(admin_token),
    ).json()
    assert len(extracted23) == 5
    assert all(q["verification_status"] == "pending" for q in extracted23)

    # Check MCQ extraction, page preservation, diagram detection, and suggested syllabus mapping
    disc_q = next(q for q in extracted23 if "discriminant" in q["question_text"].lower())
    assert disc_q["question_type"] == "mcq"
    assert len(disc_q["options"]) == 4
    assert disc_q["source_page"] == 1
    assert disc_q["marks"] == 1.0
    assert disc_q["suggested_topic_id"] == seeded["topic_quad"]["id"]
    assert disc_q["topic_id"] is None  # Admin hasn't verified yet!

    diagram_q = next(q for q in extracted23 if "diagram" in q["question_text"].lower())
    assert diagram_q["has_diagram"] is True
    assert diagram_q["diagram_note"] is not None
    assert diagram_q["source_page"] == 2

    long_q = next(q for q in extracted23 if "completing the square" in q["question_text"].lower())
    assert long_q["question_type"] == "long_answer"
    assert long_q["marks"] == 5.0

    # 3. Upload & process 2024 paper containing the EXACT same discriminant MCQ -> must deduplicate via question_sources!
    paper_2024 = _upload_and_publish_past_paper(
        client,
        admin_token,
        meta,
        title="BISE Lahore Mathematics 2024 Annual",
        exam_year=2024,
        pages_text=[
            (
                "Section A - Objective\n"
                "1. The discriminant of quadratic equation ax^2 + bx + c = 0 is: [1]\n"
                "(A) b^2 - 4ac\n"
                "(B) b^2 + 4ac\n"
                "(C) 4ac - b^2\n"
                "(D) b - 4ac\n"
                "Section B - Short Questions\n"
                "2. Find the determinant of a 2x2 matrix with entries 3, 2, 1, 4.\n"
            )
        ],
    )
    proc24 = client.post(
        f"/api/v1/admin/past-papers/{paper_2024['id']}/process",
        headers=_auth_header(admin_token),
    )
    assert proc24.status_code == 202

    refreshed_disc = client.get(
        f"/api/v1/admin/questions/{disc_q['id']}",
        headers=_auth_header(admin_token),
    ).json()
    linked_years = sorted(s["exam_year"] for s in refreshed_disc["sources"])
    assert linked_years == [2023, 2024]

    # Admin dashboard reflects both processed papers awaiting review
    dash = client.get(
        "/api/v1/admin/past-papers/analysis-dashboard",
        headers=_auth_header(admin_token),
    ).json()
    assert dash["processed_papers"] >= 2
    assert dash["awaiting_review_papers"] >= 2


def test_question_bank_verification_historical_analysis_and_rbac(
    client: TestClient,
) -> None:
    admin_token = _login(client, "admin@smartstudy.pk", "AdminPass123!")
    student_token, meta = _register_and_onboard_student(client, email="p5_bank@student.pk")
    seeded = _seed_math_book_chapter_and_topics(client, admin_token, meta)

    # RBAC check: student cannot access admin endpoints; unauthenticated gets 401
    client.cookies.clear()
    assert client.get("/api/v1/admin/questions").status_code == 401
    assert (
        client.get(
            "/api/v1/admin/questions", headers=_auth_header(student_token)
        ).status_code
        == 403
    )

    # Reject claiming past_paper source without a real source_paper_id
    bad_source = client.post(
        "/api/v1/admin/questions",
        headers=_auth_header(admin_token),
        json={
            "board_id": meta["board"]["id"],
            "class_id": meta["cls"]["id"],
            "subject_id": meta["math"]["id"],
            "question_text": "Fake past paper claim without paper ID",
            "question_type": "short_answer",
            "source_type": "past_paper",
        },
    )
    assert bad_source.status_code == 422

    # Upload 2 past papers & link verified questions with accurate & missing marks
    p2023 = _upload_and_publish_past_paper(
        client,
        admin_token,
        meta,
        title="Math Annual 2023",
        exam_year=2023,
        pages_text=["1. Solve quadratic equation by factorization. [2]"],
    )
    p2024 = _upload_and_publish_past_paper(
        client,
        admin_token,
        meta,
        title="Math Annual 2024",
        exam_year=2024,
        pages_text=["1. Write quadratic formula."],
    )

    # Create MCQ initially PENDING without correct option -> verifying MUST fail (400)
    q_mcq = client.post(
        "/api/v1/admin/questions",
        headers=_auth_header(admin_token),
        json={
            "board_id": meta["board"]["id"],
            "class_id": meta["cls"]["id"],
            "subject_id": meta["math"]["id"],
            "chapter_id": seeded["chapter1"]["id"],
            "topic_id": seeded["topic_quad"]["id"],
            "question_text": "If discriminant b^2 - 4ac = 0, the roots are:",
            "question_type": "mcq",
            "marks": 1,
            "explanation": "When D = 0, both roots are real and equal.",
            "source_type": "past_paper",
            "source_paper_id": p2023["id"],
            "source_year": 2023,
            "verification_status": "pending",
            "options": [
                {"option_label": "A", "option_text": "Real and equal", "display_order": 0, "is_correct": False},
                {"option_label": "B", "option_text": "Imaginary", "display_order": 1, "is_correct": False},
                {"option_label": "C", "option_text": "Irrational", "display_order": 2, "is_correct": False},
                {"option_label": "D", "option_text": "Undefined", "display_order": 3, "is_correct": False},
            ],
        },
    ).json()

    # Pending question MUST NOT appear in student question bank or past paper analysis!
    stu_before = client.get(
        "/api/v1/questions", headers=_auth_header(student_token)
    ).json()
    assert stu_before["total"] == 0

    fail_ver = client.post(
        f"/api/v1/admin/questions/{q_mcq['id']}/verify",
        headers=_auth_header(admin_token),
    )
    assert fail_ver.status_code == 400

    # Mark Option A as correct, then verify + attach 2024 paper source too
    upd = client.patch(
        f"/api/v1/admin/questions/{q_mcq['id']}",
        headers=_auth_header(admin_token),
        json={
            "options": [
                {"option_label": "A", "option_text": "Real and equal", "display_order": 0, "is_correct": True},
                {"option_label": "B", "option_text": "Imaginary", "display_order": 1, "is_correct": False},
                {"option_label": "C", "option_text": "Irrational", "display_order": 2, "is_correct": False},
                {"option_label": "D", "option_text": "Undefined", "display_order": 3, "is_correct": False},
            ]
        },
    )
    assert upd.status_code == 200
    ver = client.post(
        f"/api/v1/admin/questions/{q_mcq['id']}/verify",
        headers=_auth_header(admin_token),
    )
    assert ver.status_code == 200
    assert ver.json()["verification_status"] == "verified"

    attach = client.post(
        f"/api/v1/admin/questions/{q_mcq['id']}/sources",
        headers=_auth_header(admin_token),
        json={"past_paper_id": p2024["id"], "exam_year": 2024, "source_question_number": "Q1", "marks": 1},
    )
    assert attach.status_code == 200

    # Add a verified question on Matrix Determinants WITHOUT marks (marks=None) in 2024 paper
    q_mat = client.post(
        "/api/v1/admin/questions",
        headers=_auth_header(admin_token),
        json={
            "board_id": meta["board"]["id"],
            "class_id": meta["cls"]["id"],
            "subject_id": meta["math"]["id"],
            "chapter_id": seeded["chapter2"]["id"],
            "topic_id": seeded["topic_mat"]["id"],
            "question_text": "Define singular matrix.",
            "question_type": "short_answer",
            "marks": None,
            "source_type": "past_paper",
            "source_paper_id": p2024["id"],
            "source_year": 2024,
            "verification_status": "verified",
        },
    )
    assert q_mat.status_code == 201

    # Student-safe question bank returns verified questions WITHOUT leaking is_correct!
    stu_after = client.get(
        "/api/v1/questions", headers=_auth_header(student_token)
    ).json()
    assert stu_after["total"] == 2
    mcq_item = next(i for i in stu_after["items"] if i["question_type"] == "mcq")
    assert all("is_correct" not in opt for opt in mcq_item["options"])
    assert "correct_answer" not in mcq_item

    # Historical Past Paper Analysis accuracy checks
    overview = client.get(
        "/api/v1/past-paper-analysis/overview",
        headers=_auth_header(student_token),
        params={"subject_id": meta["math"]["id"]},
    ).json()
    assert overview["papers_analyzed"] == 2  # DISTINCT papers (2023, 2024)
    assert overview["verified_questions_analyzed"] == 3  # 2 occurrences of quad + 1 matrix
    assert overview["year_from"] == 2023
    assert overview["year_to"] == 2024
    assert "does not guarantee" in overview["accuracy_disclaimer"].lower()
    assert overview["data_limitation_note"] is not None  # < 3 papers analyzed!

    quad_freq = next(t for t in overview["top_topics"] if t["topic_id"] == seeded["topic_quad"]["id"])
    assert quad_freq["appearances"] == 2
    assert quad_freq["papers_with_topic"] == 2
    assert quad_freq["paper_coverage_percentage"] == 100.0
    assert quad_freq["years_found"] == [2023, 2024]
    assert quad_freq["total_verified_marks"] == 2.0
    assert quad_freq["average_marks_per_paper"] == 1.0

    mat_freq = next(t for t in overview["top_topics"] if t["topic_id"] == seeded["topic_mat"]["id"])
    assert mat_freq["total_verified_marks"] is None  # Never invents 0 marks when missing!
    assert mat_freq["average_marks_per_paper"] is None


def test_practice_quiz_scoring_ai_generation_and_analytics_thresholds(
    client: TestClient, db_session: Session
) -> None:
    admin_token = _login(client, "admin@smartstudy.pk", "AdminPass123!")
    student_token, meta = _register_and_onboard_student(client, email="p5_quiz@student.pk")
    seeded = _seed_math_book_chapter_and_topics(client, admin_token, meta)

    # Index the textbook in Phase 4 AI KB so RAG AI Practice Generation has real textbook chunks!
    idx_res = client.post(
        f"/api/v1/admin/ai-knowledge-base/resources/{seeded['book']['id']}/index",
        headers=_auth_header(admin_token),
    )
    assert idx_res.status_code == 202, idx_res.text

    # Create 4 verified MCQs: 3 in topic_quad and 1 in topic_mat
    created_qs = []
    specs = [
        (seeded["chapter1"]["id"], seeded["topic_quad"]["id"], "Standard form of quadratic equation is:", "ax^2 + bx + c = 0"),
        (seeded["chapter1"]["id"], seeded["topic_quad"]["id"], "Number of roots of a quadratic equation is:", "2"),
        (seeded["chapter1"]["id"], seeded["topic_quad"]["id"], "Discriminant formula is:", "b^2 - 4ac"),
        (seeded["chapter2"]["id"], seeded["topic_mat"]["id"], "Determinant of [[2,0],[0,3]] is:", "6"),
    ]
    for ch_id, t_id, stem, correct_txt in specs:
        res = client.post(
            "/api/v1/admin/questions",
            headers=_auth_header(admin_token),
            json={
                "board_id": meta["board"]["id"],
                "class_id": meta["cls"]["id"],
                "subject_id": meta["math"]["id"],
                "chapter_id": ch_id,
                "topic_id": t_id,
                "question_text": stem,
                "question_type": "mcq",
                "marks": 1,
                "explanation": f"Verified explanation: {correct_txt}",
                "source_type": "admin_created",
                "source_book_id": seeded["book"]["id"],
                "source_page": 1,
                "verification_status": "verified",
                "options": [
                    {"option_label": "A", "option_text": correct_txt, "display_order": 0, "is_correct": True},
                    {"option_label": "B", "option_text": "Wrong Option 1", "display_order": 1, "is_correct": False},
                    {"option_label": "C", "option_text": "Wrong Option 2", "display_order": 2, "is_correct": False},
                    {"option_label": "D", "option_text": "Wrong Option 3", "display_order": 3, "is_correct": False},
                ],
            },
        )
        assert res.status_code == 201, res.text
        created_qs.append(res.json())

    # Admin creates & publishes a chapter quiz
    quiz_res = client.post(
        "/api/v1/admin/quizzes",
        headers=_auth_header(admin_token),
        json={
            "title": "Math Chapter 1-2 Mixed MCQ Quiz",
            "board_id": meta["board"]["id"],
            "class_id": meta["cls"]["id"],
            "subject_id": meta["math"]["id"],
            "quiz_type": "chapter_quiz",
            "questions": [{"question_id": q["id"], "display_order": i, "marks": 1} for i, q in enumerate(created_qs)],
        },
    )
    assert quiz_res.status_code == 201, quiz_res.text
    quiz = quiz_res.json()
    pub = client.post(
        f"/api/v1/admin/quizzes/{quiz['id']}/publish",
        headers=_auth_header(admin_token),
    )
    assert pub.status_code == 200
    assert pub.json()["status"] == "published"

    # Student starts quiz attempt -> STRICT answer-key stripping check
    start_res = client.post(
        "/api/v1/practice/start",
        headers=_auth_header(student_token),
        json={"subject_id": meta["math"]["id"], "quiz_id": quiz["id"], "shuffle_questions": False, "shuffle_options": False},
    )
    assert start_res.status_code == 201, start_res.text
    attempt = start_res.json()
    assert len(attempt["questions"]) == 4
    for q_item in attempt["questions"]:
        assert "correct_answer" not in q_item
        assert "explanation" not in q_item
        assert all("is_correct" not in o for o in q_item["options"])

    # Cannot inspect results BEFORE submission!
    premature_result = client.get(
        f"/api/v1/practice/{attempt['attempt_id']}/result",
        headers=_auth_header(student_token),
    )
    assert premature_result.status_code == 400

    # Answer: 1 right & 2 wrong on topic_quad (33.3% across 3 attempts -> WEAK),
    # and 0 right & 1 wrong on topic_mat (0% across 1 attempt -> INSUFFICIENT_ATTEMPTS, NOT WEAK!)
    for idx, q_item in enumerate(attempt["questions"]):
        pick_opt = q_item["options"][0]["id"] if idx == 0 else q_item["options"][1]["id"]
        sv = client.post(
            f"/api/v1/practice/{attempt['attempt_id']}/answers",
            headers=_auth_header(student_token),
            json={
                "question_id": q_item["question_id"],
                "selected_option_id": pick_opt,
                "is_marked_for_review": idx == 1,
                "time_spent_seconds": 12,
            },
        )
        assert sv.status_code == 200, sv.text

    # Submit -> server-side scoring
    sub = client.post(
        f"/api/v1/practice/{attempt['attempt_id']}/submit",
        headers=_auth_header(student_token),
    )
    assert sub.status_code == 200, sub.text
    result = sub.json()
    assert result["correct_answers"] == 1
    assert result["incorrect_answers"] == 3
    assert result["obtained_marks"] == 1.0
    assert result["total_marks"] == 4.0
    assert result["percentage"] == 25.0
    assert result["mcq_accuracy_percentage"] == 25.0
    assert result["questions"][0]["explanation"] is not None
    assert result["questions"][0]["source_book_id"] == seeded["book"]["id"]

    # Duplicate submission MUST be blocked with 409 Conflict!
    dup = client.post(
        f"/api/v1/practice/{attempt['attempt_id']}/submit",
        headers=_auth_header(student_token),
    )
    assert dup.status_code == 409

    # Weak topic threshold verification!
    topics_perf = client.get(
        "/api/v1/assessment/topics", headers=_auth_header(student_token)
    ).json()
    quad_tp = next(t for t in topics_perf if t["topic_id"] == seeded["topic_quad"]["id"])
    mat_tp = next(t for t in topics_perf if t["topic_id"] == seeded["topic_mat"]["id"])
    assert quad_tp["total_attempted"] == 3
    assert quad_tp["classification"] == "weak"  # >= 3 attempts and < 60%
    assert mat_tp["total_attempted"] == 1
    assert mat_tp["classification"] == "insufficient_attempts"  # NEVER labeled weak on 1 attempt!

    # Schedule revision task into Phase 3 Study Planner (and verify deduplication!)
    sched1 = client.post(
        "/api/v1/assessment/recommendations/schedule-task",
        headers=_auth_header(student_token),
        json={
            "subject_id": meta["math"]["id"],
            "chapter_id": seeded["chapter1"]["id"],
            "topic_name": seeded["topic_quad"]["topic_name"],
            "task_type": "revision",
            "estimated_duration_minutes": 30,
        },
    )
    assert sched1.status_code == 200, sched1.text
    assert sched1.json()["created"] is True

    sched2 = client.post(
        "/api/v1/assessment/recommendations/schedule-task",
        headers=_auth_header(student_token),
        json={
            "subject_id": meta["math"]["id"],
            "chapter_id": seeded["chapter1"]["id"],
            "topic_name": seeded["topic_quad"]["topic_name"],
            "task_type": "revision",
            "estimated_duration_minutes": 30,
        },
    )
    assert sched2.status_code == 200
    assert sched2.json()["created"] is False  # Deduplicated!
    assert sched2.json()["task_id"] == sched1.json()["task_id"]

    # RAG-based AI Practice Generation -> clearly labeled 'ai_generated' & PENDING in bank!
    ai_gen = client.post(
        "/api/v1/practice/generate",
        headers=_auth_header(student_token),
        json={
            "subject_id": meta["math"]["id"],
            "chapter_id": seeded["chapter1"]["id"],
            "question_type": "mcq",
            "difficulty": "medium",
            "language": "english",
            "question_count": 3,
        },
    )
    assert ai_gen.status_code == 201, ai_gen.text
    ai_attempt = ai_gen.json()
    assert ai_attempt["attempt_type"] == "ai_generated_practice"
    assert len(ai_attempt["questions"]) >= 1
    assert all(q["source_type"] == "ai_generated" for q in ai_attempt["questions"])

    # Verify AI-generated questions stay PENDING until admin verifies!
    ai_q_id = uuid.UUID(ai_attempt["questions"][0]["question_id"])
    db_q = db_session.get(Question, ai_q_id)
    assert db_q is not None
    assert db_q.verification_status == VerificationStatus.PENDING


def test_mock_exam_timer_expiration_subjective_and_student_isolation(
    client: TestClient, db_session: Session
) -> None:
    admin_token = _login(client, "admin@smartstudy.pk", "AdminPass123!")
    student1_token, meta = _register_and_onboard_student(client, email="p5_mock1@student.pk")
    student2_token, _ = _register_and_onboard_student(
        client, email="p5_mock2@student.pk", full_name="Bilal Hassan"
    )
    seeded = _seed_math_book_chapter_and_topics(client, admin_token, meta)

    # Seed 1 verified MCQ + 1 verified Short Answer question
    client.post(
        "/api/v1/admin/questions",
        headers=_auth_header(admin_token),
        json={
            "board_id": meta["board"]["id"],
            "class_id": meta["cls"]["id"],
            "subject_id": meta["math"]["id"],
            "chapter_id": seeded["chapter1"]["id"],
            "topic_id": seeded["topic_quad"]["id"],
            "question_text": "Roots of x^2 - 9 = 0 are:",
            "question_type": "mcq",
            "marks": 1,
            "source_type": "admin_created",
            "verification_status": "verified",
            "options": [
                {"option_label": "A", "option_text": "+3 and -3", "display_order": 0, "is_correct": True},
                {"option_label": "B", "option_text": "9 and 0", "display_order": 1, "is_correct": False},
                {"option_label": "C", "option_text": "3 only", "display_order": 2, "is_correct": False},
                {"option_label": "D", "option_text": "-9 only", "display_order": 3, "is_correct": False},
            ],
        },
    )
    client.post(
        "/api/v1/admin/questions",
        headers=_auth_header(admin_token),
        json={
            "board_id": meta["board"]["id"],
            "class_id": meta["cls"]["id"],
            "subject_id": meta["math"]["id"],
            "chapter_id": seeded["chapter1"]["id"],
            "topic_id": seeded["topic_quad"]["id"],
            "question_text": "Explain how the discriminant determines the nature of quadratic roots.",
            "question_type": "short_answer",
            "marks": 2,
            "correct_answer": "If D > 0 roots are real and distinct; D = 0 roots are real and equal; D < 0 roots are complex.",
            "source_type": "admin_created",
            "verification_status": "verified",
        },
    )

    # Start dynamic timed mock exam
    start = client.post(
        "/api/v1/mock-tests/start",
        headers=_auth_header(student1_token),
        json={
            "subject_id": meta["math"]["id"],
            "mcq_count": 1,
            "short_count": 1,
            "long_count": 0,
            "duration_minutes": 15,
            "shuffle_options": False,
        },
    )
    assert start.status_code == 201, start.text
    mock_att = start.json()
    assert mock_att["is_timed"] is True
    assert mock_att["remaining_seconds"] is not None
    assert len(mock_att["questions"]) == 2

    mcq_q = next(q for q in mock_att["questions"] if q["question_type"] == "mcq")
    short_q = next(q for q in mock_att["questions"] if q["question_type"] == "short_answer")

    # Save answers while within timer
    assert (
        client.post(
            f"/api/v1/mock-tests/{mock_att['attempt_id']}/answers",
            headers=_auth_header(student1_token),
            json={"question_id": mcq_q["question_id"], "selected_option_id": mcq_q["options"][0]["id"]},
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/mock-tests/{mock_att['attempt_id']}/answers",
            headers=_auth_header(student1_token),
            json={
                "question_id": short_q["question_id"],
                "answer_text": "When discriminant is zero, roots are real and equal.",
            },
        ).status_code
        == 200
    )

    # Cross-student isolation: student2 CANNOT read or submit student1's mock exam (404)
    assert (
        client.get(
            f"/api/v1/mock-tests/{mock_att['attempt_id']}",
            headers=_auth_header(student2_token),
        ).status_code
        == 404
    )

    # Simulate server-side timer expiration (expires_at moved 2 minutes into the past)
    db_att = db_session.get(QuizAttempt, uuid.UUID(mock_att["attempt_id"]))
    assert db_att is not None
    db_att.expires_at = utc_now() - timedelta(minutes=2)
    db_session.commit()

    # Attempting to save another answer after server expiration MUST reject (409) & auto-finalize as EXPIRED!
    late_save = client.post(
        f"/api/v1/mock-tests/{mock_att['attempt_id']}/answers",
        headers=_auth_header(student1_token),
        json={"question_id": mcq_q["question_id"], "selected_option_id": mcq_q["options"][1]["id"]},
    )
    assert late_save.status_code == 409

    # Result reflects EXPIRED status, authoritative objective score (1/1), and preserved subjective response + reference guide!
    res = client.get(
        f"/api/v1/mock-tests/{mock_att['attempt_id']}/result",
        headers=_auth_header(student1_token),
    )
    assert res.status_code == 200, res.text
    res_body = res.json()
    assert res_body["status"] == AttemptStatus.EXPIRED.value
    assert res_body["objective_obtained_marks"] == 1.0
    assert res_body["objective_total_marks"] == 1.0
    assert res_body["has_subjective_questions"] is True
    short_rev = next(q for q in res_body["questions"] if q["question_type"] == "short_answer")
    assert short_rev["is_correct"] is None  # Subjective never claims authoritative auto-marking!
    assert "real and equal" in (short_rev["answer_text"] or "").lower()
    assert short_rev["correct_answer_guide"] is not None

    # Student 2 still cannot view student 1's result
    assert (
        client.get(
            f"/api/v1/mock-tests/{mock_att['attempt_id']}/result",
            headers=_auth_header(student2_token),
        ).status_code
        == 404
    )
