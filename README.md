# Sistema de Gestión de Pedidos, Comandas y Caja (Cochinita)

API backend modular construida en **Python + Flask** con arquitectura de **microservicios desacoplados** y **capas internas** (`models` → `services` → `routes`). Su objetivo es centralizar pedidos, tablero de comandas para cocina, respuestas rápidas para WhatsApp Business y corte de caja diario.

> **Versión actual del proyecto:** `v0.1.0` — Módulo 1 (`auth_service`) completado y verificado.  
> **Documentación por módulo:** [Módulo 1 — `auth_service`](docs/modulo-01-auth-service.md)  
> **Documento original de requerimientos:** [BLUEPRINT_SISTEMA_PEDIDOS.md](BLUEPRINT_SISTEMA_PEDIDOS.md)

---

## Tabla de contenido

1. [Estado actual y mapa de microservicios](#1-estado-actual-y-mapa-de-microservicios)
2. [Versiones del entorno y librerías](#2-versiones-del-entorno-y-librerías)
3. [Instalación y arranque local (Windows PowerShell)](#3-instalación-y-arranque-local-windows-powershell)
4. [Arquitectura del proyecto](#4-arquitectura-del-proyecto)
5. [Endpoints actuales (`auth_service` :5001)](#5-endpoints-actuales-auth_service-5001)
6. [Módulos, requerimientos y modelo de datos](#6-módulos-requerimientos-y-modelo-de-datos)
7. [Alcance cerrado](#7-alcance-cerrado)
8. [Convenciones de código](#8-convenciones-de-código)
9. [Convención de commits y versionado](#9-convención-de-commits-y-versionado)
10. [Seguridad y pruebas OWASP por módulo](#10-seguridad-y-pruebas-owasp-por-módulo)

---

## 1. Estado actual y mapa de microservicios

| # | Servicio | Puerto | Responsabilidad | Estado |
|---|---|---|---|---|
| 1 | **`auth_service`** | `5001` | Usuarios, Login, JWT y control de acceso por rol (RBAC) | ✅ `v0.1.0` Completado |
| 2 | **`orders_service`** | `5002` | Catálogo de productos (tortas, kilos, extras), CRM de clientes y pedidos | ⏳ Pendiente |
| 3 | **`kitchen_service`** | `5003` | Tablero de comandas, totales acumulados de tortas/kilos y salida de cocina | ⏳ Pendiente |
| 4 | **`whatsapp_service`** | `5004` | Plantillas de confirmación, respuestas rápidas y enlaces `wa.me` | ⏳ Pendiente |
| 5 | **`cash_service`** | `5005` | Apertura de caja, movimientos (ingresos/gastos) y corte diario | ⏳ Pendiente |

### Roles del sistema (RBAC)
- **`admin`**: acceso total (usuarios, productos, precios, pedidos, cocina y corte de caja).
- **`cocinero`**: tablero de comandas, acumulados de producción y cambio de estado (`pendiente` → `en_preparacion` → `listo`).
- **`despacho`**: CRM de clientes, toma de pedidos, cobro y entrega (`listo` → `entregado`).

---

## 2. Versiones del entorno y librerías

| Tecnología / Librería | Versión usada | Uso |
|---|---|---|
| **Python** | `3.12.10` | Lenguaje principal |
| **Flask** | `3.1.3` | Framework web (Application Factory + Blueprints) |
| **Flask-SQLAlchemy** | `3.1.1` | ORM (SQLite en local, migrable a PostgreSQL/MySQL) |
| **SQLAlchemy** | `2.1.10` | Motor ORM subyacente |
| **Flask-Migrate** | `4.1.0` | Migraciones de base de datos |
| **Alembic** | `1.20.1` | Motor de migraciones |
| **Flask-JWT-Extended** | `4.7.4` | Generación y validación de tokens JWT |
| **PyJWT** | `2.15.1` | Firma/verificación criptográfica JWT |
| **Werkzeug** | `3.1.9` | Hashing seguro de contraseñas (`generate_password_hash` / `check_password_hash`) |
| **python-dotenv** | `1.2.5` | Carga de variables de entorno desde `.env` |

> Las dependencias base están declaradas en `requirements.txt`. Para fijar versiones exactas más adelante, se puede generar con `pip freeze > requirements.lock.txt`.

---

## 3. Instalación y arranque local (Windows PowerShell)

### 1. Clonar el repositorio y crear el entorno virtual
```powershell
git clone https://github.com/mmmarxcan/ProyectoFlask.git
cd ProyectoFlask
python -m venv venv
.\venv\Scripts\Activate.ps1
```

> Si PowerShell bloquea la activación del script:
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

### 2. Instalar dependencias
```powershell
pip install -r requirements.txt
```

### 3. Configurar variables de entorno
Copia `.env.example` a `.env` en la raíz del proyecto y completa **todas** las variables (las variables de host, puerto, debug y llave JWT no usan valores de respaldo en código — si falta alguna, el servicio falla rápido al iniciar):

```env
FLASK_ENV=development
FLASK_DEBUG=true
JWT_SECRET_KEY=genera-una-clave-secreta-larga-y-unica

AUTH_HOST=127.0.0.1
AUTH_PORT=5001
```

> Nunca subas `.env` ni archivos `*.db` al repositorio (ya están excluidos en `.gitignore`).

### 4. Levantar `auth_service`
```powershell
cd services\auth_service
python run.py
```

O directamente desde la raíz:
```powershell
.\venv\Scripts\python.exe services\auth_service\run.py
```

Al arrancar, crea automáticamente `services/auth_service/auth.db` (si no existe) y escucha en `http://127.0.0.1:5001`.

### 5. Probar endpoints
Puedes usar **Thunder Client**, **REST Client** (extensión `.http`), **Bruno** o `curl`. Para inspeccionar todas las rutas registradas:
```powershell
cd services\auth_service
flask --app run routes
```

---

## 4. Arquitectura del proyecto

### Principios clave
1. **Aislamiento de datos (*Database per Service*):** cada microservicio es dueño de sus propias tablas y su propia instancia de `db`, `migrate` y `jwt` en `app/extensions.py`. **Prohibido hacer `JOIN` o consultas SQL directas a tablas de otro servicio**; la comunicación entre servicios debe ser por HTTP/JSON.
2. **Arquitectura en 3 capas dentro de cada servicio:**
   - **`routes/` (capa HTTP):** recibe peticiones, lee JSON (`request.get_json(silent=True) or {}`), llama a `services/` y responde siempre usando `success_response` o `error_response`.
   - **`services/` (capa de negocio):** validaciones de reglas, validaciones de tipo, consultas ORM y transacciones ACID. **No usa `jsonify` ni depende de HTTP.** Devuelve tuplas `(resultado, mensaje, status_code)`.
   - **`models/` (capa de datos):** modelos SQLAlchemy en **3FN**, métodos de dominio (`set_password`, `check_password`, `soft_delete`) y serialización explícita (`to_dict()`).
3. **Utilidades compartidas (`shared/`):** código agnóstico a la base de datos reutilizable por todos los microservicios.

```text
ProyectoFlask/
├── shared/
│   ├── __init__.py
│   ├── responses.py               # success_response, error_response, register_error_handlers
│   └── decorators.py              # @role_required(*allowed_roles) para RBAC con JWT
├── services/
│   ├── auth_service/              # Microservicio 1: Usuarios, Login y RBAC (:5001)
│   │   ├── app/
│   │   │   ├── __init__.py        # Application Factory: create_app()
│   │   │   ├── config.py          # Configuración fail-fast desde .env + SQLite
│   │   │   ├── extensions.py      # db, migrate, jwt propios del servicio
│   │   │   ├── models/
│   │   │   │   └── user.py        # Tabla users (3FN) con soft delete y hashing
│   │   │   ├── services/
│   │   │   │   └── auth_service.py # register_user, authenticate_user, get_all_users, get_user_by_id
│   │   │   └── routes/
│   │   │       └── auth_routes.py  # Blueprint /auth
│   │   └── run.py                 # Punto de entrada (lee AUTH_HOST, AUTH_PORT, FLASK_DEBUG)
│   ├── orders_service/            # (Siguiente) Catálogo, CRM y Pedidos (:5002)
│   ├── kitchen_service/           # (Pendiente) Comandas y Producción (:5003)
│   ├── whatsapp_service/          # (Pendiente) Automatización WhatsApp (:5004)
│   └── cash_service/              # (Pendiente) Caja y Corte Diario (:5005)
├── .env.example
├── .gitignore
├── requirements.txt
├── BLUEPRINT_SISTEMA_PEDIDOS.md
└── README.md
```

---

## 5. Endpoints actuales (`auth_service` :5001)

Todas las respuestas siguen el contrato JSON estándar:
- **Éxito:** `{ "success": true, "message": "...", "data": ... }`
- **Error:** `{ "success": false, "message": "..." }` *(y opcionalmente `"errors": ...`)*

| Método | Ruta | Protección | Descripción |
|---|---|---|---|
| `GET` | `/health` | Pública | Verifica que `auth_service` esté operativo (`200`) |
| `POST` | `/auth/login` | Pública | Valida credenciales y entrega `access_token` JWT (expira en 8 h) |
| `POST` | `/auth/register` | `@role_required("admin")` | Crea un nuevo usuario (`admin`, `cocinero` o `despacho`) |
| `GET` | `/auth/me` | `@jwt_required()` | Devuelve los datos del usuario autenticado (según el `sub` del JWT) |
| `GET` | `/auth/admin-check` | `@role_required("admin")` | Endpoint de verificación rápida de permisos de `admin` |
| `GET` | `/auth/users` | `@role_required("admin")` | Lista todos los usuarios no eliminados (`deleted_at IS NULL`) |
| `GET` | `/auth/users/<id>` | `@role_required("admin")` | Obtiene un usuario activo por ID (`404` si no existe o fue borrado) |

> Para probar rutas protegidas, envía el header HTTP:  
> `Authorization: Bearer <access_token>`

---

## 6. Módulos, requerimientos y modelo de datos

### Resumen de módulos
- **Módulo 1 — Usuarios, Autenticación y RBAC (`auth_service`):** login seguro con contraseña hasheada, JWT sin estado (no se guarda en BD), roles y soft delete.
- **Módulo 2 — Catálogo de Productos (`orders_service`):** tortas, cochinita por peso (`1 kg`, `1/2 kg`, `1/4 kg`) y extras; `unit_weight_grams`/`unit_weight_kg` para sumar kilos exactos y disponibilidad del día.
- **Módulo 3 — CRM de Clientes y Pedidos (`orders_service`):** clientes por teléfono único, pedidos multi-ítem con cálculo de totales 100% en backend, flujo estricto `pendiente` → `en_preparacion` → `listo` → `entregado` (o `cancelado`).
- **Módulo 4 — Tablero de Comandas y Cocina (`kitchen_service`):** cola activa ordenada por hora de entrega, acumulado de tortas y kilos pendientes, cambio rápido de estado.
- **Módulo 5 — WhatsApp Business (`whatsapp_service`):** generador local de mensajes formateados y enlaces `wa.me/<telefono>?text=...` (futuro webhook Cloud API).
- **Módulo 6 — Caja y Corte Diario (`cash_service`):** apertura con fondo inicial, ingresos por método (`efectivo`, `transferencia`, `tarjeta`), egresos del día y cierre cuadrado con bloqueo de caja cerrada.

### Modelo de datos preliminar (3FN)
- `users` (`id`, `name`, `email`, `password_hash`, `role`, `is_active`, `create_at`, `updated_at`, `deleted_at`) — *implementada*
- `customers` (`id`, `name`, `phone`, `address`, `notes`, `created_at`)
- `products` (`id`, `name`, `category`, `unit_weight_kg`, `price`, `is_available`)
- `orders` (`id`, `folio`, `customer_id`, `created_by`, `status`, `delivery_type`, `scheduled_time`, `payment_method`, `payment_status`, `total_amount`, `notes`, `created_at`)
- `order_items` (`id`, `order_id`, `product_id`, `quantity`, `unit_price`, `subtotal`, `notes`)
- `cash_registers` (`id`, `opened_by`, `closed_by`, `opened_at`, `closed_at`, `opening_amount`, `expected_cash`, `counted_cash`, `difference`, `status`)
- `cash_movements` (`id`, `cash_register_id`, `type`, `payment_method`, `amount`, `description`, `order_id`, `created_at`)

---

## 7. Alcance cerrado

- **Entrega 1 (MVP operativo local):** `auth_service`, `orders_service`, `kitchen_service`, `whatsapp_service` (etapa `wa.me`), `cash_service` y colección de pruebas HTTP.
- **Entrega 2 (mejoras opcionales):** pruebas unitarias (`tests/`), `Dockerfile` / `docker-compose.yml` e interfaz web mínima.
- **Fuera de alcance:** app móvil nativa, facturación electrónica (CFDI/SAT), pasarela de pagos en línea, inventario por gramos de materia prima y multi-sucursal.

---

## 8. Convenciones de código

Al agregar un nuevo módulo o endpoint, sigue siempre estas reglas:

1. **Orden de desarrollo por capas:** `extensions.py` / `config.py` → `models/` → `services/` → `routes/` → `__init__.py` → `run.py`.
2. **Separación estricta:** nunca importes `jsonify`, `request` ni `success_response`/`error_response` dentro de `services/` o `models/`.
3. **Configuración fail-fast:** los secretos (`JWT_SECRET_KEY`) y parámetros de arranque (`*_HOST`, `*_PORT`, `FLASK_DEBUG`) se leen desde `.env` sin valores inseguros hardcoded.
4. **Serialización explícita (`to_dict()`):** devuelve únicamente los campos permitidos; **jamás** expongas `password_hash` ni datos sensibles.
5. **Auditoría y borrado lógico:** usa `datetime.now(timezone.utc)` (no `utcnow()`), `updated_at` con `onupdate` y `deleted_at` (*soft delete*). Las consultas de lectura deben filtrar `deleted_at.is_(None)`.
6. **Validación de entrada antes de transformar:** verifica tipos (`isinstance(v, str)`) **antes** de llamar `.strip()`, `.lower()` o `len()`. Normaliza texto (`name`, `email`, `role`) con `.strip()`/`.lower()`, pero **nunca** modifiques `password`.
7. **Manejo de errores JSON:** todo servicio debe registrar `register_error_handlers(app)` en `create_app()` para responder JSON en `404`, `405` y `500` (en producción usar `FLASK_DEBUG=false` para no exponer el debugger HTML de Werkzeug).
8. **RBAC por defecto:** toda ruta privada lleva `@jwt_required()` o `@role_required(...)`. Solo `admin` crea o lista cuentas de usuarios.

---

## 9. Convención de commits y versionado

### Formato de commits (*Conventional Commits*)
```text
<tipo>(<alcance>): <descripción breve en español>
```

| Tipo | Cuándo usarlo |
|---|---|
| `feat` | Nueva funcionalidad o endpoint |
| `fix` | Corrección de bug |
| `chore` | Configuración, dependencias, estructura base |
| `docs` | Documentación (`README.md`, blueprint, comentarios) |
| `refactor` | Reorganización de código sin cambiar comportamiento |
| `security` | Remediación de vulnerabilidad / endurecimiento |
| `test` | Pruebas automatizadas o colecciones de prueba |

**Ejemplos reales del repositorio:**
- `chore: estuctura base y blueprint del sistema`
- `feat(usuario): se creo el modelo de usuario junto con la validaciones de roles con jwt y el hasheo de las passwords`
- `feat(usuario): creacion de la logica de negocios para la creacion de user`
- `feat(auth): endpoints completos de auth_service, handlers JSON y validaciones RBAC`

### Versionado del proyecto (*SemVer* `MAJOR.MINOR.PATCH`)
- **`0.1.0`** — Módulo 1 (`auth_service`) funcional y validado *(actual)*.
- **`0.2.0`** — Módulo 2 y 3 (`orders_service`).
- **`0.3.0`** — Módulo 4 (`kitchen_service`).
- **`0.4.0`** — Módulo 5 (`whatsapp_service`).
- **`0.5.0`** — Módulo 6 (`cash_service`).
- **`1.0.0`** — Entrega 1 (MVP operativo completo probado en un fin de semana real).

---

## 10. Seguridad y pruebas OWASP por módulo

Todas las pruebas ofensivas se realizan **exclusivamente contra el servidor local (`127.0.0.1`)** al finalizar cada módulo:

- **Módulo 1 (`auth_service`) — ✅ verificado:**
  - `POST /auth/register` sin token → `401 Unauthorized`
  - `POST /auth/register` con rol `cocinero` intentando crear `admin` → `403 Forbidden`
  - Tipos inválidos en `register` / `login` (ej. `"role": 123`, `"email": 123`) → `400` JSON (sin `500` HTML)
  - `GET /auth/users` sin token → `401 Unauthorized`
  - `password_hash` nunca expuesto en respuestas JSON
  - *Pendiente opcional en endurecimiento final:* rate limiting en `/auth/login` y lista de revocación de tokens (*blocklist*).
- **Módulos 2 y 3 (`orders_service`):** SQL Injection, manipulación de precios/cantidades negativas, Mass Assignment e IDOR/BOLA.
- **Módulo 4 (`kitchen_service`):** saltos ilegales de estado y acceso sin rol de cocina.
- **Módulo 5 (`whatsapp_service`):** sanitización de texto/URL en enlaces `wa.me` y validación de teléfono.
- **Módulo 6 (`cash_service`):** montos negativos, doble cierre/cobro y modificación de cajas cerradas.
- **Auditoría final:** `bandit`, `pip-audit`, cabeceras seguras/CORS y verificación de secretos.
