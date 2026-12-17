from io import BytesIO
from pathlib import Path

from fastapi.testclient import TestClient
from pypdf import PdfWriter

from app.core.config import get_settings


def _make_valid_pdf_bytes(num_pages: int = 3) -> bytes:
    writer = PdfWriter()
    for _ in range(num_pages):
        writer.add_blank_page(width=612, height=792)
    buf = BytesIO()
    writer.write(buf)
    return buf.getvalue()


def _make_valid_png_bytes() -> bytes:
    # Minimal valid 1x1 PNG
    return (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0"
        b"\x00\x00\x03\x01\x01\x00\x18\xdd\x8d\xb0\x00\x00\x00\x00IEND\xaeB`\x82"
    )


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _login_admin(client: TestClient) -> str:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@smartstudy.pk", "password": "AdminPass123!"},
        headers={"X-Client-Type": "mobile"},
    )
    assert resp.status_code == 200
    client.cookies.clear()
    return resp.json()["access_token"]


def _register_and_onboard_student(
    client: TestClient,
    *,
    full_name: str,
    email: str,
    board_id: str,
    class_id: str,
    session_id: str,
    subject_ids: list[str],
) -> str:
    reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": full_name, "email": email, "password": "StrongPassword123"},
        headers={"X-Client-Type": "mobile"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    client.cookies.clear()

    onb = client.post(
        "/api/v1/students/onboarding",
        json={
            "board_id": board_id,
            "class_id": class_id,
            "academic_session_id": session_id,
            "medium": "english",
            "preferred_language": "roman_urdu",
            "subject_ids": subject_ids,
            "daily_study_minutes": 90,
        },
        headers=_auth(token),
    )
    assert onb.status_code == 201
    return token


def _get_seed_refs(client: TestClient) -> dict[str, str]:
    boards = client.get("/api/v1/academics/boards").json()
    classes = client.get("/api/v1/academics/classes").json()
    sessions = client.get("/api/v1/academics/sessions").json()
    bise_lhr = next(b for b in boards if b["code"] == "BISE_LHR")
    class_9 = next(c for c in classes if c["grade_number"] == 9)
    subjects = client.get(
        f"/api/v1/academics/subjects?class_id={class_9['id']}&board_id={bise_lhr['id']}"
    ).json()
    math = next(s for s in subjects if s["name"] == "Mathematics")
    physics = next(s for s in subjects if s["name"] == "Physics")
    return {
        "board_id": bise_lhr["id"],
        "class_id": class_9["id"],
        "session_id": sessions[0]["id"],
        "math_id": math["id"],
        "physics_id": physics["id"],
    }


def test_unauthenticated_and_student_permission_restrictions(client: TestClient) -> None:
    refs = _get_seed_refs(client)

    # Unauthenticated cannot access protected library/content endpoints
    assert client.get("/api/v1/books").status_code == 401
    assert client.get("/api/v1/bookmarks").status_code == 401
    assert client.get("/api/v1/library/overview").status_code == 401
    assert client.get("/api/v1/admin/content/statistics").status_code == 401

    student_token = _register_and_onboard_student(
        client,
        full_name="Student Guard",
        email="guard@example.com",
        board_id=refs["board_id"],
        class_id=refs["class_id"],
        session_id=refs["session_id"],
        subject_ids=[refs["math_id"]],
    )

    # Student cannot upload books
    pdf_bytes = _make_valid_pdf_bytes(2)
    upload = client.post(
        "/api/v1/admin/books",
        data={
            "title": "Unauthorized Book",
            "board_id": refs["board_id"],
            "class_id": refs["class_id"],
            "subject_id": refs["math_id"],
        },
        files={"file": ("math.pdf", pdf_bytes, "application/pdf")},
        headers=_auth(student_token),
    )
    assert upload.status_code == 403


def test_file_storage_validation_security(
    client: TestClient, monkeypatch
) -> None:
    refs = _get_seed_refs(client)
    admin_token = _login_admin(client)

    # 1. Reject non-PDF extension
    bad_ext = client.post(
        "/api/v1/admin/books",
        data={
            "title": "Bad Extension",
            "board_id": refs["board_id"],
            "class_id": refs["class_id"],
            "subject_id": refs["math_id"],
        },
        files={"file": ("malware.exe", b"MZ\x90\x00binary", "application/octet-stream")},
        headers=_auth(admin_token),
    )
    assert bad_ext.status_code == 400

    # 2. Reject executable/fake content disguised as .pdf
    fake_pdf = client.post(
        "/api/v1/admin/books",
        data={
            "title": "Fake PDF",
            "board_id": refs["board_id"],
            "class_id": refs["class_id"],
            "subject_id": refs["math_id"],
        },
        files={"file": ("fake.pdf", b"MZ\x90\x00not-a-pdf", "application/pdf")},
        headers=_auth(admin_token),
    )
    assert fake_pdf.status_code == 400

    # 3. Reject oversized file (temporarily lower MAX_UPLOAD_SIZE_MB to 0MB via tiny override)
    settings = get_settings()
    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE_MB", 0)
    oversized = client.post(
        "/api/v1/admin/books",
        data={
            "title": "Too Big",
            "board_id": refs["board_id"],
            "class_id": refs["class_id"],
            "subject_id": refs["math_id"],
        },
        files={"file": ("big.pdf", _make_valid_pdf_bytes(1), "application/pdf")},
        headers=_auth(admin_token),
    )
    assert oversized.status_code == 413
    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE_MB", 50)

    # 4. Path traversal filename is sanitized safely & stored inside LOCAL_STORAGE_PATH
    safe_upload = client.post(
        "/api/v1/admin/books",
        data={
            "title": "Sanitized Name Book",
            "board_id": refs["board_id"],
            "class_id": refs["class_id"],
            "subject_id": refs["math_id"],
        },
        files={"file": ("../../etc/passwd.pdf", _make_valid_pdf_bytes(2), "application/pdf")},
        headers=_auth(admin_token),
    )
    assert safe_upload.status_code == 201
    body = safe_upload.json()
    assert ".." not in body["original_filename"]
    assert "/" not in body["original_filename"]
    assert "file_key" not in body  # Internal storage keys must never be exposed!

    # 5. Missing file on disk returns clean 404 instead of 500
    storage_root = Path(get_settings().LOCAL_STORAGE_PATH)
    for f in storage_root.rglob("*.pdf"):
        f.unlink()
    missing_resp = client.get(body["file_url"], headers=_auth(admin_token))
    assert missing_resp.status_code == 404


def test_complete_cms_workflow_and_student_digital_library(client: TestClient) -> None:
    refs = _get_seed_refs(client)
    admin_token = _login_admin(client)
    student_a = _register_and_onboard_student(
        client,
        full_name="Ayesha Khan",
        email="ayesha.lib@example.com",
        board_id=refs["board_id"],
        class_id=refs["class_id"],
        session_id=refs["session_id"],
        subject_ids=[refs["math_id"], refs["physics_id"]],
    )
    student_b = _register_and_onboard_student(
        client,
        full_name="Bilal Tariq",
        email="bilal.lib@example.com",
        board_id=refs["board_id"],
        class_id=refs["class_id"],
        session_id=refs["session_id"],
        subject_ids=[refs["math_id"]],
    )

    pdf_bytes = _make_valid_pdf_bytes(5)
    png_bytes = _make_valid_png_bytes()

    # 1. Admin uploads Mathematics Textbook (Draft) with cover image
    book_resp = client.post(
        "/api/v1/admin/books",
        data={
            "title": "Mathematics Textbook",
            "description": "Class 9 Punjab Textbook Board Mathematics",
            "board_id": refs["board_id"],
            "class_id": refs["class_id"],
            "subject_id": refs["math_id"],
            "academic_session_id": refs["session_id"],
            "language": "english",
            "edition": "2026 Edition",
            "publisher": "PCTB",
            "source_name": "Punjab Curriculum and Textbook Board",
            "copyright_status": "official_open",
            "attribution": "Published by PCTB Lahore",
            "initial_status": "draft",
        },
        files={
            "file": ("math_class9.pdf", pdf_bytes, "application/pdf"),
            "cover_image": ("cover.png", png_bytes, "image/png"),
        },
        headers=_auth(admin_token),
    )
    assert book_resp.status_code == 201, book_resp.text
    book = book_resp.json()
    book_id = book["id"]
    assert book["status"] == "draft"
    assert book["total_pages"] == 5
    assert book["cover_url"] is not None

    # Student MUST NOT see draft book in listing, detail, or file stream
    assert client.get("/api/v1/books", headers=_auth(student_a)).json()["total"] == 0
    assert client.get(f"/api/v1/books/{book_id}", headers=_auth(student_a)).status_code == 404
    assert client.get(f"/api/v1/books/{book_id}/file", headers=_auth(student_a)).status_code == 404

    # Admin CAN preview draft PDF and edit metadata
    admin_preview = client.get(f"/api/v1/books/{book_id}/file", headers=_auth(admin_token))
    assert admin_preview.status_code == 200
    assert admin_preview.content.startswith(b"%PDF-")

    edited = client.patch(
        f"/api/v1/admin/books/{book_id}",
        data={"edition": "2026 Revised Edition"},
        headers=_auth(admin_token),
    )
    assert edited.status_code == 200
    assert edited.json()["edition"] == "2026 Revised Edition"

    # 2. Admin adds chapters & reorders them
    ch1 = client.post(
        "/api/v1/admin/chapters",
        json={
            "book_id": book_id,
            "title": "Matrices and Determinants",
            "chapter_number": "1",
            "start_page": 1,
            "end_page": 2,
            "display_order": 1,
        },
        headers=_auth(admin_token),
    )
    ch2 = client.post(
        "/api/v1/admin/chapters",
        json={
            "book_id": book_id,
            "title": "Real and Complex Numbers",
            "chapter_number": "2",
            "start_page": 3,
            "end_page": 5,
            "display_order": 2,
        },
        headers=_auth(admin_token),
    )
    assert ch1.status_code == 201 and ch2.status_code == 201
    ch1_id = ch1.json()["id"]
    ch2_id = ch2.json()["id"]

    reordered = client.patch(
        "/api/v1/admin/chapters/reorder",
        json={
            "book_id": book_id,
            "items": [
                {"chapter_id": ch2_id, "display_order": 1},
                {"chapter_id": ch1_id, "display_order": 2},
            ],
        },
        headers=_auth(admin_token),
    )
    assert reordered.status_code == 200
    assert [c["id"] for c in reordered.json()] == [ch2_id, ch1_id]

    # Restore natural order (1 then 2)
    client.patch(
        "/api/v1/admin/chapters/reorder",
        json={
            "book_id": book_id,
            "items": [
                {"chapter_id": ch1_id, "display_order": 1},
                {"chapter_id": ch2_id, "display_order": 2},
            ],
        },
        headers=_auth(admin_token),
    )

    # 3. Student cannot publish; Admin submits for review and publishes
    assert (
        client.post(f"/api/v1/admin/books/{book_id}/publish", headers=_auth(student_a)).status_code
        == 403
    )
    client.post(f"/api/v1/admin/books/{book_id}/submit-review", headers=_auth(admin_token))
    pending = client.get("/api/v1/admin/content/pending-review", headers=_auth(admin_token)).json()
    assert any(item["id"] == book_id and item["status"] == "pending_review" for item in pending)

    pub_book = client.post(f"/api/v1/admin/books/{book_id}/publish", headers=_auth(admin_token))
    assert pub_book.status_code == 200
    assert pub_book.json()["status"] == "published"
    assert pub_book.json()["published_at"] is not None

    # Student can now see and read the published textbook and its chapters
    stu_books = client.get("/api/v1/books?search=Matrices", headers=_auth(student_a)).json()
    assert stu_books["total"] == 1  # Chapter-title search matches book!
    stu_pdf = client.get(f"/api/v1/books/{book_id}/file", headers=_auth(student_a))
    assert stu_pdf.status_code == 200
    assert stu_pdf.content.startswith(b"%PDF-")

    # 4. Learning Material linked to Chapter 1 (tests chapter dependent deletion guard!)
    mat_resp = client.post(
        "/api/v1/admin/learning-materials",
        data={
            "title": "Chapter 1 Matrices Solved Exercises",
            "material_type": "solved_exercises",
            "board_id": refs["board_id"],
            "class_id": refs["class_id"],
            "subject_id": refs["math_id"],
            "chapter_id": ch1_id,
            "academic_session_id": refs["session_id"],
            "language": "english",
            "copyright_status": "permission_granted",
        },
        files={"file": ("ch1_notes.pdf", _make_valid_pdf_bytes(2), "application/pdf")},
        headers=_auth(admin_token),
    )
    assert mat_resp.status_code == 201
    mat_id = mat_resp.json()["id"]
    client.post(f"/api/v1/admin/learning-materials/{mat_id}/publish", headers=_auth(admin_token))

    # Attempting to delete Chapter 1 without force=true must fail with 409
    del_ch = client.delete(f"/api/v1/admin/chapters/{ch1_id}", headers=_auth(admin_token))
    assert del_ch.status_code == 409

    # 5. Past Paper, Model Paper, and Pairing Scheme upload + publish
    pp_resp = client.post(
        "/api/v1/admin/past-papers",
        data={
            "title": "BISE Lahore Class 9 Mathematics Annual 2024",
            "board_id": refs["board_id"],
            "class_id": refs["class_id"],
            "subject_id": refs["math_id"],
            "exam_year": "2024",
            "exam_type": "annual",
            "session": "Morning",
            "paper_type": "combined",
            "language": "english",
            "total_marks": "75",
            "duration_minutes": "150",
            "copyright_status": "official_open",
        },
        files={"file": ("math_2024.pdf", _make_valid_pdf_bytes(2), "application/pdf")},
        headers=_auth(admin_token),
    )
    assert pp_resp.status_code == 201
    pp_id = pp_resp.json()["id"]
    client.post(f"/api/v1/admin/past-papers/{pp_id}/publish", headers=_auth(admin_token))

    mp_resp = client.post(
        "/api/v1/admin/model-papers",
        data={
            "title": "Class 9 Mathematics Official Model Paper",
            "board_id": refs["board_id"],
            "class_id": refs["class_id"],
            "subject_id": refs["math_id"],
            "academic_session_id": refs["session_id"],
            "paper_type": "combined",
            "language": "english",
            "total_marks": "75",
            "copyright_status": "official_open",
        },
        files={"file": ("model_math.pdf", _make_valid_pdf_bytes(2), "application/pdf")},
        headers=_auth(admin_token),
    )
    assert mp_resp.status_code == 201
    mp_id = mp_resp.json()["id"]
    client.post(f"/api/v1/admin/model-papers/{mp_id}/publish", headers=_auth(admin_token))

    ps_resp = client.post(
        "/api/v1/admin/pairing-schemes",
        data={
            "title": "Class 9 Mathematics Pairing Scheme 2026",
            "board_id": refs["board_id"],
            "class_id": refs["class_id"],
            "subject_id": refs["math_id"],
            "academic_session_id": refs["session_id"],
            "scheme_year": "2026",
            "language": "english",
            "is_verified": "true",
            "source_name": "BISE Lahore Official Circular",
            "copyright_status": "official_open",
        },
        files={"file": ("scheme_math.pdf", _make_valid_pdf_bytes(1), "application/pdf")},
        headers=_auth(admin_token),
    )
    assert ps_resp.status_code == 201
    ps_id = ps_resp.json()["id"]
    client.post(f"/api/v1/admin/pairing-schemes/{ps_id}/publish", headers=_auth(admin_token))

    # Student filters past papers by year & subject
    filtered_pp = client.get(
        f"/api/v1/past-papers?subject_id={refs['math_id']}&exam_year=2024",
        headers=_auth(student_a),
    ).json()
    assert filtered_pp["total"] == 1
    assert filtered_pp["items"][0]["id"] == pp_id

    # Student Library Overview counts come directly from real DB rows
    overview = client.get("/api/v1/library/overview", headers=_auth(student_a)).json()
    math_card = next(c for c in overview["subject_cards"] if c["subject_id"] == refs["math_id"])
    assert math_card["books_count"] == 1
    assert math_card["materials_count"] == 1
    assert math_card["past_papers_count"] == 1
    assert math_card["model_papers_count"] == 1
    assert math_card["pairing_schemes_count"] == 1

    # 6. Bookmarks: create, prevent duplicate, prevent cross-student IDOR
    bm1 = client.post(
        "/api/v1/bookmarks",
        json={"resource_type": "book", "resource_id": book_id},
        headers=_auth(student_a),
    )
    assert bm1.status_code == 201
    bm1_id = bm1.json()["id"]

    # Duplicate bookmark rejected
    dup_bm = client.post(
        "/api/v1/bookmarks",
        json={"resource_type": "book", "resource_id": book_id},
        headers=_auth(student_a),
    )
    assert dup_bm.status_code == 409

    # Student B sees 0 bookmarks and cannot delete Student A's bookmark
    assert len(client.get("/api/v1/bookmarks", headers=_auth(student_b)).json()) == 0
    assert (
        client.delete(f"/api/v1/bookmarks/{bm1_id}", headers=_auth(student_b)).status_code == 404
    )
    assert (
        client.delete(f"/api/v1/bookmarks/{bm1_id}", headers=_auth(student_a)).status_code == 200
    )

    # 7. Archiving hides resources from default student searches
    arch = client.post(f"/api/v1/admin/pairing-schemes/{ps_id}/archive", headers=_auth(admin_token))
    assert arch.status_code == 200
    assert (
        client.get("/api/v1/pairing-schemes", headers=_auth(student_a)).json()["total"] == 0
    )

    # 8. Admin Content Statistics & Recent Activity
    stats = client.get("/api/v1/admin/content/statistics", headers=_auth(admin_token)).json()
    assert stats["total_books"] == 1
    assert stats["total_chapters"] == 2
    assert stats["total_learning_materials"] == 1
    assert stats["total_past_papers"] == 1
    assert stats["total_model_papers"] == 1
    assert stats["total_pairing_schemes"] == 1
    assert stats["published_count"] == 4
    assert stats["archived_count"] == 1

    recent = client.get("/api/v1/admin/content/recent", headers=_auth(admin_token)).json()
    assert len(recent["recently_uploaded"]) >= 5
    assert len(recent["recent_audit_logs"]) >= 5
