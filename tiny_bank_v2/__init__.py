from flask import Flask, jsonify
from .extensions import db, migrate
from .config import config_map
from dotenv import load_dotenv


load_dotenv()
def create_app(config_name=None):
    app = Flask(__name__)
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            "code": "NOT_FOUND",
            "message": "Resource not found."
        }), 404
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({
            "code": "BAD_REQUEST",
            "message": "Bad request."
        }), 400
    @app.errorhandler(401)
    def unauthorized(error):
        return jsonify({
            "code": "UNAUTHORIZED",
            "message": "Authentication required."
        }), 401
    @app.errorhandler(403)
    def forbidden(error):
        return jsonify({
            "code": "FORBIDDEN",
            "message": "You do not have permission to access this resource."
        }), 403
    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify({
            "code": "METHOD_NOT_ALLOWED",
            "message": "The requested HTTP method is not allowed for this endpoint."
        }), 405
    @app.errorhandler(500)
    def internal_server_error(error):
        return jsonify({
            "code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected error occurred. Please try again later."
        }), 500
    
    if config_name is None:
        config_name = "development"
    config_class = config_map[config_name]
    app.config.from_object(config_class)
    if config_name == "production":
        if not app.config["SECRET_KEY"] or not app.config["JWT_SECRET"]:
            raise RuntimeError(
                "Production requires SECRET_KEY and JWT_SECRET environment variables."
            )
    if app.config["JWT_LIFETIME_SECONDS"] <= 0:
        raise RuntimeError(
            "JWT_LIFETIME_SECONDS must be a positive integer."
        )
    db.init_app(app)
    migrate.init_app(app, db)
    from .models import User
    from .main import main_bp
    app.register_blueprint(main_bp, url_prefix="/api")
    return app