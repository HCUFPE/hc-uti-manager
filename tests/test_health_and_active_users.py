import os
import sys
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

# Garante que `src/` esteja no sys.path igual ao src/main.py
SRC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src"))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from auth.auth import AuthHandler, ACTIVE_USER_WINDOW_SECONDS, auth_handler
from routers import health as health_router_module
from routers import auth as auth_router_module
from resources.database import get_app_db_session


class _FakeSessionContext:
    def __init__(self, should_fail: bool = False, error_msg: str = "db failure"):
        self.should_fail = should_fail
        self.error_msg = error_msg

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def execute(self, *args, **kwargs):
        if self.should_fail:
            raise RuntimeError(self.error_msg)
        return MagicMock()


class _FakeDbManager:
    def __init__(self, should_fail: bool = False, error_msg: str = "db failure"):
        self.should_fail = should_fail
        self.error_msg = error_msg

    def async_session_maker(self):
        return _FakeSessionContext(self.should_fail, self.error_msg)


def _create_health_app(app_db=None, aghu_db=None) -> FastAPI:
    test_app = FastAPI()
    test_app.include_router(health_router_module.router)
    test_app.state.app_db = app_db
    test_app.state.aghu_db = aghu_db
    return test_app


@pytest.fixture(autouse=True)
def reset_active_users():
    auth_handler._active_users.clear()
    yield
    auth_handler._active_users.clear()


def test_active_users_dedup_and_expiration(monkeypatch):
    handler = AuthHandler()
    now = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])

    handler.register_user_activity("Daniel.Turmina")
    handler.register_user_activity("  daniel.turmina ")
    handler.register_user_activity("maria.silva")

    assert handler.get_active_users_count() == 2

    # Avança 10 minutos: ambos continuam ativos
    now[0] += 10 * 60
    assert handler.get_active_users_count() == 2

    # Apenas daniel.turmina faz nova requisição
    handler.register_user_activity("daniel.turmina")

    # Avança mais 6 minutos (total 16 min para maria, 6 min para daniel)
    now[0] += 6 * 60
    assert handler.get_active_users_count() == 1
    assert "maria.silva" not in handler._active_users
    assert "daniel.turmina" in handler._active_users

    # Remoção explícita
    handler.remove_user_activity("DANIEL.TURMINA")
    assert handler.get_active_users_count() == 0


def test_decode_token_registers_activity(monkeypatch):
    handler = AuthHandler()
    monkeypatch.setattr("auth.auth.JWT_SECRET", "test-secret-key-1234567890")
    monkeypatch.setattr("auth.auth.AUTH_ENABLED", True)

    token = handler.create_access_token({"username": "joao.medico", "perfil": "UTI"})
    payload = handler.decode_token(token)

    assert payload["username"] == "joao.medico"
    assert handler.get_active_users_count() == 1


def test_logout_removes_active_user_via_bearer(monkeypatch):
    monkeypatch.setattr("auth.auth.JWT_SECRET", "test-secret-key-1234567890")
    token = auth_handler.create_access_token({"username": "enf.uti", "perfil": "UTI"})
    auth_handler.register_user_activity("enf.uti")
    assert auth_handler.get_active_users_count() == 1

    test_app = FastAPI()
    test_app.include_router(auth_router_module.router)

    async def fake_db():
        yield AsyncMock()

    test_app.dependency_overrides[get_app_db_session] = fake_db
    client = TestClient(test_app)

    res = client.post("/api/logout", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert auth_handler.get_active_users_count() == 0


def test_health_all_databases_connected(monkeypatch):
    monkeypatch.setenv("MOCK_BEDS", "false")
    auth_handler.register_user_activity("user1")
    auth_handler.register_user_activity("user2")

    app = _create_health_app(app_db=_FakeDbManager(), aghu_db=_FakeDbManager())
    client = TestClient(app)
    res = client.get("/api/health")

    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["active_users"] == 2
    assert data["databases"]["app_db"] == "connected"
    assert data["databases"]["aghu_postgres"] == "connected"


def test_health_aghu_failure_real_mode_returns_degraded_503(monkeypatch):
    monkeypatch.setenv("MOCK_BEDS", "false")

    app = _create_health_app(
        app_db=_FakeDbManager(),
        aghu_db=_FakeDbManager(should_fail=True, error_msg="password authentication failed"),
    )
    client = TestClient(app)
    res = client.get("/api/health")

    assert res.status_code == 503
    data = res.json()
    assert data["status"] == "degraded"
    assert data["databases"]["app_db"] == "connected"
    assert "error: password authentication failed" in data["databases"]["aghu_postgres"]


def test_health_aghu_missing_real_mode_returns_degraded_503(monkeypatch):
    monkeypatch.setenv("MOCK_BEDS", "false")

    app = _create_health_app(app_db=_FakeDbManager(), aghu_db=None)
    client = TestClient(app)
    res = client.get("/api/health")

    assert res.status_code == 503
    data = res.json()
    assert data["status"] == "degraded"
    assert data["databases"]["aghu_postgres"] == "disabled_or_not_configured"


def test_health_aghu_failure_mock_mode_remains_healthy_200(monkeypatch):
    monkeypatch.setenv("MOCK_BEDS", "true")

    app = _create_health_app(
        app_db=_FakeDbManager(),
        aghu_db=_FakeDbManager(should_fail=True, error_msg="network unreachable"),
    )
    client = TestClient(app)
    res = client.get("/api/health")

    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert "error: network unreachable" in data["databases"]["aghu_postgres"]


def test_health_app_db_failure_returns_unhealthy_503(monkeypatch):
    monkeypatch.setenv("MOCK_BEDS", "false")

    app = _create_health_app(
        app_db=_FakeDbManager(should_fail=True, error_msg="sqlite locked"),
        aghu_db=_FakeDbManager(),
    )
    client = TestClient(app)
    res = client.get("/api/health")

    assert res.status_code == 503
    data = res.json()
    assert data["status"] == "unhealthy"
    assert "error: sqlite locked" in data["databases"]["app_db"]


def test_health_active_users_exception_fallback(monkeypatch):
    monkeypatch.setenv("MOCK_BEDS", "false")

    def boom():
        raise RuntimeError("unexpected")

    monkeypatch.setattr(auth_handler, "get_active_users_count", boom)

    app = _create_health_app(app_db=_FakeDbManager(), aghu_db=_FakeDbManager())
    client = TestClient(app)
    res = client.get("/api/health")

    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["active_users"] == 0
