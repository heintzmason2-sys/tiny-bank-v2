from flask import Blueprint, jsonify, request, current_app, g
from werkzeug.security import generate_password_hash, check_password_hash
from .extensions import db
from .models import User, Account
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
import jwt
from datetime import datetime, timedelta, timezone
from functools import wraps
import secrets
from decimal import Decimal
import math
import re

main_bp = Blueprint("main", __name__)

def require_auth(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return jsonify({
                "code": "UNAUTHORIZED",
                "message": "Authentication required. Provide a valid Bearer token."
            }), 401
        parts = auth_header.split()
        if len(parts) != 2 or parts[0] != "Bearer":
            return jsonify({
                "code": "UNAUTHORIZED",
                "message": "Authentication required. Provide a valid Bearer token."
            }), 401
        token = parts[1]
        try:
            payload = jwt.decode(
                token,
                current_app.config["JWT_SECRET"],
                algorithms=["HS256"],
                options={"require": ["exp", "sub"]}
            )
            g.user_id = int(payload["sub"])
        except jwt.ExpiredSignatureError:
            return jsonify({
                "code": "TOKEN_EXPIRED",
                "message": "Your authentication token has expired. Please log in again."
            }), 401
        except (jwt.InvalidTokenError, KeyError, ValueError, TypeError):
            return jsonify({
                "code": "UNAUTHORIZED",
                "message": "Authentication required. Provide a valid Bearer token."
            }), 401
        
        return func(*args, **kwargs)
    return wrapper

@main_bp.route("/")
def home():
    return "Tiny-Bank API is running!"

@main_bp.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200

@main_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True)
    if data is None:
        return jsonify({
            "code": "VALIDATION_ERROR",
            "errors": {
                "general": ["Missing or invalid JSON"]
            }
        }), 400
    if not isinstance(data, dict):
        return jsonify({
            "code": "VALIDATION_ERROR",
            "errors": {
                "general": ["Request body must be a JSON object."]
            }
        }), 400
    errors = {}
    email = data.get("email")
    if not isinstance(email, str):
        errors["email"] = [
            "Email must be a string."
        ]
    else:
        email = email.strip()
        if not email:
            errors["email"] = [
                "Email cannot be empty."
            ]
        elif len(email) > 120:
            errors["email"] = [
                "Email must be 120 characters or fewer."
            ]
        elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            errors["email"] = [
                "Enter a valid email address."
            ]
    
    username = data.get("username")
    if not isinstance(username, str):
        errors["username"] = [
            "Username must be a string"
        ]
    else:
        username = username.strip()
        if not username:
            errors["username"] = [
                "Username cannot be empty"
            ]
        elif len(username) < 3 or len(username) > 30:
            errors["username"] = [
                "Username must be between 3 and 30 characters."
            ]

    password = data.get("password")
    if not isinstance(password, str) or not password.strip() or len(password) < 8:
        errors["password"] = ["Password must be at least 8 characters."]

    if errors:
        return jsonify({
            "code": "VALIDATION_ERROR",
            "errors": errors
        }), 400
    email = email.strip()
    username = username.strip()
    
    existing_user = User.query.filter(
        (User.email == email) | (User.username == username)
    ).first()

    if existing_user:
        return jsonify({
            "code": "DUPLICATE_USER",
            "message": "Email or username is already registered"
        }), 409
    
    hashed_password = generate_password_hash(password)

    new_user = User(
        email=email,
        username=username,
        password_hash=hashed_password
    )
    db.session.add(new_user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "code": "DUPLICATE_USER",
            "message": "Email or username is already registered"
        }), 409

    return jsonify({
        "id": new_user.id,
        "email": new_user.email,
        "username": new_user.username,
        "created_at": new_user.created_at.isoformat()
    }), 201

@main_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({
            "code": "VALIDATION_ERROR",
            "errors": {
                "general": ["Request body must be a JSON object."]
            }
        }), 400
    username = data.get("username")
    password = data.get("password")
    if not isinstance(username, str) or not username.strip() or not isinstance(password, str) or not password.strip():
        return jsonify({
            "code": "VALIDATION_ERROR",
            "errors": {
                "general": ["Username and password are required"]
            }
        }), 400
    username = username.strip()
    user = User.query.filter_by(username=username).first()
    if user is None or not check_password_hash(user.password_hash, password):
        return jsonify({
            "code": "INVALID_CREDENTIALS",
            "message": "Invalid username or password."
        }), 401
    jwt_secret = current_app.config["JWT_SECRET"]
    lifetime = current_app.config["JWT_LIFETIME_SECONDS"]
    payload = {
        "sub": str(user.id),
        "role": user.role,
        "exp": datetime.now(timezone.utc) + timedelta(seconds=lifetime)
    }
    token = jwt.encode(payload, jwt_secret, algorithm="HS256")

    return jsonify({
        "access_token": token
    }), 200

