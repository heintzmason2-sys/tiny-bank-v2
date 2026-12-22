from flask import Flask
from .extensions import db, migrate
from .config import config_map
from dotenv import load_dotenv

load_dotenv()
def create_app(config_name=None):
    app = Flask(__name__)
    
    if config_name is None:
        config_name = "development"
    config_class = config_map[config_name]
    app.config.from_object(config_class)
    print("Current DB URI:", app.config["SQLALCHEMY_DATABASE_URI"])
    db.init_app(app)
    migrate.init_app(app, db)
    from .main import main_bp
    app.register_blueprint(main_bp, url_prefix="/api")
    return app