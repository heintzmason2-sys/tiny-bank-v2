import jwt
from datetime import datetime, timedelta, timezone
from tiny_bank_v2.models import User
from tiny_bank_v2.extensions import db

def test_admin_ping_rejects_non_admin(client, app):
    with app.app_context():
        user = User(
            username="test_client",
            email="client@test.com",
            password_hash="test_hash"
        )
        db.session.add(user)
        db.session.commit()
        response = client.get("/api/admin/ping")
        assert response.status_code == 401
        token = jwt.encode(
            {
                "sub": str(user.id),
                "exp": datetime.now(timezone.utc) + timedelta(hours=1)
            },
            app.config["JWT_SECRET"],
            algorithm="HS256"
        )
        response = client.get(
            "/api/admin/ping",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 403
        assert response.json["code"] == "FORBIDDEN"

def test_admin_ping_allows_admin(client, app):
    with app.app_context():
        user = User(
            username="test_admin",
            email="admin@test.com",
            password_hash="test_hash",
            role="admin"
        )
        db.session.add(user)
        db.session.commit()
        token = jwt.encode(
            {
                "sub": str(user.id),
                "exp": datetime.now(timezone.utc) + timedelta(hours=1)
            },
            app.config["JWT_SECRET"],
            algorithm="HS256"
        )
        response = client.get(
            "/api/admin/ping",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert response.json["message"] == "admin ok"

def test_admin_ping_rejects_token_without_expiration(client, app):
    with app.app_context():
        user = User(
            username="test_no_exp",
            email="noexp@test.com",
            password_hash="test_hash"
        )
        db.session.add(user)
        db.session.commit()

        token = jwt.encode(
            {
                "sub": str(user.id)
            },
            app.config["JWT_SECRET"],
            algorithm="HS256"
        )

        response = client.get(
            "/api/admin/ping",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 401
        
def test_admin_ping_rejects_token_without_subject(client, app):
    with app.app_context():
        token = jwt.encode(
            {
                "exp": datetime.now(timezone.utc) + timedelta(hours=1)
            },
            app.config["JWT_SECRET"],
            algorithm="HS256"
        )

        response = client.get(
            "/api/admin/ping",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 401
def test_admin_ping_rejects_expired_token(client, app):
    with app.app_context():
        user = User(
            username="expired_user",
            email="expired@test.com",
            password_hash="test_hash"
        )
        db.session.add(user)
        db.session.commit()

        token = jwt.encode(
            {
                "sub": str(user.id),
                "exp": datetime.now(timezone.utc) - timedelta(hours=1)
            },
            app.config["JWT_SECRET"],
            algorithm="HS256"
        )

        response = client.get(
            "/api/admin/ping",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 401
        assert response.json["code"] == "TOKEN_EXPIRED"

