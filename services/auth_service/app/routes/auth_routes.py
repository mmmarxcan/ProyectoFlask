from flask import Blueprint, request
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required

from app.services.auth_service import (
    authenticate_user,
    get_user_by_id,
    get_all_users,
    register_user
)
from shared.decorators import role_required
from shared.responses import error_response, success_response
from app.extensions import limiter

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

@auth_bp.route("/register", methods=["POST"])
@role_required("admin")
def register():
    data = request.get_json(silent=True) or {}

    user, message , status_code = register_user(
        name= data.get("name"),
        email = data.get("email"),
        password= data.get("password"),
        role= data.get("role", "despacho")
    )
    if not user:
        return error_response(message, status_code)
    return success_response(user.to_dict(), message, status_code)

@auth_bp.route("/login", methods=["POST"])
@limiter.limit("5 per minute")
def login():
    data = request.get_json(silent=True) or {}
    user, message, status_code = authenticate_user(
        email=data.get("email"),
        password=data.get("password")
    )
    if not user:
        return error_response(message, status_code)
    acces_token = create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role}
    )

    return success_response(
        data= {
            "access_token": acces_token,
            "user": user.to_dict()
        },
        message=message,
        status_code= status_code
    )

@auth_bp.route("/me",methods=["GET"])
@jwt_required()
def me():
    user_id = int(get_jwt_identity())
    user = get_user_by_id(user_id)

    if not user:
        return error_response("Usuario no encontrado", 404)
    return success_response(user.to_dict(), "Usuario autenticado", 200)

@auth_bp.route("/admin-check", methods=["GET"])
@role_required("admin")
def admin_check():
    return success_response(
        data= {"status" : "authorized"},
        message= "Acceso permitido solo para admin",
        status_code=200
    )

@auth_bp.route("/users", methods=["GET"])
@role_required("admin")
def list_users():
    users = get_all_users()
    return success_response(
        data=[user.to_dict() for user in users],
        message="Lista de usuarios",
        status_code=200
    )
@auth_bp.route("/users/<int:user_id>", methods=["GET"])
@role_required("admin")
def get_user(user_id):
    user = get_user_by_id(user_id)
    if not user:
        return error_response("Usuario no encontrado", 404)
    
    return success_response(
        data=user.to_dict(),
        message="Usuario encontrado",
        status_code=200
    )