from collections.abc import Generator
import os
from pathlib import Path
import shutil
import tempfile

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.database import build_engine, get_db
from app.core.rate_limit import clear_rate_limit_buckets
from app.core.security import hash_password
from app.main import app
from app.models.user import User, UserRole
from app.utils.seed import seed_academic_data

BACKEND_DIR = Path(__file__).resolve().parents[1]


@pytest.fixture()
def db_session(monkeypatch: pytest.MonkeyPatch) -> Generator[Session, None, None]:
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    storage_dir = tempfile.mkdtemp(prefix="smartstudy_test_storage_")
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("LOCAL_STORAGE_PATH", storage_dir)
    monkeypatch.setenv("STORAGE_PROVIDER", "local")
    monkeypatch.setenv("EMBEDDING_PROVIDER", "local_lexical")
    monkeypatch.setenv("LLM_PROVIDER", "grounded_local")
    monkeypatch.setenv("OCR_ENABLED", "false")
    get_settings.cache_clear()
    clear_rate_limit_buckets()
    db_url = f"sqlite:///{db_path}"

    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(alembic_cfg, "head")

    engine = build_engine(db_url)
    TestingSessionLocal = sessionmaker(
        bind=engine, autocommit=False, autoflush=False, expire_on_commit=False
    )
    session = TestingSessionLocal()
    try:
        seed_academic_data(session)
        # Seed a test admin account directly for RBAC and Admin CRUD tests
        admin = User(
            full_name="Platform Admin",
            email="admin@smartstudy.pk",
            password_hash=hash_password("AdminPass123!"),
            role=UserRole.ADMIN,
            is_active=True,
            is_verified=True,
        )
        session.add(admin)
        session.commit()
        yield session
    finally:
        session.close()
        engine.dispose()
        get_settings.cache_clear()
        if os.path.exists(db_path):
            os.remove(db_path)
        shutil.rmtree(storage_dir, ignore_errors=True)


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
