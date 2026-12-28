from flask import jsonify

def success_response(data = None , message = "OK", status_code = 200):
    payload = {
        'success' : True,
        'message' : message,
        'data' : data
    }
    return jsonify(payload), status_code

def error_response(message = "Error", status_code = 400,errors = None):
    payload = {
        'success' : False,
        'message' : message
    }
    if errors is not None:
        payload["errors"] = errors
    return jsonify(payload), status_code


def register_error_handlers(app):
    @app.errorhandler(404)
    def not_fund(error):
        return error_response("Rercurso no encontrado", 404)
    
    @app.errorhandler(405)
    def method_not_allowed(error):
        return error_response("Metodo HTTP no permitido", 405)
    @app.errorhandler(500)
    def internal_error(error):
        return error_response("Error interno del servidor", 500)
    @app.errorhandler(429)
    def too_many_requests(error):
        return error_response(
            "Demasiados intentos, espere un momento antes de volver a intentar",
            429
        )