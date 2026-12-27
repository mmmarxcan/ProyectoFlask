from functools import wraps 
from flask_jwt_extended import get_jwt, verify_jwt_in_request

from shared.responses import error_response

def role_required(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            user_role = claims.get("role")

            if user_role not in allowed_roles:
                return error_response(
                    message = "No tienes permisos para acceder a este recurso",
                    status_code = 403
                )

            return fn(*args, **kwargs)
        return wrapper
    return decorator