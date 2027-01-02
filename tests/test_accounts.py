import jwt
from datetime import datetime, timedelta, timezone
from sqlalchemy.exc import SQLAlchemyError
from tiny_bank_v2.models import User, Account
from tiny_bank_v2.extensions import db


def create_user(app, username, email):
    with app.app_context():
        user = User(
            username=username,
            email=email,
            password_hash="test_hash"
        )
        db.session.add(user)
        db.session.commit()
        return user.id


def get_auth_headers(app, user_id):
    with app.app_context():
        token = jwt.encode(
            {
                "sub": str(user_id),
                "exp": datetime.now(timezone.utc) + timedelta(hours=1)
            },
            app.config["JWT_SECRET"],
            algorithm="HS256"
        )

    return {"Authorization": f"Bearer {token}"}

def test_user_cannot_view_another_users_account(client, app):
    owner_id = create_user(app, "owner", "owner@test.com")
    other_user_id = create_user(app, "other", "other@test.com")

    with app.app_context():
        account = Account(
            account_number="123456789012",
            account_name="Savings",
            account_type="savings",
            balance=0,
            status="active",
            user_id=owner_id
        )
        db.session.add(account)
        db.session.commit()
        account_id = account.id

    headers = get_auth_headers(app, other_user_id)

    response = client.get(
        f"/api/accounts/{account_id}",
        headers=headers
    )

    assert response.status_code == 403
    assert response.json["code"] == "FORBIDDEN"

def test_user_cannot_update_another_users_account(client, app):
    owner_id = create_user(app, "owner2", "owner2@test.com")
    other_user_id = create_user(app, "other2", "other2@test.com")

    with app.app_context():
        account = Account(
            account_number="234567890123",
            account_name="Savings",
            account_type="savings",
            balance=0,
            status="active",
            user_id=owner_id
        )
        db.session.add(account)
        db.session.commit()
        account_id = account.id

    headers = get_auth_headers(app, other_user_id)

    response = client.patch(
        f"/api/accounts/{account_id}",
        json={"account_name": "Unauthorized Change"},
        headers=headers
    )

    assert response.status_code == 403
    assert response.json["code"] == "FORBIDDEN"

def test_user_cannot_close_another_users_account(client, app):
    owner_id = create_user(app, "owner3", "owner3@test.com")
    other_user_id = create_user(app, "other3", "other3@test.com")

    with app.app_context():
        account = Account(
            account_number="345678901234",
            account_name="Checking",
            account_type="checking",
            balance=0,
            status="active",
            user_id=owner_id
        )
        db.session.add(account)
        db.session.commit()
        account_id = account.id

    headers = get_auth_headers(app, other_user_id)

    response = client.delete(
        f"/api/accounts/{account_id}",
        headers=headers
    )

    assert response.status_code == 403

    with app.app_context():
        account = db.session.get(Account, account_id)
        assert account.status == "active"

