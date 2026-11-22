import sys
import tempfile
import shutil
from pathlib import Path
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

backend_path = Path(__file__).resolve().parent.parent
if str(backend_path) not in sys.path:
    sys.path.insert(0, str(backend_path))

from app.config import settings
import app.database as db_module

# Configure session-scoped temporary directory for test DB and storage
_test_tmp_dir = tempfile.mkdtemp(prefix="retail_test_")
_test_db_path = Path(_test_tmp_dir) / "test_retail.db"
_test_upload_dir = Path(_test_tmp_dir) / "uploads"
_test_output_dir = Path(_test_tmp_dir) / "outputs"
_test_upload_dir.mkdir(parents=True, exist_ok=True)
_test_output_dir.mkdir(parents=True, exist_ok=True)

# Point settings to isolated test paths
settings.DATABASE_URL = f"sqlite:///{_test_db_path}"
settings.UPLOAD_DIR = _test_upload_dir
settings.OUTPUT_DIR = _test_output_dir

# Rebind database engine and sessionmaker to test database
db_module.engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False,
)
db_module.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db_module.engine)

from app.main import app
from app.utils.helpers import seed_demo_data
from fastapi.testclient import TestClient


def override_get_db():
    db = db_module.SessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[db_module.get_db] = override_get_db


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    """Initializes schema and seeds demo data in the isolated test database."""
    db_module.init_db()
    db = db_module.SessionLocal()
    try:
        seed_demo_data(db)
    finally:
        db.close()
    yield
    # Cleanup temporary test directory
    try:
        shutil.rmtree(_test_tmp_dir, ignore_errors=True)
    except Exception:
        pass


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c
