from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.security import hash_password
from app.database import Base, get_db
from app.main import create_app
from app.models.user import User, UserRole
from tests.conftest import TestingSessionLocal


@pytest.fixture()
def api_client():
    app = create_app()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def _create_admin_and_login(client: TestClient) -> dict[str, str]:
    with TestingSessionLocal() as db:
        admin = User(
            name="Admin",
            email="admin@test.com",
            password_hash=hash_password("Admin123!"),
            role=UserRole.ADMIN,
        )
        db.add(admin)
        db.commit()
    res = client.post("/api/auth/login", json={"email": "admin@test.com", "password": "Admin123!"})
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['token']}"}


def _register_and_login(client: TestClient, email: str = "user@test.com", name: str = "User") -> dict[str, str]:
    reg = client.post("/api/auth/register", json={"name": name, "email": email, "password": "Password123"})
    assert reg.status_code == 201
    assert "passwordHash" not in reg.json()
    assert reg.json()["role"] == "USER"
    login = client.post("/api/auth/login", json={"email": email, "password": "Password123"})
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['token']}"}


def test_auth_flow_and_protection(api_client):
    user_headers = _register_and_login(api_client)

    # Duplicate email -> 409
    dup = api_client.post(
        "/api/auth/register",
        json={"name": "Dup", "email": "user@test.com", "password": "Password123"},
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "EMAIL_EXISTS"

    # Bad login -> 401
    bad = api_client.post("/api/auth/login", json={"email": "user@test.com", "password": "wrong"})
    assert bad.status_code == 401

    # Protected route without/bad token -> 401
    assert api_client.get("/api/events").status_code == 401
    assert api_client.get("/api/events", headers={"Authorization": "Bearer invalid"}).status_code == 401

    # Normal user blocked from admin endpoint -> 403
    future_dt = (datetime.now(timezone.utc) + timedelta(days=5)).isoformat()
    res = api_client.post(
        "/api/events",
        headers=user_headers,
        json={
            "code": "E1",
            "name": "Concert",
            "venue": "Hall",
            "category": "concert",
            "dateTime": future_dt,
            "price": 500,
            "seatsAvailable": 10,
        },
    )
    assert res.status_code == 403


def test_events_crud_search_and_add_seats(api_client):
    admin_h = _create_admin_and_login(api_client)
    user_h = _register_and_login(api_client)

    now = datetime.now(timezone.utc)
    past_dt = (now - timedelta(days=1)).isoformat()
    soon_dt = (now + timedelta(days=2)).isoformat()
    later_dt = (now + timedelta(days=10)).isoformat()

    # Create past, soon, and later events
    api_client.post(
        "/api/events",
        headers=admin_h,
        json={"code": "PAST1", "name": "Old Show", "venue": "Hall", "category": "theatre", "dateTime": past_dt, "price": 100, "seatsAvailable": 10},
    )
    e_later = api_client.post(
        "/api/events",
        headers=admin_h,
        json={"code": "LATER", "name": "Rock Fest", "venue": "Mumbai Arena", "category": "concert", "dateTime": later_dt, "price": 1200, "seatsAvailable": 5},
    )
    assert e_later.status_code == 201
    later_id = e_later.json()["id"]

    e_soon = api_client.post(
        "/api/events",
        headers=admin_h,
        json={"code": "SOON", "name": "AI Summit", "venue": "Delhi Expo", "category": "conference", "dateTime": soon_dt, "price": 800, "seatsAvailable": 20},
    )
    assert e_soon.status_code == 201
    soon_id = e_soon.json()["id"]

    # Duplicate code -> 409
    dup = api_client.post(
        "/api/events",
        headers=admin_h,
        json={"code": "SOON", "name": "Dup", "venue": "V", "category": "sports", "dateTime": soon_dt, "price": 10, "seatsAvailable": 5},
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "EVENT_CODE_EXISTS"

    # List upcoming events -> soonest first, excludes past
    listed = api_client.get("/api/events", headers=user_h)
    assert listed.status_code == 200
    assert [e["code"] for e in listed.json()] == ["SOON", "LATER"]

    # Search route works (not confused with /{id}) and filters with AND
    searched = api_client.get("/api/events/search?q=rock&category=concert&minPrice=1000", headers=user_h)
    assert searched.status_code == 200
    assert [e["code"] for e in searched.json()] == ["LATER"]

    # Invalid range -> 400
    assert api_client.get("/api/events/search?minPrice=500&maxPrice=100", headers=user_h).status_code == 400

    # Update event without changing seatsAvailable
    upd = api_client.put(
        f"/api/events/{soon_id}",
        headers=admin_h,
        json={"code": "SOON", "name": "AI Summit Pro", "venue": "Delhi Expo", "category": "conference", "dateTime": soon_dt, "price": 950, "seatsAvailable": 999},
    )
    assert upd.status_code == 200
    assert upd.json()["name"] == "AI Summit Pro"
    assert upd.json()["seatsAvailable"] == 20

    # Add seats
    added = api_client.post(f"/api/events/{later_id}/add-seats", headers=admin_h, json={"seats": 10})
    assert added.status_code == 200
    assert added.json()["seatsAvailable"] == 15

    # Delete event without bookings -> 204
    deleted = api_client.delete(f"/api/events/{soon_id}", headers=admin_h)
    assert deleted.status_code == 204


def test_booking_cancel_and_concurrency(api_client):
    admin_h = _create_admin_and_login(api_client)
    u1_h = _register_and_login(api_client, "u1@test.com", "User One")
    u2_h = _register_and_login(api_client, "u2@test.com", "User Two")

    future_dt = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
    past_dt = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()

    ev = api_client.post(
        "/api/events",
        headers=admin_h,
        json={"code": "LIVE1", "name": "Live Show", "venue": "Arena", "category": "concert", "dateTime": future_dt, "price": 500, "seatsAvailable": 5},
    ).json()
    past_ev = api_client.post(
        "/api/events",
        headers=admin_h,
        json={"code": "OLD1", "name": "Started Show", "venue": "Arena", "category": "concert", "dateTime": past_dt, "price": 500, "seatsAvailable": 5},
    ).json()

    # Past event cannot be booked -> 409
    assert api_client.post(f"/api/events/{past_ev['id']}/book", headers=u1_h, json={"tickets": 1}).status_code == 409

    # Invalid ticket counts -> 400
    for bad_tickets in [0, -1, 1.5, "2"]:
        r = api_client.post(f"/api/events/{ev['id']}/book", headers=u1_h, json={"tickets": bad_tickets})
        assert r.status_code == 400

    # Book 2 tickets
    b1 = api_client.post(f"/api/events/{ev['id']}/book", headers=u1_h, json={"tickets": 2})
    assert b1.status_code == 201
    booking_id = b1.json()["id"]
    assert b1.json()["totalPrice"] == 1000.0
    assert b1.json()["status"] == "CONFIRMED"

    # Cannot delete event with confirmed booking -> 409
    del_err = api_client.delete(f"/api/events/{ev['id']}", headers=admin_h)
    assert del_err.status_code == 409
    assert del_err.json()["error"]["code"] == "EVENT_HAS_BOOKINGS"

    # Other user cannot cancel someone else's booking -> 403
    assert api_client.post(f"/api/bookings/{booking_id}/cancel", headers=u2_h).status_code == 403

    # Owner cancels -> 200 and seats restored to 5
    cancelled = api_client.post(f"/api/bookings/{booking_id}/cancel", headers=u1_h)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"
    assert cancelled.json()["canCancel"] is False

    # Cannot cancel twice -> 409
    assert api_client.post(f"/api/bookings/{booking_id}/cancel", headers=u1_h).status_code == 409

    # My bookings lists own bookings only
    assert len(api_client.get("/api/bookings/me", headers=u1_h).json()) == 1
    assert len(api_client.get("/api/bookings/me", headers=u2_h).json()) == 0


def test_concurrent_booking_never_oversells(tmp_path):
    db_file = tmp_path / "concurrent.db"
    conc_engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False, "timeout": 30})
    ConcSession = sessionmaker(autocommit=False, autoflush=False, bind=conc_engine)
    Base.metadata.create_all(bind=conc_engine)

    app = create_app()

    def override_get_db():
        db = ConcSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)

    with ConcSession() as db:
        db.add(User(name="Admin", email="cadmin@test.com", password_hash=hash_password("Admin123!"), role=UserRole.ADMIN))
        db.commit()

    admin_h = {"Authorization": f"Bearer {client.post('/api/auth/login', json={'email': 'cadmin@test.com', 'password': 'Admin123!'}).json()['token']}"}
    user_h = _register_and_login(client, "cuser@test.com", "Concurrent User")
    future_dt = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
    ev = client.post(
        "/api/events",
        headers=admin_h,
        json={"code": "CONC1", "name": "Limited Show", "venue": "Arena", "category": "concert", "dateTime": future_dt, "price": 500, "seatsAvailable": 5},
    ).json()

    def attempt_book(_):
        return client.post(f"/api/events/{ev['id']}/book", headers=user_h, json={"tickets": 1}).status_code

    with ThreadPoolExecutor(max_workers=10) as pool:
        statuses = list(pool.map(attempt_book, range(10)))

    conc_engine.dispose()
    assert statuses.count(201) == 5
    assert statuses.count(409) == 5
