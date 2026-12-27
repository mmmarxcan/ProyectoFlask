from app.extensions import db
from app.models.user import VALID_ROLES, User


def register_user(name, email, password, role="despacho"):
      
    if not all(isinstance(v, str) for v in (name, email, password, role)):
        return None, "Nombre, correo , contrasenia y rol deben ser texto" , 400

    clean_name = (name or "").strip()
    clean_email = (email or "").strip().lower()
    clean_role = (role or "").strip().lower()

    if not clean_name or not clean_email or not password:
        return None, "Nombre, correo y contraseña son obligatorios", 400

    if len(password) < 8:
        return None, "La contraseña debe tener al menos 8 caracteres", 400

    if clean_role not in VALID_ROLES:
        return None, f"Rol inválido, usa uno de: {', '.join(VALID_ROLES)}", 400

    existing = User.query.filter_by(email=clean_email).first()
    if existing:
        return None, "Ya existe un usuario con ese correo", 409

    user = User(
        name=clean_name,
        email=clean_email,
        role=clean_role,
    )
    user.set_password(password)

    db.session.add(user)
    db.session.commit()
    return user, "Usuario creado exitosamente", 201


def authenticate_user(email, password):
      
    if not all(isinstance(v, str) for v in (email, password)):
        return None, "correo , contrasenia debe ser texto" , 400

    clean_email = (email or "").strip().lower()

    if not clean_email or not password:
        return None, "Correo y contraseña son obligatorios", 400

    user = User.query.filter(
        User.email == clean_email,
        User.deleted_at.is_(None),
    ).first()

    if not user or not user.check_password(password):
        return None, "Credenciales inválidas", 401

    if not user.is_active:
        return None, "Usuario desactivado", 403

    return user, "Login exitoso", 200


def get_all_users():
    return User.query.filter(
        User.deleted_at.is_(None)
    ).order_by(User.id.asc()).all()

def get_user_by_id(user_id):
    return User.query.filter(
        User.id == user_id,
        User.deleted_at.is_(None),
    ).first()