def test_user_can_view_own_account(client, app):
    user_id = create_user(app, "owner4", "owner4@test.com")

    with app.app_context():
        account = Account(
            account_number="456789012345",
            account_name="My Savings",
            account_type="savings",
            balance=0,
            status="active",
            user_id=user_id
        )
        db.session.add(account)
        db.session.commit()
        account_id = account.id

    headers = get_auth_headers(app, user_id)

    response = client.get(
        f"/api/accounts/{account_id}",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["account_name"] == "My Savings"

def test_user_can_create_account(client, app):
    user_id = create_user(app, "creator", "creator@test.com")
    headers = get_auth_headers(app, user_id)

    response = client.post(
        "/api/accounts",
        json={
            "account_name": "My Checking",
            "account_type": "checking"
        },
        headers=headers
    )

    assert response.status_code == 201
    assert response.json["account_name"] == "My Checking"
    assert response.json["account_type"] == "checking"
    assert response.json["balance"] == "0.00"
    assert response.json["status"] == "active"
    assert response.json["user_id"] == user_id

def test_user_only_sees_own_accounts(client, app):
    user_id = create_user(app, "listing_user", "listing@test.com")
    other_user_id = create_user(app, "listing_other", "listing_other@test.com")

    with app.app_context():
        accounts = [
            Account(
                account_number="567890123456",
                account_name="My Checking",
                account_type="checking",
                balance=0,
                status="active",
                user_id=user_id
            ),
            Account(
                account_number="678901234567",
                account_name="Other Savings",
                account_type="savings",
                balance=0,
                status="active",
                user_id=other_user_id
            )
        ]
        db.session.add_all(accounts)
        db.session.commit()

    headers = get_auth_headers(app, user_id)

    response = client.get("/api/accounts", headers=headers)

    assert response.status_code == 200
    assert response.json["total"] == 1
    assert len(response.json["items"]) == 1
    assert response.json["items"][0]["account_name"] == "My Checking"

def test_user_can_close_own_account(client, app):
    user_id = create_user(app, "closer", "closer@test.com")

    with app.app_context():
        account = Account(
            account_number="789012345678",
            account_name="Old Checking",
            account_type="checking",
            balance=0,
            status="active",
            user_id=user_id
        )
        db.session.add(account)
        db.session.commit()
        account_id = account.id

    headers = get_auth_headers(app, user_id)

    response = client.delete(
        f"/api/accounts/{account_id}",
        headers=headers
    )

    assert response.status_code == 204

    with app.app_context():
        account = db.session.get(Account, account_id)
        assert account.status == "closed"

def test_user_can_update_own_account(client, app):
    user_id = create_user(app, "updater", "updater@test.com")

    with app.app_context():
        account = Account(
            account_number="890123456789",
            account_name="Old Savings",
            account_type="savings",
            balance=0,
            status="active",
            user_id=user_id
        )
        db.session.add(account)
        db.session.commit()
        account_id = account.id

    headers = get_auth_headers(app, user_id)

    response = client.patch(
        f"/api/accounts/{account_id}",
        json={"account_name": "New Savings"},
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["account_name"] == "New Savings"

def test_unauthenticated_user_cannot_view_accounts(client):
    response = client.get("/api/accounts")

    assert response.status_code == 401
    assert response.json["code"] == "UNAUTHORIZED"

def test_user_cannot_view_nonexistent_account(client, app):
    user_id = create_user(app, "missing_user", "missing@test.com")
    headers = get_auth_headers(app, user_id)

    response = client.get("/api/accounts/999999", headers=headers)

    assert response.status_code == 404
    assert response.json["code"] == "NOT_FOUND"

def test_user_cannot_create_account_without_required_fields(client, app):
    user_id = create_user(app, "invalid_user", "invalid@test.com")
    headers = get_auth_headers(app, user_id)

    response = client.post(
        "/api/accounts",
        json={"account_name": "Missing Account Type"},
        headers=headers
    )

    assert response.status_code == 400

def test_user_cannot_create_account_with_invalid_type(client, app):
    user_id = create_user(app, "invalid_type", "invalid_type@test.com")
    headers = get_auth_headers(app, user_id)

    response = client.post(
        "/api/accounts",
        json={
            "account_name": "My Account",
            "account_type": "investment"
        },
        headers=headers
    )

    assert response.status_code == 400
    assert response.json["code"] == "VALIDATION_ERROR"
    assert "account_type" in response.json["errors"]

def test_user_cannot_create_account_with_empty_name(client, app):
    user_id = create_user(app, "empty_name", "empty_name@test.com")
    headers = get_auth_headers(app, user_id)

    response = client.post(
        "/api/accounts",
        json={
            "account_name": "   ",
            "account_type": "checking"
        },
        headers=headers
    )

    assert response.status_code == 400
    assert response.json["code"] == "VALIDATION_ERROR"
    assert "account_name" in response.json["errors"]

def test_user_cannot_create_account_with_name_over_50_characters(client, app):
    user_id = create_user(app, "long_name", "long_name@test.com")
    headers = get_auth_headers(app, user_id)

    response = client.post(
        "/api/accounts",
        json={
            "account_name": "A" * 51,
            "account_type": "checking"
        },
        headers=headers
    )

    assert response.status_code == 400
    assert response.json["code"] == "VALIDATION_ERROR"
    assert "account_name" in response.json["errors"]

def test_user_cannot_create_account_with_non_string_name(client, app):
    user_id = create_user(app, "numeric_name", "numeric_name@test.com")
    headers = get_auth_headers(app, user_id)

    response = client.post(
        "/api/accounts",
        json={
            "account_name": 12345,
            "account_type": "checking"
        },
        headers=headers
    )

    assert response.status_code == 400
    assert response.json["code"] == "VALIDATION_ERROR"
    assert "account_name" in response.json["errors"]

def test_user_cannot_create_account_with_non_string_type(client, app):
    user_id = create_user(app, "numeric_type", "numeric_type@test.com")
    headers = get_auth_headers(app, user_id)

    response = client.post(
        "/api/accounts",
        json={
            "account_name": "My Account",
            "account_type": 123
        },
        headers=headers
    )

    assert response.status_code == 400
    assert response.json["code"] == "VALIDATION_ERROR"
    assert "account_type" in response.json["errors"]

def test_user_cannot_create_account_without_json_body(client, app):
    user_id = create_user(app, "no_json", "no_json@test.com")
    headers = get_auth_headers(app, user_id)

    response = client.post(
        "/api/accounts",
        headers=headers
    )

    assert response.status_code == 400
    assert response.json["code"] == "VALIDATION_ERROR"

def test_user_can_create_account_with_name_of_50_characters(client, app):
    user_id = create_user(app, "boundary_user", "boundary@test.com")
    headers = get_auth_headers(app, user_id)

    account_name = "A" * 50

    response = client.post(
        "/api/accounts",
        json={
            "account_name": account_name,
            "account_type": "checking"
        },
        headers=headers
    )

    assert response.status_code == 201
    assert response.json["account_name"] == account_name

def test_user_can_create_account_with_whitespace_and_mixed_case(client, app):
    user_id = create_user(app, "normalized_user", "normalized@test.com")
    headers = get_auth_headers(app, user_id)

    response = client.post(
        "/api/accounts",
        json={
            "account_name": "  My Savings  ",
            "account_type": "  SAVINGS  "
        },
        headers=headers
    )

    assert response.status_code == 201
    assert response.json["account_name"] == "My Savings"
    assert response.json["account_type"] == "savings"

def test_user_can_close_account_using_patch(client, app):
    user_id = create_user(app, "patch_closer", "patch_closer@test.com")

    with app.app_context():
        account = Account(
            account_number="901234567890",
            account_name="My Checking",
            account_type="checking",
            balance=0,
            status="active",
            user_id=user_id
        )
        db.session.add(account)
        db.session.commit()
        account_id = account.id

    headers = get_auth_headers(app, user_id)

    response = client.patch(
        f"/api/accounts/{account_id}",
        json={"status": "closed"},
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["status"] == "closed"

def test_user_cannot_update_account_with_invalid_status(client, app):
    user_id = create_user(app, "invalid_status", "invalid_status@test.com")

    with app.app_context():
        account = Account(
            account_number="912345678901",
            account_name="My Checking",
            account_type="checking",
            balance=0,
            status="active",
            user_id=user_id
        )
        db.session.add(account)
        db.session.commit()
        account_id = account.id

    headers = get_auth_headers(app, user_id)

    response = client.patch(
        f"/api/accounts/{account_id}",
        json={"status": "suspended"},
        headers=headers
    )

    assert response.status_code == 400
    assert response.json["code"] == "VALIDATION_ERROR"
    assert "status" in response.json["errors"]

def test_user_cannot_update_protected_account_fields(client, app):
    user_id = create_user(app, "protected_user", "protected@test.com")

    with app.app_context():
        account = Account(
            account_number="923456789012",
            account_name="My Checking",
            account_type="checking",
            balance=0,
            status="active",
            user_id=user_id
        )
        db.session.add(account)
        db.session.commit()
        account_id = account.id

    headers = get_auth_headers(app, user_id)

    response = client.patch(
        f"/api/accounts/{account_id}",
        json={"balance": 1000000},
        headers=headers
    )

    assert response.status_code == 400
    assert response.json["code"] == "VALIDATION_ERROR"

def test_user_cannot_update_account_with_empty_json(client, app):
    user_id = create_user(app, "empty_patch", "empty_patch@test.com")

    with app.app_context():
        account = Account(
            account_number="934567890123",
            account_name="My Checking",
            account_type="checking",
            balance=0,
            status="active",
            user_id=user_id
        )
        db.session.add(account)
        db.session.commit()
        account_id = account.id

    headers = get_auth_headers(app, user_id)

    response = client.patch(
        f"/api/accounts/{account_id}",
        json={},
        headers=headers
    )

    assert response.status_code == 400
    assert response.json["code"] == "VALIDATION_ERROR"

def test_user_cannot_update_account_with_empty_name(client, app):
    user_id = create_user(app, "empty_update", "empty_update@test.com")

    with app.app_context():
        account = Account(
            account_number="945678901234",
            account_name="My Checking",
            account_type="checking",
            balance=0,
            status="active",
            user_id=user_id
        )
        db.session.add(account)
        db.session.commit()
        account_id = account.id

    headers = get_auth_headers(app, user_id)

    response = client.patch(
        f"/api/accounts/{account_id}",
        json={"account_name": "   "},
        headers=headers
    )

    assert response.status_code == 400
    assert response.json["code"] == "VALIDATION_ERROR"
    assert "account_name" in response.json["errors"]

def test_user_cannot_change_account_ownership(client, app):
    user_id = create_user(app, "owner_test", "owner_test@test.com")
    other_user_id = create_user(app, "other_owner", "other_owner@test.com")

    with app.app_context():
        account = Account(
            account_number="956789012345",
            account_name="My Checking",
            account_type="checking",
            balance=0,
            status="active",
            user_id=user_id
        )
        db.session.add(account)
        db.session.commit()
        account_id = account.id

    headers = get_auth_headers(app, user_id)

    response = client.patch(
        f"/api/accounts/{account_id}",
        json={"user_id": other_user_id},
        headers=headers
    )

    assert response.status_code == 400
    assert response.json["code"] == "VALIDATION_ERROR"

    with app.app_context():
        account = db.session.get(Account, account_id)
        assert account.user_id == user_id

def test_user_cannot_change_account_type(client, app):
    user_id = create_user(app, "type_change", "type_change@test.com")

    with app.app_context():
        account = Account(
            account_number="967890123456",
            account_name="My Checking",
            account_type="checking",
            balance=0,
            status="active",
            user_id=user_id
        )
        db.session.add(account)
        db.session.commit()
        account_id = account.id

    headers = get_auth_headers(app, user_id)

    response = client.patch(
        f"/api/accounts/{account_id}",
        json={"account_type": "savings"},
        headers=headers
    )

    assert response.status_code == 400
    assert response.json["code"] == "VALIDATION_ERROR"

def test_user_cannot_update_account_without_json_body(client, app):
    user_id = create_user(app, "no_patch_json", "no_patch_json@test.com")

    with app.app_context():
        account = Account(
            account_number="978901234567",
            account_name="My Checking",
            account_type="checking",
            balance=0,
            status="active",
            user_id=user_id
        )
        db.session.add(account)
        db.session.commit()
        account_id = account.id

    headers = get_auth_headers(app, user_id)

    response = client.patch(
        f"/api/accounts/{account_id}",
        headers=headers
    )

    assert response.status_code == 400
    assert response.json["code"] == "VALIDATION_ERROR"

def test_account_closure_handles_database_failure(client, app, monkeypatch):
    user_id = create_user(app, "db_failure", "db_failure@test.com")

    with app.app_context():
        account = Account(
            account_number="987654321098",
            account_name="My Checking",
            account_type="checking",
            balance=0,
            status="active",
            user_id=user_id
        )
        db.session.add(account)
        db.session.commit()
        account_id = account.id

    def fail_commit():
        raise SQLAlchemyError("Simulated database failure")

    monkeypatch.setattr(db.session, "commit", fail_commit)

    headers = get_auth_headers(app, user_id)

    response = client.delete(
        f"/api/accounts/{account_id}",
        headers=headers
    )

    assert response.status_code == 500
    assert response.json["code"] == "ACCOUNT_CLOSURE_FAILED"

    with app.app_context():
        account = db.session.get(Account, account_id)
        assert account.status == "active"

