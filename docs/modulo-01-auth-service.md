# Módulo 1 — `auth_service` (Autenticación, Usuarios y RBAC)

> **Servicio:** `services/auth_service` · **Puerto local:** `5001` · **Versión:** `v0.1.0`  
> **Vista general del proyecto:** [README.md](../README.md)

Este documento es la referencia técnica completa del **Módulo 1**. Está pensado para que cualquier desarrollador (o tú mismo al retomar el proyecto) pueda entender qué hace cada archivo, cómo fluye un token JWT, cómo probar cada endpoint y qué decisiones de seguridad se tomaron.

---

## Tabla de contenido

1. [Objetivo y alcance](#1-objetivo-y-alcance)
2. [Flujo de arquitectura (Login y RBAC)](#2-flujo-de-arquitectura-login-y-rbac)
3. [Mapa de archivos y responsabilidades](#3-mapa-de-archivos-y-responsabilidades)
4. [Variables de entorno y arranque](#4-variables-de-entorno-y-arranque)
5. [Modelo de datos: tabla `users`](#5-modelo-de-datos-tabla-users)
6. [Referencia completa de endpoints](#6-referencia-completa-de-endpoints)
7. [Autenticación JWT y decorador `@role_required`](#7-autenticación-jwt-y-decorador-role_required)
8. [Manejo de errores JSON y `FLASK_DEBUG`](#8-manejo-de-errores-json-y-flask_debug)
9. [Seguridad OWASP verificada](#9-seguridad-owasp-verificada)
10. [Errores comunes resueltos y deuda técnica](#10-errores-comunes-resueltos-y-deuda-técnica)

---

## 1. Objetivo y alcance

`auth_service` es la autoridad de identidad del sistema. Sus responsabilidades son:

- Registrar usuarios del negocio (`admin`, `cocinero`, `despacho`) — **solo permitido a un `admin` autenticado**.
- Hashear y verificar contraseñas usando `werkzeug.security` (nunca texto plano).
- Autenticar usuarios y emitir tokens **JWT** con expiración de **8 horas**.
- Proteger rutas por rol mediante **RBAC** (`@role_required(...)`).
- Consultar el perfil propio (`/auth/me`), listar usuarios (`/auth/users`) y consultar por ID (`/auth/users/<id>`), respetando *soft delete* (`deleted_at IS NULL`).

---

## 2. Flujo de arquitectura (Login y RBAC)

```mermaid
sequenceDiagram
    participant C as Cliente (Thunder Client / Frontend)
    participant R as auth_routes.py (HTTP)
    participant S as auth_service.py (Negocio)
    participant M as User / SQLite (auth.db)

    C->>R: POST /auth/login {email, password}
    R->>S: authenticate_user(email, password)
    S->>S: Valida tipos (str) y normaliza email
    S->>M: SELECT user WHERE email=? AND deleted_at IS NULL
    M-->>S: User
    S->>M: user.check_password(password)
    S-->>R: (user, "Login exitoso", 200)
    R->>R: create_access_token(identity=str(user.id), additional_claims={"role": user.role})
    R-->>C: 200 OK {success, message, data: {access_token, user}}

    C->>R: GET /auth/users + Authorization: Bearer <token>
    R->>R: @role_required("admin") -> verify_jwt_in_request()
    alt Sin token o token inválido/expirado
        R-->>C: 401 Unauthorized
    else Rol distinto a "admin"
        R-->>C: 403 Forbidden
    else Rol == "admin"
        R->>S: get_all_users()
        S->>M: SELECT * FROM users WHERE deleted_at IS NULL ORDER BY id ASC
        M-->>S: [User, ...]
        R-->>C: 200 OK {success, message, data: [user.to_dict(), ...]}
    end
```

---

## 3. Mapa de archivos y responsabilidades

### Utilidades compartidas (`shared/`)

| Archivo | Qué contiene | Responsabilidad |
|---|---|---|
| `shared/__init__.py` | Vacío | Marca `shared` como paquete importable de Python. |
| `shared/responses.py` | `success_response`, `error_response`, `register_error_handlers` | Unifica todas las respuestas JSON (`success`, `message`, `data`/`errors`) y registra manejadores globales para `404`, `405` y `500`. |
| `shared/decorators.py` | `role_required(*allowed_roles)` | Decorador RBAC reutilizable por todos los microservicios. Verifica firma/expiración del JWT (`401`) y que `claims["role"]` esté en `allowed_roles` (`403`). |

### Microservicio `services/auth_service/`

| Archivo | Capa | Responsabilidad |
|---|---|---|
| `services/auth_service/run.py` | Entrada | Agrega la raíz del repo a `sys.path` (para importar `shared/`), lee `AUTH_HOST`, `AUTH_PORT` y `FLASK_DEBUG` desde `.env` (sin respaldo), ejecuta `db.create_all()` y arranca Flask. |
| `app/__init__.py` | Factory | `create_app()`: carga `Config`, registra `register_error_handlers(app)`, inicializa `db`, `migrate`, `jwt`, importa `app.models.user`, registra `auth_bp` y expone `GET /health`. |
| `app/config.py` | Config | Carga `.env` desde la raíz (`parents[3]`), configura `SQLALCHEMY_DATABASE_URI` (`AUTH_DATABASE_URL` o SQLite `services/auth_service/auth.db`), `JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=8)` y falla rápido (`RuntimeError`) si falta `JWT_SECRET_KEY`. |
| `app/extensions.py` | Infra | Instancias aisladas de `db = SQLAlchemy()`, `migrate = Migrate()` y `jwt = JWTManager()` (propias de `auth_service` para evitar importaciones circulares y respetar *Database per Service*). |
| `app/models/user.py` | Modelo | Constante `VALID_ROLES = ("admin", "cocinero", "despacho")`, modelo `User` (tabla `users`), `set_password()`, `check_password()`, `soft_delete()` y `to_dict()` (sin `password_hash`). |
| `app/services/auth_service.py` | Servicio | Lógica de negocio pura (sin `jsonify` ni `request`). Funciones: `register_user`, `authenticate_user`, `get_all_users`, `get_user_by_id`. Devuelve tuplas `(resultado, mensaje, status_code)`. |
| `app/routes/auth_routes.py` | Rutas | Blueprint `auth_bp` con prefijo `/auth`. Extrae JSON con `request.get_json(silent=True) or {}`, llama al servicio, genera el JWT en login y responde con `success_response` / `error_response`. |

---

## 4. Variables de entorno y arranque

Variables necesarias en `.env` (ubicado en la raíz del proyecto):

| Variable | Obligatoria | Ejemplo | Uso |
|---|---|---|---|
| `FLASK_ENV` | Opcional | `development` | Entorno de ejecución |
| `FLASK_DEBUG` | **Sí** | `true` / `false` | Modo debug de Flask (`run.py` usa `os.environ["FLASK_DEBUG"]`) |
| `JWT_SECRET_KEY` | **Sí** | *(cadena larga aleatoria)* | Llave criptográfica para firmar y verificar JWT (`config.py` lanza `RuntimeError` si falta) |
| `AUTH_HOST` | **Sí** | `127.0.0.1` | Host de escucha (`run.py` usa `os.environ["AUTH_HOST"]`) |
| `AUTH_PORT` | **Sí** | `5001` | Puerto de escucha (`run.py` usa `int(os.environ["AUTH_PORT"])`) |
| `AUTH_DATABASE_URL` | Opcional | `sqlite:///...` | Sobrescribe la ruta de BD (útil para migrar a PostgreSQL/MySQL sin tocar código) |

### Cómo iniciar el servicio
```powershell
.\venv\Scripts\Activate.ps1
cd services\auth_service
python run.py
```

### Cómo inspeccionar las rutas registradas
```powershell
cd services\auth_service
flask --app run routes
```

---

## 5. Modelo de datos: tabla `users`

Definida en `services/auth_service/app/models/user.py` en **3FN**:

| Columna | Tipo | Restricciones | Notas |
|---|---|---|---|
| `id` | `Integer` | `PRIMARY KEY` | Identificador único |
| `name` | `String(50)` | `NOT NULL` | Nombre del empleado |
| `email` | `String(100)` | `UNIQUE`, `NOT NULL`, `INDEX` | Normalizado en minúsculas y sin espacios extremos |
| `password_hash` | `String(255)` | `NOT NULL` | Hash generado por `werkzeug.security` (con *salt*). **Nunca se expone en JSON** |
| `role` | `String(20)` | `NOT NULL`, default `"despacho"` | Valores permitidos: `VALID_ROLES = ("admin", "cocinero", "despacho")` |
| `is_active` | `Boolean` | `NOT NULL`, default `True` | `False` = cuenta desactivada/suspendida (bloquea login con `403`) |
| `create_at` | `DateTime` | `NOT NULL`, default UTC | Fecha de creación (`datetime.now(timezone.utc)`) |
| `updated_at` | `DateTime` | `NOT NULL`, default UTC, `onupdate` UTC | Se actualiza automáticamente en cada `UPDATE` |
| `deleted_at` | `DateTime` | `NULL`, default `None` | *Soft delete*. Si tiene fecha, el usuario se considera eliminado y no aparece en consultas ni puede hacer login |

### Diferencia entre `is_active` y `deleted_at`
- `is_active=False` y `deleted_at=None`: usuario **suspendido temporalmente** (puede reactivarse).
- `is_active=False` y `deleted_at=<fecha>`: usuario **eliminado lógicamente** (`soft_delete()`), conservando integridad histórica.

### Serialización segura (`to_dict()`)
Devuelve **explícitamente** solo:
`id`, `name`, `email`, `role`, `is_active`, `created_at`, `updated_at`, `deleted_at`.  
*(Nota: el atributo interno `create_at` se serializa como llave JSON `"created_at"`.)*

---

## 6. Referencia completa de endpoints

Base URL local: `http://127.0.0.1:5001`

### 6.1 `GET /health` *(Pública)*
Comprueba que el servicio esté activo.
- **Respuesta `200 OK`:**
```json
{
  "success": true,
  "message": "Service operativo",
  "data": { "service": "auth_service" }
}
```

### 6.2 `POST /auth/login` *(Pública)*
Autentica un usuario y devuelve un `access_token` JWT (vigencia: 8 h).
- **Body JSON:**
```json
{
  "email": "admin@cochinita.local",
  "password": "Password123"
}
```
- **Respuesta `200 OK`:**
```json
{
  "success": true,
  "message": "Login exitoso",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "user": {
      "id": 1,
      "name": "Brayan Admin",
      "email": "admin@cochinita.local",
      "role": "admin",
      "is_active": true,
      "created_at": "2026-12-27T22:09:14.434357",
      "updated_at": "2026-12-27T22:09:14.434357",
      "deleted_at": null
    }
  }
}
```
- **Errores posibles:**
  - `400` — `email` o `password` no son texto, o están vacíos.
  - `401` — `"Credenciales inválidas"` (mensaje genérico: no revela si falló el correo o la contraseña).
  - `403` — `"Usuario desactivado"` (`is_active == False`).

### 6.3 `POST /auth/register` *(Protegida: `@role_required("admin")`)*
Crea un nuevo usuario. Solo un **`admin` autenticado** puede dar de alta cuentas (de cualquier rol válido).
- **Header:** `Authorization: Bearer <token_admin>`
- **Body JSON:**
```json
{
  "name": "Juan Cocinero",
  "email": "cocinero@cochinita.local",
  "password": "Password123",
  "role": "cocinero"
}
```
*(Si `role` se omite, toma `"despacho"` por defecto.)*
- **Respuesta `201 Created`:** `data` contiene `user.to_dict()` (sin `password_hash`).
- **Errores posibles:**
  - `400` — campos que no sean texto, campos vacíos, contraseña `< 8` caracteres, o rol fuera de `("admin", "cocinero", "despacho")`.
  - `401` — sin token / token inválido o vencido.
  - `403` — token válido pero sin rol `admin`.
  - `409` — ya existe un usuario con ese correo.

### 6.4 `GET /auth/me` *(Protegida: `@jwt_required()`)*
Devuelve el perfil del usuario dueño del token actual (lee `get_jwt_identity()`, nunca un ID del URL).
- **Header:** `Authorization: Bearer <cualquier_token_valido>`
- **Respuesta `200 OK`:** `data` contiene `user.to_dict()`.
- **Errores posibles:** `401` (sin token/inválido), `404` (usuario no encontrado o con *soft delete*).

### 6.5 `GET /auth/admin-check` *(Protegida: `@role_required("admin")`)*
Endpoint ligero para verificar que el decorador RBAC funciona correctamente.
- **Respuesta `200 OK`:** `{ "success": true, "message": "Acceso permitido solo para admin", "data": { "status": "authorized" } }`
- **Errores posibles:** `401` (sin token), `403` (rol distinto a `admin`).

### 6.6 `GET /auth/users` *(Protegida: `@role_required("admin")`)*
Lista todos los usuarios no eliminados (`deleted_at IS NULL`), ordenados por `id` ascendente.
- **Respuesta `200 OK`:** `data` es una lista de objetos `user.to_dict()`.
- **Errores posibles:** `401` (sin token), `403` (rol distinto a `admin`).

### 6.7 `GET /auth/users/<int:user_id>` *(Protegida: `@role_required("admin")`)*
Consulta un usuario específico por ID (excluyendo registros con *soft delete*).
- **Respuesta `200 OK`:** `data` contiene `user.to_dict()`.
- **Errores posibles:** `401` (sin token), `403` (rol distinto a `admin`), `404` (`"Usuario no encontrado"`).

---

## 7. Autenticación JWT y decorador `@role_required`

### ¿Dónde se genera y se guarda el token?
- Se genera únicamente en `POST /auth/login` con:
  ```python
  create_access_token(
      identity=str(user.id),              # claim "sub" (debe ser string en Flask-JWT-Extended v4+)
      additional_claims={"role": user.role},
  )
  ```
- **No se guarda en la base de datos** (*stateless*): la firma criptográfica con `JWT_SECRET_KEY` permite que cualquier microservicio que comparta la misma llave valide el token sin consultar `auth.db`.
- El cliente lo envía en cada petición protegida con el header `Authorization: Bearer <token>`.

### ¿Cómo funciona `@role_required(*allowed_roles)`?
Ubicado en `shared/decorators.py`, usa 3 funciones anidadas:
1. `role_required(*allowed_roles)` — recibe los roles permitidos (ej. `"admin"` o `"admin", "cocinero"`).
2. `decorator(fn)` — envuelve la función de la ruta y conserva su nombre original con `@wraps(fn)` (necesario para que Flask no choque nombres de endpoints).
3. `wrapper(*args, **kwargs)` — corre en cada petición:
   - Ejecuta `verify_jwt_in_request()` → **`401`** si falta el token, está expirado o fue alterado.
   - Lee `claims = get_jwt()` y verifica `claims.get("role") in allowed_roles` → **`403`** si no tiene permiso.
   - Si pasa ambas aduanas, ejecuta `fn(*args, **kwargs)`.

---

## 8. Manejo de errores JSON y `FLASK_DEBUG`

- `register_error_handlers(app)` (en `shared/responses.py`) intercepta `404`, `405` y `500` y devuelve JSON estándar en lugar de páginas HTML.
- **Comportamiento importante de Flask:** cuando `FLASK_DEBUG=true` en `.env`, Flask **prioriza** la pantalla HTML del **Werkzeug Debugger** para excepciones no controladas (`500`). Al poner `FLASK_DEBUG=false`, devuelve el JSON del handler `500`.
- Por eso, además de `register_error_handlers(app)`, las entradas se validan con `isinstance(v, str)` en `services/` **antes** de llamar `.strip()`, `.lower()` o `len()`, devolviendo `400` JSON limpio en lugar de `500`.

---

## 9. Seguridad OWASP verificada

Pruebas ejecutadas sobre `auth_service` (todas ✅):

| Escenario | Resultado obtenido |
|---|---|
| `POST /auth/register` sin token | `401 Unauthorized` (`Missing Authorization Header`) |
| `POST /auth/register` con token de `cocinero` intentando crear `admin` | `403 Forbidden` |
| `POST /auth/register` con `"role": 123` (tipo inválido) | `400 Bad Request` en JSON (sin `500` HTML) |
| `POST /auth/login` con `"email": 123` (tipo inválido) | `400 Bad Request` en JSON |
| `GET /auth/users` sin token | `401 Unauthorized` |
| `GET /auth/users` y `/auth/users/1` con token `admin` | `200 OK` sin `password_hash` |
| `GET /no-existe` y `GET /auth/register` (método incorrecto) | `404` / `405` en JSON |

---

## 10. Errores comunes resueltos y deuda técnica

### Problemas ya resueltos durante el desarrollo
- `payload["errors"]: errors` (anotación) → corregido a asignación `=`.
- `SQLAlchemy_DATABASE_URI` en minúsculas → corregido a `SQLALCHEMY_DATABASE_URI`.
- `db.column` en minúscula y `self.set_password_hash` → corregidos a `db.Column` y `self.password_hash`.
- `authenticate_user` indentado dentro de `register_user` → movido al nivel raíz del módulo.
- Falta de `import os` en `run.py` → agregado.
- `get_all_users` sin importar en `auth_routes.py` y `.order_by(User.id.asc().all())` → corregidos.
- Validación `isinstance(v, str)` ubicada después de `.strip()` → movida al inicio de `register_user` y `authenticate_user`.

### Deuda técnica / mejoras opcionales para futuras iteraciones
- **Normalización menor:** renombrar columna `create_at` → `created_at` (vía migración Alembic), variable local `acces_token` → `access_token`, y typos menores en mensajes (`"Rercurso"`, `"not_fund"`, `"contrasenia"`).
- **Orden de llaves JSON:** en Thunder Client salió en orden de `to_dict()`, pero Flask por defecto tiene `app.json.sort_keys = True`; si se desea garantizar el orden en todas las versiones/clientes, agregar `app.json.sort_keys = False` en `create_app()`.
- **Bootstrap de primer admin:** en una instalación limpia (`auth.db` vacía), `/auth/register` exige token de `admin`. Conviene agregar un script CLI (ej. `seed_admin.py`) para crear el primer administrador desde terminal sin abrir `/register`.
- **Seguridad avanzada (cierre del proyecto):**
  - *Rate limiting* en `POST /auth/login` (ej. `Flask-Limiter`).
  - *Blocklist* de tokens JWT revocados para logout real antes de las 8 horas.
  - Endpoints de actualización (`PATCH /auth/users/<id>`) y baja lógica (`DELETE /auth/users/<id>` llamando `user.soft_delete()`).
  - Verificar si un usuario existente tiene `deleted_at` al registrar el mismo correo.
