"""SmartStudy AI — Automated Database Lifecycle, Migration, Backup & Recovery Verifier.

Tests:
1. Fresh database setup (`alembic upgrade head`).
2. Step-by-step incremental upgrade from 0001 -> 0007 without losing data.
3. Idempotent academic + gamification seeding.
4. Consistent online backup with SHA-256 checksum verification.
5. Simulated data loss & verified restoration from backup.
6. Connection failure handling & recovery check.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import sqlite3
import sys
import tempfile

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "apps" / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import build_engine  # noqa: E402
from app.models.academic import EducationBoard, Subject  # noqa: E402
from app.models.gamification import Achievement, GamificationRule  # noqa: E402
from app.utils.seed import seed_academic_data  # noqa: E402

REVISIONS = [
    "0001_initial_phase1",
    "0002_phase2_cms_library",
    "0003_phase3_planner_progress",
    "0004_phase4_ai_tutor_rag",
    "0005_phase5_past_paper_quiz_mock",
    "0006_phase6_fun_learning_gamification",
    "0007_phase7_performance_indexes",
]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _make_alembic_cfg(db_url: str) -> Config:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="smartstudy_db_verify_") as tmp:
        tmp_path = Path(tmp)

        # 1. Fresh DB setup -> head
        fresh_db = tmp_path / "fresh.db"
        fresh_url = f"sqlite:///{fresh_db}"
        command.upgrade(_make_alembic_cfg(fresh_url), "head")
        eng_fresh = build_engine(fresh_url)
        tables = sorted(inspect(eng_fresh).get_table_names())
        assert len(tables) >= 40, f"Expected >=40 tables after all migrations, got {len(tables)}"
        eng_fresh.dispose()
        print(f"[PASS] 1. Fresh DB setup: {len(tables)} tables created at head.")

        # 2. Step-by-step upgrade preserving data from 0001 -> 0007
        inc_db = tmp_path / "incremental.db"
        inc_url = f"sqlite:///{inc_db}"
        cfg_inc = _make_alembic_cfg(inc_url)
        command.upgrade(cfg_inc, REVISIONS[0])

        # Insert a real Phase 1 board record before subsequent upgrades
        eng_inc = build_engine(inc_url)
        try:
            with eng_inc.begin() as conn:
                conn.execute(
                    text(
                        "INSERT INTO education_boards (id, name, code, authority_type, is_active, created_at, updated_at) "
                        "VALUES ('11111111111111111111111111111111', 'BISE Lahore', 'BISE_LHR', 'BISE', 1, "
                        "'2026-01-01 00:00:00', '2026-01-01 00:00:00')"
                    )
                )
        finally:
            eng_inc.dispose()

        for rev in REVISIONS[1:]:
            command.upgrade(cfg_inc, rev)

        eng_inc = build_engine(inc_url)
        SessionLocal = sessionmaker(bind=eng_inc, autocommit=False, autoflush=False)
        with SessionLocal() as db:
            # Verify earlier data survived all 6 subsequent migrations
            existing = db.scalar(select(EducationBoard).where(EducationBoard.code == "BISE_LHR"))
            assert existing is not None, "Pre-existing Phase 1 row lost during upgrade!"
            # 3. Idempotent seed run twice
            seed_academic_data(db)
            seed_academic_data(db)
            boards_count = len(db.scalars(select(EducationBoard)).all())
            subjects_count = len(db.scalars(select(Subject)).all())
            rules_count = len(db.scalars(select(GamificationRule)).all())
            ach_count = len(db.scalars(select(Achievement)).all())
            assert boards_count == 9, f"Expected 9 Punjab boards, got {boards_count}"
            assert rules_count == 8, f"Expected 8 seeded rules, got {rules_count}"
            assert ach_count == 18, f"Expected 18 seeded achievements, got {ach_count}"
        eng_inc.dispose()
        print(
            f"[PASS] 2-3. Incremental upgrades 0001->0007 + idempotent seed verified "
            f"(boards={boards_count}, subjects={subjects_count}, rules={rules_count}, achievements={ach_count})."
        )

        # 4. Online consistent backup + SHA-256 checksum
        backup_file = tmp_path / "backup.db"
        src_conn = sqlite3.connect(str(inc_db))
        dst_conn = sqlite3.connect(str(backup_file))
        try:
            src_conn.backup(dst_conn)
        finally:
            dst_conn.close()
            src_conn.close()
        checksum = _sha256(backup_file)
        assert backup_file.stat().st_size > 0
        print(f"[PASS] 4. Online backup created ({backup_file.stat().st_size} bytes, sha256={checksum[:12]}...).")

        # 5. Simulate accidental data deletion and verify full restore
        broken_conn = sqlite3.connect(str(inc_db))
        broken_conn.execute("DELETE FROM achievements")
        broken_conn.commit()
        broken_conn.close()

        assert _sha256(backup_file) == checksum, "Backup checksum mismatch!"
        restored_db = tmp_path / "restored.db"
        r_src = sqlite3.connect(str(backup_file))
        r_dst = sqlite3.connect(str(restored_db))
        try:
            r_src.backup(r_dst)
        finally:
            r_dst.close()
            r_src.close()

        eng_restored = build_engine(f"sqlite:///{restored_db}")
        with eng_restored.connect() as conn:
            restored_ach = conn.execute(text("SELECT count(*) FROM achievements")).scalar_one()
            restored_ver = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
            assert restored_ach == ach_count
            assert restored_ver == "0007_phase7_performance_indexes"
        eng_restored.dispose()
        print(f"[PASS] 5. Verified restore fidelity (alembic={restored_ver}, achievements={restored_ach}).")

        # 6. Connection failure recovery check
        bad_eng = build_engine(f"sqlite:///{tmp_path / 'nonexistent_dir' / 'missing.db'}")
        failed_as_expected = False
        try:
            with bad_eng.connect() as conn:
                conn.execute(text("SELECT 1"))
        except OperationalError:
            failed_as_expected = True
        finally:
            bad_eng.dispose()
        assert failed_as_expected, "Expected OperationalError on unreachable DB path"

        # Confirm healthy engine recovers cleanly immediately afterward
        ok_eng = build_engine(f"sqlite:///{restored_db}")
        with ok_eng.connect() as conn:
            assert conn.execute(text("SELECT 1")).scalar_one() == 1
        ok_eng.dispose()
        print("[PASS] 6. Connection failure handling & recovery verified.")

    print("\nALL DATABASE LIFECYCLE, MIGRATION, BACKUP & RESTORE CHECKS PASSED!")


if __name__ == "__main__":
    main()

