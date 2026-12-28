from flask import Flask

from app.config import Config
from app.extensions import db, jwt, migrate,limiter
from app.routes.auth_routes import auth_bp
from shared.responses import success_response, register_error_handlers

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    register_error_handlers(app)
    db.init_app(app)
    migrate.init_app(app,db)
    jwt.init_app(app)
    app.json.sort_keys = False # ordenamiento alfabetico en el request desactivado
    limiter.init_app(app)

    from app.models import user
    
    app.register_blueprint(auth_bp)
    

    @app.route("/health", methods=["GET"])
    def health():
        return success_response(
            data= {"service" : "auth_service"},
            message= "Service operativo",
            status_code=200
        )
    return app