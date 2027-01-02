import jwt
from datetime import datetime, timedelta, timezone
from werkzeug.security import check_password_hash, generate_password_hash
from tiny_bank_v2.models import User
from tiny_bank_v2.extensions import db

def test_login_strips_username_whitespace(client, app):
    with app.app_context():

        user = User(
            username="test_login",
            email="login@test.com",
            password_hash=generate_password_hash("password123")
        )
        db.session.add(user)
        db.session.commit()

        response = client.post(
            "/api/login",
            json={
                "username": "  test_login  ",
                "password": "password123"
            }
        )

        assert response.status_code == 200
        assert "access_token" in response.json

def test_login_token_contains_actual_user_role(client, app):
    with app.app_context():
        user = User(
            username="role_admin",
            email="role_admin@test.com",
            password_hash=generate_password_hash("password123"),
            role="admin"
        )
        db.session.add(user)
        db.session.commit()


        user.password_hash = generate_password_hash("password123")
        db.session.commit()

        response = client.post(
            "/api/login",
            json={
                "username": "role_admin",
                "password": "password123"
            }
        )

        assert response.status_code == 200

        token = response.json["access_token"]
        payload = jwt.decode(
            token,
            app.config["JWT_SECRET"],
            algorithms=["HS256"]
        )

        assert payload["role"] == "admin"
def test_registration_rejects_non_object_json(client):
    response = client.post(
        "/api/register",
        json=["email", "username", "password"]
    )

    assert response.status_code == 400
    assert response.json["code"] == "VALIDATION_ERROR"

def test_registration_rejects_username_under_3_characters_after_stripping(client):
    response = client.post(
        "/api/register",
        json={
            "email": "shortname@test.com",
            "username": "  ab  ",
            "password": "securepass123"
        }
    )

    assert response.status_code == 400
    assert response.json["code"] == "VALIDATION_ERROR"
    assert "username" in response.json["errors"]

def test_registration_rejects_whitespace_only_password(client):
    response = client.post(
        "/api/register",
        json={
            "email": "spacepassword@test.com",
            "username": "spacepassword",
            "password": "        "
        }
    )

    assert response.status_code == 400
    assert response.json["code"] == "VALIDATION_ERROR"
    assert "password" in response.json["errors"]

def test_registration_rejects_password_under_8_characters(client):
    response = client.post(
        "/api/register",
        json={
            "email": "shortpassword@test.com",
            "username": "shortpassword",
            "password": "abc1234"
        }
    )

    assert response.status_code == 400
    assert response.json["code"] == "VALIDATION_ERROR"
    assert "password" in response.json["errors"]

def test_registration_stores_hashed_password(client, app):
    password = "securepass123"

    response = client.post(
        "/api/register",
        json={
            "email": "hashed@test.com",
            "username": "hasheduser",
            "password": password
        }
    )

    assert response.status_code == 201

    with app.app_context():
        user = User.query.filter_by(username="hasheduser").first()

        assert user is not None
        assert user.password_hash != password
        assert check_password_hash(user.password_hash, password)

def test_registration_rejects_duplicate_email(client, app):
    with app.app_context():
        user = User(
            email="duplicate@test.com",
            username="originaluser",
            password_hash="existing_hash"
        )
        db.session.add(user)
        db.session.commit()

    response = client.post(
        "/api/register",
        json={
            "email": "duplicate@test.com",
            "username": "differentuser",
            "password": "securepass123"
        }
    )

    assert response.status_code == 409
    assert response.json["code"] == "DUPLICATE_USER"

def test_registration_rejects_duplicate_username(client, app):
    with app.app_context():
        user = User(
            email="original@test.com",
            username="takenuser",
            password_hash="existing_hash"
        )
        db.session.add(user)
        db.session.commit()

    response = client.post(
        "/api/register",
        json={
            "email": "different@test.com",
            "username": "takenuser",
            "password": "securepass123"
        }
    )

    assert response.status_code == 409
    assert response.json["code"] == "DUPLICATE_USER"

def test_user_can_register_successfully(client, app):
    response = client.post(
        "/api/register",
        json={
            "email": "newuser@test.com",
            "username": "newuser",
            "password": "securepass123"
        }
    )

    assert response.status_code == 201
    assert response.json["email"] == "newuser@test.com"
    assert response.json["username"] == "newuser"
    assert "id" in response.json
    assert "created_at" in response.json

    with app.app_context():
        user = User.query.filter_by(username="newuser").first()

        assert user is not None
        assert user.role == "client"
  
def test_registration_rejects_username_over_30_characters(client):
    response = client.post(
        "/api/register",
        json={
            "email": "toolong@test.com",
            "username": "a" * 31,
            "password": "securepass123"
        }
    )

    assert response.status_code == 400
    assert response.json["code"] == "VALIDATION_ERROR"
    assert "username" in response.json["errors"]

def test_registration_rejects_invalid_email_format(client):
    response = client.post(
        "/api/register",
        json={
            "email": "notanemail",
            "username": "invalidemail",
            "password": "securepass123"
        }
    )

    assert response.status_code == 400
    assert response.json["code"] == "VALIDATION_ERROR"
    assert "email" in response.json["errors"]

def test_login_rejects_non_object_json(client):
    response = client.post(
        "/api/login",
        json=[]
    )

    assert response.status_code == 400
    assert response.json["code"] == "VALIDATION_ERROR"

def test_login_returns_generic_error_for_invalid_credentials(client):
    # Register a user
    client.post(
        "/api/register",
        json={
            "email": "login@example.com",
            "username": "loginuser",
            "password": "securepass123"
        }
    )

    # Attempt login with an incorrect password
    wrong_password = client.post(
        "/api/login",
        json={
            "username": "loginuser",
            "password": "wrongpassword123"
        }
    )

    # Attempt login with a nonexistent username
    wrong_username = client.post(
        "/api/login",
        json={
            "username": "unknownuser",
            "password": "securepass123"
        }
    )

    assert wrong_password.status_code == 401
    assert wrong_username.status_code == 401

    assert wrong_password.json == wrong_username.json
    assert wrong_password.json["code"] == "INVALID_CREDENTIALS"


