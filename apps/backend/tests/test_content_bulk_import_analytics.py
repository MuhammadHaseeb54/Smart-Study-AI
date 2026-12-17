"""Parts 3, 7 & 8 — Bulk PDF + CSV Import, Duplicate Detection & Admin Content Coverage Analytics Tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.test_phase4_ai_tutor_rag import make_text_pdf_bytes


def _login_admin(client: TestClient) -> dict[str, str]:
    r = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@smartstudy.pk", "password": "AdminPass123!"},
        headers={"X-Client-Type": "mobile"},
    )
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_bulk_csv_pdf_import_duplicate_detection_and_coverage_analytics(client: TestClient) -> None:
    admin_hdrs = _login_admin(client)

    # 1. Verify downloadable CSV template has all 12 required headers
    tpl = client.get("/api/v1/admin/content/import-template", headers=admin_hdrs)
    assert tpl.status_code == 200
    header_line = tpl.text.splitlines()[0]
    for col in (
        "content_type",
        "title",
        "class",
        "board",
        "subject",
        "academic_session",
        "year",
        "medium",
        "publisher",
        "source_url",
        "document_filename",
        "verification_status",
    ):
        assert col in header_line

    # 2. Bulk upload 3 valid PDFs + 1 duplicate row + 1 missing file row
    # Note: Even though row 1 requests verification_status=verified, backend MUST hold it in pending_review!
    csv_content = "\n".join(
        [
            header_line,
            "textbook,PCTB Physics Class 9 Bulk,Class 9,BISE Lahore,Physics,2025-2026,2025,english,PCTB,https://pctb.punjab.gov.pk,phy9.pdf,verified",
            "past_paper,BISE Lahore Physics 2024 Bulk,Class 9,BISE Lahore,Physics,2025-2026,2024,english,BISE Lahore,,pp_phy_2024.pdf,pending_verification",
            "model_paper,BISE Lahore Physics Model 2026,Class 9,BISE Lahore,Physics,2025-2026,2026,english,BISE Lahore,,mp_phy_2026.pdf,pending_verification",
            "textbook,PCTB Physics Class 9 Bulk,Class 9,BISE Lahore,Physics,2025-2026,2025,english,PCTB,,phy9.pdf,pending_verification",
            "pairing_scheme,Missing File Scheme,Class 9,BISE Lahore,Physics,2025-2026,2026,english,BISE Lahore,,not_attached.pdf,pending_verification",
        ]
    ).encode("utf-8")

    pdf1 = make_text_pdf_bytes(["Physics Class 9 Chapter 1 Physical Quantities"])
    pdf2 = make_text_pdf_bytes(["BISE Lahore Physics Annual Paper 2024"])
    pdf3 = make_text_pdf_bytes(["BISE Lahore Physics Model Paper 2026"])

    resp = client.post(
        "/api/v1/admin/content/bulk-import",
        files=[
            ("metadata_csv", ("batch.csv", csv_content, "text/csv")),
            ("files", ("phy9.pdf", pdf1, "application/pdf")),
            ("files", ("pp_phy_2024.pdf", pdf2, "application/pdf")),
            ("files", ("mp_phy_2026.pdf", pdf3, "application/pdf")),
        ],
        headers=admin_hdrs,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["total_rows"] == 5
    assert body["imported_count"] == 3
    assert body["duplicate_count"] == 1
    assert body["failed_count"] == 1

    # Verify imported items are strictly pending_review (NEVER auto-published!)
    imported_rows = [r for r in body["rows"] if r["outcome"] == "imported"]
    assert all(r["publication_status"] == "pending_review" for r in imported_rows)

    # 3. Verify Coverage Analytics reports exact real counts & missing slots
    boards = client.get("/api/v1/academics/boards").json()
    lahore = next(b for b in boards if b["code"] == "BISE_LHR")
    cls9 = next(c for c in client.get("/api/v1/academics/classes").json() if c["grade_number"] == 9)

    cov_before = client.get(
        f"/api/v1/admin/content/coverage-analytics?board_id={lahore['id']}&class_id={cls9['id']}",
        headers=admin_hdrs,
    )
    assert cov_before.status_code == 200, cov_before.text
    cb = cov_before.json()
    assert cb["total_textbooks"] == 1
    assert cb["published_textbooks"] == 0
    assert cb["pending_verification"] >= 3
    assert cb["total_past_papers"] == 1
    assert cb["total_model_papers"] == 1
    assert cb["slots_missing_textbooks"] == cb["total_syllabus_slots"]

    # Publish the imported textbook and verify published_textbooks & coverage update immediately
    book_id = imported_rows[0]["resource_id"]
    assert client.post(f"/api/v1/admin/books/{book_id}/publish", headers=admin_hdrs).status_code == 200

    cov_after = client.get(
        f"/api/v1/admin/content/coverage-analytics?board_id={lahore['id']}&class_id={cls9['id']}",
        headers=admin_hdrs,
    ).json()
    assert cov_after["published_textbooks"] == 1
    assert cov_after["slots_missing_textbooks"] == cb["slots_missing_textbooks"] - 1