@main_bp.route("/me", methods=["GET"])
@require_auth
def me():
    user = db.session.get(User, g.user_id)
    if user is None:
        return jsonify({
            "code": "NOT_FOUND",
            "message": "User not found."
        }), 404
    return jsonify({
        "id": user.id,
        "email": user.email,
        "username": user.username,
        "created_at": user.created_at.isoformat()
    }), 200
@main_bp.route("/me", methods=["PATCH"])
@require_auth
def update_me():
    user = db.session.get(User, g.user_id)
    if user is None:
        return jsonify({
            "code": "NOT_FOUND",
            "message": "User not found."
        }), 404
    data = request.get_json(silent=True)
    if data is None or not isinstance(data, dict):
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "Request body must contain valid JSON."
        }), 400
    if not data:
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "At least one field must be provided for an update."
        }), 400
    allowed_fields = {"email", "username"}
    unexpected_fields = set(data.keys()) - allowed_fields
    if unexpected_fields:
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "Only email and username fields can be updated."
        }), 400
    if "email" in data:
        if not isinstance(data["email"], str):
            return jsonify({
                "code": "VALIDATION_ERROR",
                "message": "Email must be a valid string"
            }), 400
        email = data["email"].strip()
        if len(email) > 120:
            return jsonify({
                "code": "VALIDATION_ERROR",
                "message": "Email cannot exceed 120 characters."
            }), 400
        if not email:
            return jsonify({
                "code": "VALIDATION_ERROR",
                "message": "Email cannot be empty."
            }), 400
    
    if "username" in data:
        if not isinstance(data["username"], str):
            return jsonify({
                "code": "VALIDATION_ERROR",
                "message": "Username must be a valid string."
            }), 400
        username = data["username"].strip()
        if not username:
            return jsonify({
                "code": "VALIDATION_ERROR",
                "message": "Username cannot be empty."
            }), 400
        if len(username) < 3 or len(username) > 30:
            return jsonify({
                "code": "VALIDATION_ERROR",
                "message": "Username must be between 3 and 30 characters."
            }), 400
    if "email" in data:
        user.email = email

    if "username" in data:
        user.username = username
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "code": "DUPLICATE_USER",
            "message": "Email or username already exists."
        }), 409
    return jsonify({
        "id": user.id,
        "email": user.email,
        "username": user.username,
        "created_at": user.created_at.isoformat()
    }), 200

@main_bp.route("/accounts", methods=["POST"])
@require_auth
def create_account():
    data = request.get_json(silent=True)

    if data is None:
        return jsonify({
            "code": "VALIDATION_ERROR",
            "errors": {
                "general": ["Missing or invalid JSON."]
            }
        }), 400

    if not isinstance(data, dict):
        return jsonify({
            "code": "VALIDATION_ERROR",
            "errors": {
                "general": ["Request body must be a JSON object."]
            }
        }), 400

    errors = {}

    account_name = data.get("account_name")

    if not isinstance(account_name, str):
        errors["account_name"] = [
            "Account name must be a string."
        ]
    else:
        account_name = account_name.strip()

        if not account_name:
            errors["account_name"] = [
                "Account name cannot be empty."
            ]
        elif len(account_name) > 50:
            errors["account_name"] = [
                "Account name must be 50 characters or fewer."
            ]

    account_type = data.get("account_type")

    if not isinstance(account_type, str):
        errors["account_type"] = [
            "Account type must be a string."
        ]
    else:
        account_type = account_type.strip().lower()

        if account_type not in ("checking", "savings"):
            errors["account_type"] = [
                "Account type must be either checking or savings."
            ]

    if errors:
        return jsonify({
            "code": "VALIDATION_ERROR",
            "errors": errors
        }), 400

    account_number = f"{secrets.randbelow(10**12):012d}"
    balance = Decimal("0.00")
    status = "active"

    account = Account(
        account_number=account_number,
        account_name=account_name,
        account_type=account_type,
        balance=balance,
        status=status,
        user_id=g.user_id
    )

    db.session.add(account)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "code": "ACCOUNT_CREATION_FAILED",
            "message": "Unable to create account. Please try again."
        }), 409

    return jsonify({
        "id": account.id,
        "account_number": account.account_number,
        "account_name": account.account_name,
        "account_type": account.account_type,
        "balance": str(account.balance),
        "status": account.status,
        "user_id": account.user_id,
        "created_at": account.created_at.isoformat()
    }), 201



