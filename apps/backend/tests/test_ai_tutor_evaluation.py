"""Part 5 — 32-Question Automated AI Tutor RAG Evaluation Benchmark Suite."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.ai.evaluation import (
    DEFAULT_EVALUATION_DATASET,
    evaluate_response,
    summarize_evaluation,
)
from tests.test_phase4_ai_tutor_rag import make_text_pdf_bytes


def _login_bearer(client: TestClient, email: str, password: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
        headers={"X-Client-Type": "mobile"},
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _upload_publish_index_book(
    client: TestClient,
    *,
    admin_hdrs: dict[str, str],
    board_id: str,
    class_id: str,
    subject_id: str,
    session_id: str,
    title: str,
    pages: list[str],
    chapters: list[tuple[str, str, int, int]],
) -> str:
    pdf_bytes = make_text_pdf_bytes(pages)
    up = client.post(
        "/api/v1/admin/books",
        data={
            "title": title,
            "board_id": board_id,
            "class_id": class_id,
            "subject_id": subject_id,
            "academic_session_id": session_id,
            "language": "english",
            "publisher": "PCTB",
            "source_name": "PCTB Evaluation Corpus",
            "copyright_status": "official_open",
        },
        files={"file": (f"{title.lower().replace(' ', '_')}.pdf", pdf_bytes, "application/pdf")},
        headers=admin_hdrs,
    )
    assert up.status_code == 201, up.text
    book_id = up.json()["id"]

    for idx, (ch_num, ch_title, p_start, p_end) in enumerate(chapters, start=1):
        ch = client.post(
            "/api/v1/admin/chapters",
            json={
                "book_id": book_id,
                "chapter_number": ch_num,
                "title": ch_title,
                "start_page": p_start,
                "end_page": p_end,
                "display_order": idx,
            },
            headers=admin_hdrs,
        )
        assert ch.status_code == 201, ch.text

    pub = client.post(f"/api/v1/admin/books/{book_id}/publish", headers=admin_hdrs)
    assert pub.status_code == 200, pub.text
    idx_resp = client.post(
        f"/api/v1/admin/ai-knowledge-base/resources/{book_id}/index",
        json={"resource_type": "book"},
        headers=admin_hdrs,
    )
    assert idx_resp.status_code == 202, idx_resp.text
    return book_id


def test_ai_tutor_32_question_multilingual_rag_evaluation(client: TestClient) -> None:
    """Runs all 32 evaluation questions across English, Urdu, Roman Urdu, Numericals, and Missing Sources."""
    admin_hdrs = _login_bearer(client, "admin@smartstudy.pk", "AdminPass123!")
    boards = client.get("/api/v1/academics/boards").json()
    lahore = next(b for b in boards if b["code"] == "BISE_LHR")
    cls9 = next(c for c in client.get("/api/v1/academics/classes").json() if c["grade_number"] == 9)
    session = client.get("/api/v1/academics/sessions").json()[0]
    subjects = client.get(
        f"/api/v1/academics/subjects?class_id={cls9['id']}&board_id={lahore['id']}"
    ).json()
    subj_by_name = {s["name"]: s for s in subjects}

    # Index 4 authentic multi-chapter textbook PDFs (Physics, Biology, Chemistry, Mathematics)
    _upload_publish_index_book(
        client,
        admin_hdrs=admin_hdrs,
        board_id=lahore["id"],
        class_id=cls9["id"],
        subject_id=subj_by_name["Physics"]["id"],
        session_id=session["id"],
        title="PCTB Physics Class 9",
        pages=[
            "Chapter 3 Dynamics. Newton Second Law of Motion states that when a net force acts on a body, it produces acceleration directly proportional to force and inversely proportional to mass. Formula: F = m a. The SI unit of force is Newton (N). Mass is the quantity of matter in a body measured in kg, whereas weight is the gravitational force of gravity acting on the mass (W = m g) measured in Newtons.",
            "Momentum of a body is the quantity of motion it possesses due to its mass and velocity. Formula: P = m v. Its SI unit is kg m/s or N s. Rate of change of momentum equals the applied force.",
            "Chapter 14 Current Electricity. Ohm Law states that the electric current I flowing through a conductor is directly proportional to the potential difference or voltage V across its ends provided temperature remains constant. Formula: V = I R, where R is electrical resistance measured in ohm.",
            "Chapter 6 Work and Energy. Kinetic energy is the energy possessed by a body due to its motion. Formula: K.E. = 0.5 m v^2. Kinetic energy depends on mass m and the square of velocity v, measured in Joules (J).",
        ],
        chapters=[
            ("3", "Dynamics", 1, 2),
            ("14", "Current Electricity", 3, 3),
            ("6", "Work and Energy", 4, 4),
        ],
    )

    _upload_publish_index_book(
        client,
        admin_hdrs=admin_hdrs,
        board_id=lahore["id"],
        class_id=cls9["id"],
        subject_id=subj_by_name["Biology"]["id"],
        session_id=session["id"],
        title="PCTB Biology Class 9",
        pages=[
            "Chapter 7 Bioenergetics. Photosynthesis is the synthesis of glucose from carbon dioxide and water in the presence of sunlight and chlorophyll, releasing oxygen as a by-product. Chlorophyll inside chloroplasts absorbs light energy required for photosynthesis in green plants.",
            "Chapter 5 Cell Cycle. Mitosis is the type of cell division in which a parent cell divides to produce two genetically identical daughter cells with the same number of chromosomes as the parent cell.",
        ],
        chapters=[
            ("7", "Bioenergetics", 1, 1),
            ("5", "Cell Cycle", 2, 2),
        ],
    )

    _upload_publish_index_book(
        client,
        admin_hdrs=admin_hdrs,
        board_id=lahore["id"],
        class_id=cls9["id"],
        subject_id=subj_by_name["Chemistry"]["id"],
        session_id=session["id"],
        title="PCTB Chemistry Class 9",
        pages=[
            "Chapter 4 Structure of Molecules. A covalent bond is formed by the mutual sharing of valence electrons between two non-metal atoms. In contrast, an ionic bond is formed by the complete transfer of electrons from a metal atom to a non-metal atom creating oppositely charged ions.",
            "Chapter 2 Structure of Atoms. Isotopes are atoms of the same element that have the same atomic number (number of protons) but different mass numbers due to different numbers of neutrons. For example, hydrogen has three isotopes: protium, deuterium, and tritium; carbon has Carbon-12 and Carbon-14.",
        ],
        chapters=[
            ("4", "Structure of Molecules", 1, 1),
            ("2", "Structure of Atoms", 2, 2),
        ],
    )

    _upload_publish_index_book(
        client,
        admin_hdrs=admin_hdrs,
        board_id=lahore["id"],
        class_id=cls9["id"],
        subject_id=subj_by_name["Mathematics"]["id"],
        session_id=session["id"],
        title="PCTB Mathematics Class 9",
        pages=[
            "Chapter 1 Quadratic Equations. A quadratic equation in one variable x has the standard form ax^2 + bx + c = 0 where a is not equal to zero. Solutions are found using factorization, completing the square, or the quadratic formula x = (-b +- sqrt(b^2 - 4ac)) / 2a.",
            "Chapter 7 Linear Equations. A linear equation in one variable has the form ax + b = c where a is non-zero and the highest power of x is 1. Isolate x by subtracting b and dividing both sides by a.",
        ],
        chapters=[
            ("1", "Quadratic Equations", 1, 1),
            ("7", "Linear Equations", 2, 2),
        ],
    )

    # Register & onboard student enrolled in all 4 evaluation subjects
    reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Eval Student", "email": "eval32@example.com", "password": "StudentPass123!"},
        headers={"X-Client-Type": "mobile"},
    )
    assert reg.status_code == 201
    stu_hdrs = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    onb = client.post(
        "/api/v1/students/onboarding",
        json={
            "board_id": lahore["id"],
            "class_id": cls9["id"],
            "academic_session_id": session["id"],
            "medium": "english",
            "preferred_language": "english",
            "daily_study_minutes": 90,
            "subject_ids": [
                subj_by_name["Physics"]["id"],
                subj_by_name["Biology"]["id"],
                subj_by_name["Chemistry"]["id"],
                subj_by_name["Mathematics"]["id"],
            ],
        },
        headers=stu_hdrs,
    )
    assert onb.status_code in (200, 201), onb.text

    results = []
    last_assistant_msg_id = None
    for case in DEFAULT_EVALUATION_DATASET:
        subj_id = subj_by_name[case.subject_name]["id"]
        conv = client.post(
            "/api/v1/ai-tutor/conversations",
            json={"title": f"Eval {case.case_id}", "subject_id": subj_id},
            headers=stu_hdrs,
        )
        assert conv.status_code == 201
        conv_id = conv.json()["id"]

        resp = client.post(
            f"/api/v1/ai-tutor/conversations/{conv_id}/messages",
            json={
                "content": case.question,
                "language": case.language.value,
                "tutor_mode": case.tutor_mode.value,
            },
            headers=stu_hdrs,
        )
        assert resp.status_code == 201, f"{case.case_id} failed: {resp.text}"
        msg = resp.json()["assistant_message"]
        last_assistant_msg_id = msg["id"]

        res = evaluate_response(
            case,
            answer_text=msg["content"],
            grounding_status=msg["grounding_status"],
            sources=msg["sources"],
        )
        results.append(res)

    summary = summarize_evaluation(results)
    failures = [f"{r.case_id} ({r.category}): {r.failure_reasons}" for r in results if r.failure_reasons]
    print(
        f"\n[AI EVAL 32-Q RESULTS] Passed: {summary.passed_cases}/{summary.total_cases} | "
        f"Retrieval: {summary.retrieval_relevance_pct}% | Chapter: {summary.chapter_accuracy_pct}% | "
        f"Citation: {summary.citation_accuracy_pct}% | Answer: {summary.answer_correctness_pct}% | "
        f"Grounded: {summary.groundedness_pct}% | Language: {summary.language_quality_pct}% | "
        f"Numerical: {summary.numerical_correctness_pct}%"
    )
    assert not failures, "Evaluation failures:\n" + "\n".join(failures)
    assert summary.passed_cases == 32
    assert summary.numerical_correctness_pct == 100.0

    # Verify topic-shift inside SAME conversation does NOT leak previous Physics topic into an unrelated question!
    same_conv = client.post(
        "/api/v1/ai-tutor/conversations",
        json={"title": "Topic Shift Guard", "subject_id": subj_by_name["Physics"]["id"]},
        headers=stu_hdrs,
    ).json()["id"]
    turn1 = client.post(
        f"/api/v1/ai-tutor/conversations/{same_conv}/messages",
        json={"content": "Explain Ohm's Law", "language": "english", "tutor_mode": "explain"},
        headers=stu_hdrs,
    )
    assert turn1.status_code == 201
    assert turn1.json()["assistant_message"]["grounding_status"] == "textbook_grounded"

    turn2_shift = client.post(
        f"/api/v1/ai-tutor/conversations/{same_conv}/messages",
        json={"content": "What is Hawking radiation?", "language": "english", "tutor_mode": "explain"},
        headers=stu_hdrs,
    )
    assert turn2_shift.status_code == 201
    assert turn2_shift.json()["assistant_message"]["grounding_status"] == "insufficient_evidence"
    assert turn2_shift.json()["assistant_message"]["sources"] == []

    # Verify expanded feedback types (irrelevant, missing_explanation) & Admin feedback review endpoint
    assert last_assistant_msg_id is not None
    fb1 = client.post(
        f"/api/v1/ai-tutor/messages/{last_assistant_msg_id}/feedback",
        json={"feedback_type": "irrelevant", "optional_comment": "Testing irrelevant feedback capture"},
        headers=stu_hdrs,
    )
    assert fb1.status_code == 200, fb1.text
    fb2 = client.post(
        f"/api/v1/ai-tutor/messages/{last_assistant_msg_id}/feedback",
        json={"feedback_type": "missing_explanation", "optional_comment": "Needs worked example"},
        headers=stu_hdrs,
    )
    assert fb2.status_code == 200, fb2.text

    admin_fb = client.get("/api/v1/admin/ai-knowledge-base/feedback", headers=admin_hdrs)
    assert admin_fb.status_code == 200, admin_fb.text
    assert any(item["feedback_type"] == "missing_explanation" for item in admin_fb.json())
