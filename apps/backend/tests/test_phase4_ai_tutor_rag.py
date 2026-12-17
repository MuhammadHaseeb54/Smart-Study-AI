from __future__ import annotations

from datetime import date, timedelta
import io
import uuid

from fastapi.testclient import TestClient
from PIL import Image
import pytest
from sqlalchemy.orm import Session

from app.ai.embeddings import clear_embedding_cache
from app.ai.extraction import OcrBackend, OcrBackendError, PdfDocumentExtractor, PdfExtractionError
from app.ai.llm import LLMGenerationRequest, LLMGenerationResult, LLMProvider, LLMProviderError
from app.models.ai_tutor import DocumentChunk, DocumentProcessingStatus
from app.models.content import Book, ContentStatus
from app.models.user import User
from app.services.ingestion_service import DocumentIngestionService
from app.services.retrieval_service import RetrievalService
from app.services.tutor_service import TutorService


# =============================================================================
# Helper: Build valid multi-page PDFs with selectable text or embedded raster image
# =============================================================================
def _escape_pdf_text(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def make_text_pdf_bytes(pages_text: list[str]) -> bytes:
    """Create a valid, standards-compliant PDF with selectable text streams on each page."""
    objects: list[bytes] = []

    def add_obj(body: bytes) -> int:
        objects.append(body)
        return len(objects)

    font_obj_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    page_ids: list[int] = []
    # Reserve object ID for /Pages tree later (we'll patch index)
    pages_tree_placeholder_idx = len(objects)
    objects.append(b"")  # placeholder for /Pages
    pages_obj_id = pages_tree_placeholder_idx + 1

    for page_text in pages_text:
        lines = [ln.strip() for ln in page_text.strip().split("\n") if ln.strip()]
        stream_cmds = ["BT", "/F1 11 Tf", "50 780 Td", "15 TL"]
        for i, ln in enumerate(lines):
            # Keep ASCII-safe Type1 stream (Unicode/Urdu queries still retrieve English textbooks!)
            safe_ln = _escape_pdf_text(ln.encode("latin-1", errors="ignore").decode("latin-1"))
            if i == 0:
                stream_cmds.append(f"({safe_ln}) Tj")
            else:
                stream_cmds.append(f"T* ({safe_ln}) Tj")
        stream_cmds.append("ET")
        stream_bytes = "\n".join(stream_cmds).encode("latin-1")
        content_id = add_obj(
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream"
        )
        page_id = add_obj(
            (
                f"<< /Type /Page /Parent {pages_obj_id} 0 R /MediaBox [0 0 595 842] "
                f"/Resources << /Font << /F1 {font_obj_id} 0 R >> >> "
                f"/Contents {content_id} 0 R >>"
            ).encode("ascii")
        )
        page_ids.append(page_id)

    kids_str = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[pages_tree_placeholder_idx] = (
        f"<< /Type /Pages /Kids [{kids_str}] /Count {len(page_ids)} >>"
    ).encode("ascii")
    catalog_id = add_obj(f"<< /Type /Catalog /Pages {pages_obj_id} 0 R >>".encode("ascii"))

    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n")
    offsets: list[int] = [0]
    for idx, obj in enumerate(objects, start=1):
        offsets.append(buf.tell())
        buf.write(f"{idx} 0 obj\n".encode("ascii"))
        buf.write(obj)
        buf.write(b"\nendobj\n")

    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    buf.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.write(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.write(
        f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return buf.getvalue()


def make_scanned_image_pdf_bytes() -> bytes:
    """Create a valid PDF whose page contains only an embedded raster image (no selectable text)."""
    img = Image.new("RGB", (200, 100), color=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="PDF")
    return buf.getvalue()


def _login_admin(client: TestClient) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        headers={"X-Client-Type": "mobile"},
        json={"email": "admin@smartstudy.pk", "password": "AdminPass123!"},
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _register_onboard_student(
    client: TestClient,
    *,
    email: str,
    full_name: str = "Haseeb Ahmad",
    board_code: str = "BISE_LHR",
    grade_number: int = 9,
    preferred_language: str = "roman_urdu",
) -> tuple[dict[str, str], dict]:
    reg = client.post(
        "/api/v1/auth/register",
        headers={"X-Client-Type": "mobile"},
        json={"full_name": full_name, "email": email, "password": "StrongPassword123!"},
    )
    assert reg.status_code == 201, reg.text
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    boards = client.get("/api/v1/academics/boards").json()
    board = next(b for b in boards if b["code"] == board_code)
    classes = client.get("/api/v1/academics/classes").json()
    ac_class = next(c for c in classes if c["grade_number"] == grade_number)
    sessions = client.get("/api/v1/academics/sessions").json()
    subjects = client.get(f"/api/v1/academics/subjects?class_id={ac_class['id']}").json()
    wanted = [
        s for s in subjects if s["name"] in ("Physics", "Mathematics", "Chemistry", "Biology")
    ]
    assert len(wanted) >= 4

    onb = client.post(
        "/api/v1/students/onboarding",
        headers=headers,
        json={
            "board_id": board["id"],
            "class_id": ac_class["id"],
            "academic_session_id": sessions[0]["id"] if sessions else None,
            "medium": "english",
            "preferred_language": preferred_language,
            "subject_ids": [s["id"] for s in wanted],
            "daily_study_minutes": 120,
            "exam_date": (date.today() + timedelta(days=60)).isoformat(),
        },
    )
    assert onb.status_code in (200, 201), onb.text
    return headers, {
        "board": board,
        "academic_class": ac_class,
        "session": sessions[0] if sessions else None,
        "subjects": {s["name"]: s for s in wanted},
        "profile": onb.json(),
    }


def _upload_and_publish_book(
    client: TestClient,
    admin_headers: dict[str, str],
    *,
    title: str,
    board_id: str,
    class_id: str,
    subject_id: str,
    session_id: str | None,
    pages_text: list[str],
    chapters: list[tuple[str, str, int, int]],
    publish: bool = True,
) -> tuple[dict, list[dict]]:
    pdf_bytes = make_text_pdf_bytes(pages_text)
    upload = client.post(
        "/api/v1/admin/books",
        headers=admin_headers,
        data={
            "title": title,
            "board_id": board_id,
            "class_id": class_id,
            "subject_id": subject_id,
            "academic_session_id": session_id or "",
            "language": "english",
            "copyright_status": "official_open",
            "download_allowed": "true",
        },
        files={"file": (f"{uuid.uuid4().hex[:8]}.pdf", pdf_bytes, "application/pdf")},
    )
    assert upload.status_code == 201, upload.text
    book = upload.json()

    created_chapters: list[dict] = []
    for idx, (num, ch_title, sp, ep) in enumerate(chapters, start=1):
        ch = client.post(
            "/api/v1/admin/chapters",
            headers=admin_headers,
            json={
                "book_id": book["id"],
                "chapter_number": num,
                "title": ch_title,
                "start_page": sp,
                "end_page": ep,
                "display_order": idx,
                "is_active": True,
            },
        )
        assert ch.status_code == 201, ch.text
        created_chapters.append(ch.json())

    if publish:
        pub = client.post(f"/api/v1/admin/books/{book['id']}/publish", headers=admin_headers)
        assert pub.status_code == 200, pub.text
        book = pub.json()

    return book, created_chapters


# =============================================================================
# 1. PDF Extraction, Page Preservation, Scanned OCR & Corrupted File Tests
# =============================================================================
class _MockSuccessOcrBackend(OcrBackend):
    def extract_text_from_image(self, image_bytes: bytes, *, languages: str = "eng+urd") -> str:
        return (
            "Chapter 3 Dynamics. Newton's Second Law of Motion states that when a net force acts "
            "on a body, it produces acceleration directly proportional to the force: F = m * a."
        )


class _MockFailingOcrBackend(OcrBackend):
    def extract_text_from_image(self, image_bytes: bytes, *, languages: str = "eng+urd") -> str:
        raise OcrBackendError("Tesseract language pack 'urd' not installed.")


def test_pdf_extraction_preserves_pages_handles_ocr_and_rejects_corrupt_files() -> None:
    pdf = make_text_pdf_bytes(
        [
            "3.2 Newton's Second Law of Motion\nWhen a net force acts on a body, it produces acceleration: F = m * a.",
            "3.3 Mass and Weight\nMass is the quantity of matter in a body (kg). Weight is the gravitational force W = m * g (N).",
        ]
    )
    extractor = PdfDocumentExtractor(ocr_enabled=False)
    res = extractor.extract(pdf)
    assert res.total_pages == 2
    assert res.extracted_pages == 2
    assert res.pages[0].page_number == 1
    assert "F = m * a" in res.pages[0].cleaned_text
    assert res.pages[1].page_number == 2
    assert "W = m * g" in res.pages[1].cleaned_text

    # Scanned image PDF with working OCR backend -> extracts text cleanly
    scanned_pdf = make_scanned_image_pdf_bytes()
    ocr_ok = PdfDocumentExtractor(
        ocr_enabled=True, ocr_languages="eng+urd", ocr_backend=_MockSuccessOcrBackend()
    ).extract(scanned_pdf)
    assert ocr_ok.ocr_pages == 1
    assert ocr_ok.extracted_pages == 1
    assert "Newton's Second Law" in ocr_ok.pages[0].cleaned_text

    # Scanned image PDF with failing OCR -> NEVER silently treated as successful!
    with pytest.raises(PdfExtractionError):
        PdfDocumentExtractor(
            ocr_enabled=True, ocr_languages="eng+urd", ocr_backend=_MockFailingOcrBackend()
        ).extract(scanned_pdf)

    # Corrupted PDF bytes -> raises PdfExtractionError
    with pytest.raises(PdfExtractionError):
        extractor.extract(b"%PDF-1.4\nthis is corrupted garbage")


# =============================================================================
# 2. Admin Knowledge Base Indexing, Reprocessing (Zero Duplicates) & Draft Guard
# =============================================================================
def test_admin_kb_indexing_reprocessing_and_live_publication_enforcement(
    client: TestClient, db_session: Session
) -> None:
    clear_embedding_cache()
    admin_headers = _login_admin(client)
    student_headers, ctx = _register_onboard_student(client, email="kb_student@smartstudy.pk")
    phys_id = ctx["subjects"]["Physics"]["id"]

    # Draft book MUST NOT be indexable
    draft_book, _ = _upload_and_publish_book(
        client,
        admin_headers,
        title="Draft Physics Notes",
        board_id=ctx["board"]["id"],
        class_id=ctx["academic_class"]["id"],
        subject_id=phys_id,
        session_id=ctx["session"]["id"] if ctx["session"] else None,
        pages_text=["Draft secret content about inertia and momentum."],
        chapters=[],
        publish=False,
    )
    draft_idx = client.post(
        f"/api/v1/admin/ai-knowledge-base/resources/{draft_book['id']}/index",
        headers=admin_headers,
    )
    assert draft_idx.status_code == 400

    # Published book indexes cleanly with chapter mapping & page numbers
    pub_book, chapters = _upload_and_publish_book(
        client,
        admin_headers,
        title="Physics Class 9 PTB",
        board_id=ctx["board"]["id"],
        class_id=ctx["academic_class"]["id"],
        subject_id=phys_id,
        session_id=ctx["session"]["id"] if ctx["session"] else None,
        pages_text=[
            "3.2 Newton's Second Law of Motion\n"
            "When a net force acts on a body, it produces acceleration in the body in the direction of the net force.\n"
            "The magnitude of acceleration is directly proportional to the net force and inversely proportional to its mass: F = m * a.\n"
            "The SI unit of force is Newton (N). Example: A force of 10 N acting on a 2 kg mass produces acceleration of 5 m/s^2.",
            "3.3 Mass and Weight\n"
            "Mass of a body is the quantity of matter possessed by the body. It is a scalar quantity measured in kilograms (kg).\n"
            "Weight of a body is the force of gravity acting on it: W = m * g. Weight is a vector quantity measured in Newtons (N).",
        ],
        chapters=[("3", "Dynamics", 1, 2)],
        publish=True,
    )

    idx_resp = client.post(
        f"/api/v1/admin/ai-knowledge-base/resources/{pub_book['id']}/index",
        headers=admin_headers,
    )
    assert idx_resp.status_code == 202, idx_resp.text

    detail = client.get(
        f"/api/v1/admin/ai-knowledge-base/resources/{pub_book['id']}",
        headers=admin_headers,
    ).json()
    assert detail["processing_status"] == DocumentProcessingStatus.INDEXED.value
    assert detail["current_version"] == 1
    assert detail["chunk_count"] >= 1
    assert detail["total_pages"] == 2
    assert len(detail["chapter_mapping"]) == 1
    assert "Dynamics" in detail["chapter_mapping"][0]["chapter_title"]
    assert "Newton's Second Law" in (detail["extracted_preview"] or "")

    initial_chunks = (
        db_session.query(DocumentChunk)
        .filter(DocumentChunk.document_id == uuid.UUID(pub_book["id"]))
        .count()
    )

    # Reprocess -> bumps version to 2 with ZERO duplicate chunks
    reproc = client.post(
        f"/api/v1/admin/ai-knowledge-base/resources/{pub_book['id']}/reprocess",
        headers=admin_headers,
    )
    assert reproc.status_code == 202
    detail_v2 = client.get(
        f"/api/v1/admin/ai-knowledge-base/resources/{pub_book['id']}",
        headers=admin_headers,
    ).json()
    assert detail_v2["current_version"] == 2
    after_chunks = (
        db_session.query(DocumentChunk)
        .filter(DocumentChunk.document_id == uuid.UUID(pub_book["id"]))
        .count()
    )
    assert after_chunks == initial_chunks

    # Disable resource from AI retrieval -> student tutor returns insufficient_evidence!
    toggle_off = client.patch(
        f"/api/v1/admin/ai-knowledge-base/resources/{pub_book['id']}/toggle",
        headers=admin_headers,
        json={"ai_enabled": False},
    )
    assert toggle_off.status_code == 200
    assert toggle_off.json()["ai_enabled"] is False

    ans_disabled = client.post(
        "/api/v1/ai-tutor/explain",
        headers=student_headers,
        json={"question": "Explain Newton's Second Law", "subject_id": phys_id},
    )
    assert ans_disabled.status_code == 201
    assert ans_disabled.json()["assistant_message"]["grounding_status"] == "insufficient_evidence"
    assert len(ans_disabled.json()["assistant_message"]["sources"]) == 0

    # Re-enable -> grounded again!
    client.patch(
        f"/api/v1/admin/ai-knowledge-base/resources/{pub_book['id']}/toggle",
        headers=admin_headers,
        json={"ai_enabled": True},
    )
    ans_enabled = client.post(
        "/api/v1/ai-tutor/explain",
        headers=student_headers,
        json={"question": "Explain Newton's Second Law", "subject_id": phys_id},
    )
    assert ans_enabled.status_code == 201
    assert ans_enabled.json()["assistant_message"]["grounding_status"] == "textbook_grounded"
    assert len(ans_enabled.json()["assistant_message"]["sources"]) >= 1

    # Archiving the Phase 2 book immediately blocks retrieval at query time!
    book_row = db_session.get(Book, uuid.UUID(pub_book["id"]))
    assert book_row is not None
    book_row.status = ContentStatus.ARCHIVED
    db_session.commit()

    ans_archived = client.post(
        "/api/v1/ai-tutor/explain",
        headers=student_headers,
        json={"question": "Explain Newton's Second Law", "subject_id": phys_id},
    )
    assert ans_archived.status_code == 201
    assert ans_archived.json()["assistant_message"]["grounding_status"] == "insufficient_evidence"


# =============================================================================
# 3. Multilingual RAG Retrieval Evaluation (English, Urdu, Roman Urdu & Isolation)
# =============================================================================
def test_multilingual_retrieval_evaluation_recall_and_academic_filters(
    client: TestClient, db_session: Session
) -> None:
    clear_embedding_cache()
    admin_headers = _login_admin(client)
    student_headers, ctx = _register_onboard_student(client, email="eval_student@smartstudy.pk")
    board_id = ctx["board"]["id"]
    class_id = ctx["academic_class"]["id"]
    session_id = ctx["session"]["id"] if ctx["session"] else None

    # Seed 4 authorized Class 9 BISE Lahore textbooks (Physics, Math, Chemistry, Biology)
    books_spec = [
        (
            "Physics",
            "Physics Class 9 PTB",
            [
                "Chapter 3 Dynamics\nNewton's Second Law of Motion states that net force F = m * a produces acceleration proportional to force and inversely proportional to mass.\nExample: A force of 20 N accelerates a 4 kg block at 5 m/s^2.",
                "Mass and Weight\nMass is the quantity of matter in a body measured in kilograms (kg). Weight is the gravitational force W = m * g measured in Newtons (N).",
                "Chapter 14 Current Electricity\nOhm's Law states that current flowing through a conductor is directly proportional to potential difference V = I * R across its ends when temperature remains constant.",
            ],
            [("3", "Dynamics", 1, 2), ("14", "Current Electricity", 3, 3)],
        ),
        (
            "Mathematics",
            "Mathematics Class 9 PTB",
            [
                "Chapter 1 Matrices and Determinants\nA matrix is a rectangular array of real numbers enclosed within square brackets. The order of a matrix is rows by columns.",
                "Chapter 4 Quadratic Equations\nA quadratic equation in one variable x is an equation of degree 2 written in standard form ax^2 + bx + c = 0 where a is not equal to 0.",
            ],
            [("1", "Matrices", 1, 1), ("4", "Quadratic Equations", 2, 2)],
        ),
        (
            "Chemistry",
            "Chemistry Class 9 PTB",
            [
                "Chapter 4 Structure of Molecules\nA chemical bond is the force of attraction between atoms that holds them together in a molecule. Ionic bonds form by complete transfer of electrons.",
            ],
            [("4", "Structure of Molecules", 1, 1)],
        ),
        (
            "Biology",
            "Biology Class 9 PTB",
            [
                "Chapter 7 Bioenergetics\nPhotosynthesis is the synthesis of glucose from carbon dioxide and water in the presence of sunlight and chlorophyll, with oxygen released as a by-product.",
            ],
            [("7", "Bioenergetics", 1, 1)],
        ),
    ]

    seeded_books: dict[str, tuple[dict, list[dict]]] = {}
    for subj_name, title, pages, chs in books_spec:
        bk, ch_list = _upload_and_publish_book(
            client,
            admin_headers,
            title=title,
            board_id=board_id,
            class_id=class_id,
            subject_id=ctx["subjects"][subj_name]["id"],
            session_id=session_id,
            pages_text=pages,
            chapters=chs,
            publish=True,
        )
        r = client.post(
            f"/api/v1/admin/ai-knowledge-base/resources/{bk['id']}/index",
            headers=admin_headers,
        )
        assert r.status_code == 202
        seeded_books[subj_name] = (bk, ch_list)

    # Also seed another Punjab board's book -> MUST NEVER leak to our BISE Lahore student!
    all_boards = client.get("/api/v1/academics/boards").json()
    other_board = next(b for b in all_boards if b["id"] != board_id)
    multan_bk, _ = _upload_and_publish_book(
        client,
        admin_headers,
        title="Other Board Exclusive Physics",
        board_id=other_board["id"],
        class_id=class_id,
        subject_id=ctx["subjects"]["Physics"]["id"],
        session_id=session_id,
        pages_text=["Multan exclusive note on Newton's Second Law of Motion F = m * a."],
        chapters=[],
        publish=True,
    )
    client.post(
        f"/api/v1/admin/ai-knowledge-base/resources/{multan_bk['id']}/index",
        headers=admin_headers,
    )

    # Run Multilingual Retrieval Evaluation Dataset
    from app.models.student import StudentProfile

    profile = db_session.get(StudentProfile, uuid.UUID(ctx["profile"]["id"]))
    assert profile is not None
    retrieval = RetrievalService(db_session)

    eval_cases = [
        ("Explain Newton's Second Law of Motion", "Physics", "Newton's Second Law"),
        ("Newton ka second law asaan alfaaz mein samjhao.", "Physics", "Newton's Second Law"),
        ("نیوٹن کا دوسرا قانون کیا ہے؟ قوت اور تعجیل", "Physics", "Newton's Second Law"),
        ("Mass aur weight mein kya farq hai?", "Physics", "Mass is the quantity"),
        ("Give me an easy example of Ohm's Law", "Physics", "Ohm's Law"),
        ("What is a quadratic equation?", "Mathematics", "quadratic equation"),
        ("Do darji masawat ki tareef batao", "Mathematics", "quadratic equation"),
        ("Explain photosynthesis in simple words", "Biology", "Photosynthesis"),
        ("Ziyai taleef kya hai?", "Biology", "Photosynthesis"),
        ("What is an ionic chemical bond?", "Chemistry", "chemical bond"),
    ]

    hits_matched = 0
    for query_text, subj_name, expected_phrase in eval_cases:
        res = retrieval.retrieve(
            profile=profile,
            query=query_text,
            subject_id=uuid.UUID(ctx["subjects"][subj_name]["id"]),
            top_k=5,
        )
        # Assert ZERO leakage from BISE Multan book
        assert all(h.chunk.board_id == profile.board_id for h in res.hits)
        if any(expected_phrase.lower() in h.chunk.chunk_text.lower() for h in res.hits):
            hits_matched += 1

    recall_at_5 = hits_matched / len(eval_cases)
    assert recall_at_5 >= 0.90, f"Expected Recall@5 >= 0.90, got {recall_at_5:.2f}"

    # Missing evidence query returns 0 irrelevant chunks
    missing = retrieval.retrieve(
        profile=profile,
        query="Explain string theory Calabi-Yau manifold compactification in 11 dimensions",
        subject_id=uuid.UUID(ctx["subjects"]["Physics"]["id"]),
        top_k=5,
    )
    assert len(missing.hits) == 0


# =============================================================================
# 4. Full AI Tutor Conversation, Follow-up, Modes, Feedback, Security & Failure
# =============================================================================
class _AlwaysFailingLLM(LLMProvider):
    provider_name = "mock_failing"
    model_name = "broken-model"

    def generate(self, request: LLMGenerationRequest) -> LLMGenerationResult:
        raise LLMProviderError("Upstream provider timed out (504).")


def test_ai_tutor_conversations_modes_feedback_security_and_provider_error(
    client: TestClient, db_session: Session
) -> None:
    clear_embedding_cache()
    admin_headers = _login_admin(client)
    headers_a, ctx_a = _register_onboard_student(
        client, email="tutor_a@smartstudy.pk", preferred_language="roman_urdu"
    )
    headers_b, _ = _register_onboard_student(client, email="tutor_b@smartstudy.pk")
    phys_id = ctx_a["subjects"]["Physics"]["id"]

    book, chapters = _upload_and_publish_book(
        client,
        admin_headers,
        title="Physics 9 PTB",
        board_id=ctx_a["board"]["id"],
        class_id=ctx_a["academic_class"]["id"],
        subject_id=phys_id,
        session_id=ctx_a["session"]["id"] if ctx_a["session"] else None,
        pages_text=[
            "Chapter 3 Dynamics\nNewton's Second Law states that net force F = m * a produces acceleration in the direction of force.\nExample: Pushing a 2 kg toy car with 6 N produces an acceleration of 3 m/s^2.",
            " ",
        ],
        chapters=[("3", "Dynamics", 1, 1), ("4", "Turning Effect of Forces", 2, 2)],
        publish=True,
    )
    client.post(
        f"/api/v1/admin/ai-knowledge-base/resources/{book['id']}/index",
        headers=admin_headers,
    )

    # 1. Context endpoint
    ctx_resp = client.get("/api/v1/ai-tutor/context", headers=headers_a)
    assert ctx_resp.status_code == 200
    assert ctx_resp.json()["indexed_books_count"] >= 1

    # 2. Create conversation & ask Roman Urdu question
    conv = client.post(
        "/api/v1/ai-tutor/conversations",
        headers=headers_a,
        json={
            "subject_id": phys_id,
            "chapter_id": chapters[0]["id"],
            "preferred_language": "roman_urdu",
        },
    ).json()
    conv_id = conv["id"]

    q1 = client.post(
        f"/api/v1/ai-tutor/conversations/{conv_id}/messages",
        headers=headers_a,
        json={
            "content": "Newton ka second law asaan alfaaz mein samjhao.",
            "tutor_mode": "explain",
            "language": "roman_urdu",
        },
    )
    assert q1.status_code == 201, q1.text
    asst1 = q1.json()["assistant_message"]
    assert asst1["grounding_status"] == "textbook_grounded"
    assert asst1["response_language"] == "roman_urdu"
    assert len(asst1["sources"]) >= 1
    assert asst1["sources"][0]["page_start"] == 1
    assert f"/dashboard/library/books/{book['id']}?page=1" == asst1["sources"][0]["open_url"]
    assert len(asst1["follow_up_suggestions"]) >= 1

    # 3. Context-aware follow-up question
    q2 = client.post(
        "/api/v1/ai-tutor/follow-up",
        headers=headers_a,
        json={
            "conversation_id": conv_id,
            "question": "Iski ek simple example do.",
            "tutor_mode": "examples",
            "language": "roman_urdu",
        },
    )
    assert q2.status_code == 201
    assert q2.json()["assistant_message"]["grounding_status"] == "textbook_grounded"
    assert "toy car" in q2.json()["assistant_message"]["content"].lower() or "f = m * a" in q2.json()["assistant_message"]["content"].lower()

    # 4. Summarizing an UNINDEXED chapter (Chapter 4 has no pages in our 1-page PDF) refuses honestly
    unindexed_sum = client.post(
        "/api/v1/ai-tutor/summarize",
        headers=headers_a,
        json={"subject_id": phys_id, "chapter_id": chapters[1]["id"], "language": "english"},
    )
    assert unindexed_sum.status_code == 201
    assert unindexed_sum.json()["assistant_message"]["grounding_status"] == "insufficient_evidence"

    # 5. Numerical mode with missing values asks for values rather than inventing
    num_missing = client.post(
        "/api/v1/ai-tutor/numerical-explanation",
        headers=headers_a,
        json={
            "question": "Solve a Newton second law numerical for me",
            "subject_id": phys_id,
            "language": "english",
        },
    )
    assert num_missing.status_code == 201
    assert "values" in num_missing.json()["assistant_message"]["content"].lower()

    # 6. Student feedback submission + upsert (no duplicates) + visible in Admin KB stats
    fb1 = client.post(
        f"/api/v1/ai-tutor/messages/{asst1['id']}/feedback",
        headers=headers_a,
        json={"feedback_type": "helpful", "optional_comment": "Very clear Roman Urdu explanation!"},
    )
    assert fb1.status_code == 200
    fb2 = client.post(
        f"/api/v1/ai-tutor/messages/{asst1['id']}/feedback",
        headers=headers_a,
        json={"feedback_type": "not_understandable"},
    )
    assert fb2.status_code == 200
    assert fb2.json()["id"] == fb1.json()["id"]  # Upserted cleanly!

    kb_stats = client.get("/api/v1/admin/ai-knowledge-base/statistics", headers=admin_headers).json()
    assert kb_stats["feedback_summary"].get("not_understandable") == 1

    # 7. Rename conversation
    renamed = client.patch(
        f"/api/v1/ai-tutor/conversations/{conv_id}",
        headers=headers_a,
        json={"title": "Newton Laws Revision"},
    )
    assert renamed.status_code == 200
    assert renamed.json()["title"] == "Newton Laws Revision"

    # 8. SECURITY: Cross-student isolation & RBAC
    assert client.get(f"/api/v1/ai-tutor/conversations/{conv_id}", headers=headers_b).status_code == 404
    assert (
        client.post(
            f"/api/v1/ai-tutor/conversations/{conv_id}/messages",
            headers=headers_b,
            json={"content": "Snooping"},
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/ai-tutor/messages/{asst1['id']}/feedback",
            headers=headers_b,
            json={"feedback_type": "helpful"},
        ).status_code
        == 404
    )
    assert client.delete(f"/api/v1/ai-tutor/conversations/{conv_id}", headers=headers_b).status_code == 404
    assert client.get("/api/v1/admin/ai-knowledge-base/statistics", headers=headers_a).status_code == 403
    client.cookies.clear()
    assert client.get("/api/v1/ai-tutor/conversations").status_code == 401

    # 9. LLM provider failure -> returns 503 and does NOT save a fabricated assistant reply
    user_a = db_session.query(User).filter(User.email == "tutor_a@smartstudy.pk").first()
    assert user_a is not None
    before_count = len(client.get(f"/api/v1/ai-tutor/conversations/{conv_id}/messages", headers=headers_a).json())
    from fastapi import HTTPException
    from app.schemas.ai_tutor import AiSendMessageRequest

    failing_tutor = TutorService(db_session, llm_provider=_AlwaysFailingLLM())
    with pytest.raises(HTTPException) as exc_info:
        failing_tutor.send_message(
            user_a,
            uuid.UUID(conv_id),
            AiSendMessageRequest(content="Explain Newton's Second Law"),
        )
    assert exc_info.value.status_code == 503
    after_count = len(client.get(f"/api/v1/ai-tutor/conversations/{conv_id}/messages", headers=headers_a).json())
    assert after_count == before_count

    # 10. Delete own conversation succeeds
    del_res = client.delete(f"/api/v1/ai-tutor/conversations/{conv_id}", headers=headers_a)
    assert del_res.status_code == 200