@main_bp.route("/accounts", methods=["GET"])
@require_auth
def accounts():
    page = request.args.get("page", 1)
    per_page = request.args.get("per_page", 10)
    try:
        page = int(page)
        per_page = int(per_page)
    except ValueError:
        return jsonify({
            "code": "VALIDATION_ERROR",
            "errors": {
                "general": ["Page and per_page must be integers."]
            }
        }), 400
    errors = {}
    if page < 1:
        errors["page"] = ["Page must be a positive integer."]
    if per_page < 1:
        errors["per_page"] = ["Per page must be a positive integer"]
    elif per_page > 50:
        errors["per_page"] = ["Per page cannot exceed 50."]
    if errors:
        return jsonify({
            "code": "VALIDATION_ERROR",
            "errors": errors
        }), 400
    user = db.session.get(User, g.user_id)
    if user is None:
        return jsonify({
            "code": "NOT_FOUND",
            "message": "User not found."
        }), 404
    offset = (page - 1) * per_page
    accounts = (
        Account.query
        .filter_by(user_id=g.user_id)
        .order_by(Account.id.asc())
        .offset(offset)
        .limit(per_page)
        .all()
    )
    total = Account.query.filter_by(user_id=g.user_id).count()
    pages = math.ceil(total / per_page)
    return jsonify({
        "items":[
            {
                "id": account.id,
                "account_number": account.account_number,
                "account_name": account.account_name,
                "account_type": account.account_type,
                "balance": str(account.balance),
                "status": account.status,
                "created_at": account.created_at.isoformat()
            }
            for account in accounts
        ],
        "page": page,
        "per_page": per_page,
        "total": total,
        "pages": pages
    }), 200



@main_bp.route("/accounts/<int:account_id>")
@require_auth
def acc_look_up(account_id):
    account = db.session.get(Account, account_id)
    if account is None:
        return jsonify({
            "code": "NOT_FOUND",
            "message": "Account not found."
        }), 404
    if account.user_id != g.user_id:
        return jsonify({
            "code": "FORBIDDEN",
            "message": "You do not have permission to access this account."
        }), 403
    
    return jsonify({
        "id": account.id,
        "account_number": account.account_number,
        "account_name": account.account_name,
        "account_type": account.account_type,
        "balance": str(account.balance),
        "status": account.status,
        "created_at": account.created_at.isoformat()
    }), 200

    

@main_bp.route("/accounts/<int:account_id>", methods=["PATCH"])
@require_auth
def update_account(account_id):
    account = db.session.get(Account, account_id)

    if account is None:
        return jsonify({
            "code": "NOT_FOUND",
            "message": "Account not found."
        }), 404

    if account.user_id != g.user_id:
        return jsonify({
            "code": "FORBIDDEN",
            "message": "You do not have permission to update this account."
        }), 403

    data = request.get_json(silent=True)

    errors = {}

    if data is None:
        errors["general"] = ["Missing or invalid JSON."]

    elif not isinstance(data, dict):
        errors["general"] = ["Request body must be a JSON object."]

    elif not data:
        errors["general"] = [
            "At least one field must be provided for update."
        ]

    else:
        allowed_fields = {"account_name", "status"}
        unknown_fields = set(data.keys()) - allowed_fields

        if unknown_fields:
            errors["general"] = [
                "One or more fields cannot be updated."
            ]

        if "account_name" in data:
            account_name = data.get("account_name")

            if not isinstance(account_name, str):
                errors["account_name"] = [
                    "Account name must be a string."
                ]
            else:
                account_name = account_name.strip()

                if not account_name:
                    errors["account_name"] = [
                        "Account name cannot be empty."
                    ]
                elif len(account_name) > 50:
                    errors["account_name"] = [
                        "Account name must be 50 characters or fewer."
                    ]

        if "status" in data:
            status = data.get("status")

            if not isinstance(status, str):
                errors["status"] = [
                    "Status must be a string."
                ]
            else:
                status = status.strip().lower()

                if status not in ("active", "closed"):
                    errors["status"] = [
                        "Status must be either active or closed."
                    ]

    if errors:
        return jsonify({
            "code": "VALIDATION_ERROR",
            "errors": errors
        }), 400

    # Apply changes only after all validation succeeds
    if "account_name" in data:
        account.account_name = account_name

    if "status" in data:
        account.status = status

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "code": "UPDATE_FAILED",
            "message": "Unable to update account. Please try again."
        }), 409

    return jsonify({
        "id": account.id,
        "account_number": account.account_number,
        "account_name": account.account_name,
        "account_type": account.account_type,
        "balance": str(account.balance),
        "status": account.status,
        "created_at": account.created_at.isoformat()
    }), 200

@main_bp.route("/accounts/<int:account_id>", methods=["DELETE"])
@require_auth
def delete_account(account_id):
    account = db.session.get(Account, account_id)
    if account is None:
        return jsonify({
            "code": "NOT_FOUND",
            "message": "Account not found."
        }), 404
    if account.user_id != g.user_id:
        return jsonify({
            "code": "FORBIDDEN",
            "message": "You do not have permission to close this account."
        }), 403
    
    account.status = "closed"
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({
            "code": "ACCOUNT_CLOSURE_FAILED",
            "message": "Unable to close account. Please try again."
        }), 500
    return "", 204

# ADMIN ROUTES

@main_bp.route("/admin/ping", methods=["GET"])
@require_auth
def admin_ping():
    user = db.session.get(User, g.user_id)
    if user is None:
        return jsonify({
            "code": "NOT_FOUND",
            "message": "User not found."
        }), 404
    if user.role != "admin":
        return jsonify({
            "code": "FORBIDDEN",
            "message": "Admins only."
        }), 403
    return jsonify({
        "message": "admin ok"
    }), 200
