from flask import Blueprint, jsonify, request, current_app, g
from werkzeug.security import generate_password_hash, check_password_hash
from .extensions import db
from .models import User
from sqlalchemy.exc import IntegrityError
import jwt
from datetime import datetime, timedelta, timezone
from functools import wraps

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
                algorithms=["HS256"]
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
    errors = {}
    email = data.get("email")
    if not isinstance(email, str) or not email.strip() or len(email) > 120:
        errors["email"] = ["Email must be a non-empty string of 120 characters or fewer."]
    
    username = data.get("username")
    if not isinstance(username, str) or not username.strip() or len(username) < 3 or len(username) > 30:
        errors["username"] = ["Username must be between 3 and 30 characters"]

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
    if data is None:
        return jsonify({
            "code": "VALIDATION_ERROR",
            "errors": {
                "general": ["Missing or invalid JSON"]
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
        "role": "client",
        "exp": datetime.now(timezone.utc) + timedelta(seconds=lifetime)
    }
    token = jwt.encode(payload, jwt_secret, algorithm="HS256")

    return jsonify({
        "access_token": token
    }), 200

@main_bp.route("/me", methods=["GET"])
@require_auth
def me():
    return jsonify({
        "user_id": g.user_id
    }), 200

@main_bp.route("/accounts", methods=["GET"])
@require_auth
def accounts():
    return jsonify({
        "message": "Authenticated successfully",
        "user_id": g.user_id
    }), 200