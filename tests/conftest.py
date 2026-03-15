import os
import sys
from unittest.mock import MagicMock
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

os.environ['SECRET_KEY'] = 'test-secret'
TEST_DATABASE_URL = 'sqlite:///./test_db.sqlite3'
os.environ['DATABASE_URL'] = TEST_DATABASE_URL

_redis_mock = MagicMock()
_redis_mock.get.return_value = None

class _FakeRedis:
    @staticmethod
    def from_url(url):
        return _redis_mock

_fake_redis = MagicMock()
_fake_redis.Redis = _FakeRedis
sys.modules['redis'] = _fake_redis

from app.database import Base, get_db
from app.main import app

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={'check_same_thread': False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
Base.metadata.create_all(bind=test_engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c

@pytest.fixture(autouse=True)
def clean_db():
    yield
    with test_engine.begin() as conn:
        conn.execute(text('DELETE FROM links'))
        conn.execute(text('DELETE FROM users'))