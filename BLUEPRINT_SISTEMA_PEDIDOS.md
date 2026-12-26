# Blueprint y Requerimientos — Sistema de Gestión de Pedidos, Comandas y Caja (Cochinita)

> **Propósito de este documento:** Servir como introducción, guía de arquitectura y contrato de alcance para construir el proyecto paso a paso en **Python + Flask**, manteniendo código limpio, homogéneo y optimizado sin caer en desarrollo infinito.

---

## 1. Visión General del Proyecto
Sistema web local (con arquitectura lista para subirse a la nube en el futuro) para administrar la operación de venta de **tortas de cochinita y cochinita por kilos** los fines de semana, reemplazando el control manual en WhatsApp Business.

### Objetivos principales
1. Centralizar pedidos (CRM básico) con datos del cliente, hora de entrega y estado.
2. Dar al cocinero un **tablero de comandas** claro con el **total acumulado de tortas y kilos** pendientes por preparar y salida rápida de pedidos.
3. Agilizar/automatizar respuestas frecuentes y confirmaciones de pedido hacia WhatsApp Business.
4. Controlar el **corte de caja al final del día** (ingresos por método de pago, gastos del día y cierre cuadrado).
5. Servir como proyecto real de aprendizaje práctico en **Python + Flask** aplicando arquitectura en capas (similar a CWS: APIs REST, RBAC, BD relacional en 3FN y transacciones ACID).

---

## 2. Arquitectura Técnica (Estilo CWS + Enfoque en Microservicios)

### Stack base
- **Lenguaje y Framework:** Python 3.12+ · **Flask** (patrón *Application Factory* `create_app()` + *Blueprints*).
- **Base de datos y ORM:** **SQLite** por servicio en desarrollo local (migrable sin cambiar código a **PostgreSQL / MySQL** en producción) usando **Flask-SQLAlchemy** + **Flask-Migrate** (Alembic).
- **Autenticación y Seguridad:** **Flask-JWT-Extended** + contraseñas con `werkzeug.security` + control de acceso por rol (**RBAC**).
- **Comunicación y Consumo:** APIs REST JSON homogéneas entre servicios y hacia clientes (probadas con **Postman**).

### Enfoque en Microservicios para Mantenibilidad
Para que el sistema sea fácil de mantener, escalar o actualizar por partes sin romper todo el proyecto, los dominios están **desacoplados por servicio** bajo 3 reglas estrictas:
1. **Aislamiento de datos (*Database per Service*):** Cada servicio es dueño de sus propias tablas. **Prohibido hacer `JOIN` o consultas SQL directas a tablas de otro servicio**; si un servicio necesita datos de otro, los pide por HTTP/JSON (API interna).
2. **Arquitectura interna en 3 Capas dentro de cada servicio:**
   - **Rutas (`routes/`):** Solo recibe HTTP, valida entrada, llama a `services/` y responde JSON estándar.
   - **Servicios (`services/`):** Lógica de negocio y transacciones ACID.
   - **Modelos (`models/`):** Tablas propias en 3FN.
3. **Despliegue flexible (Local hoy, Contenedores mañana):** Cada servicio puede correr en su propio puerto local (`5001`–`5005`) detrás de un punto de entrada o `docker-compose.yml` cuando pase a producción.

### Mapa de Microservicios (5 Servicios por Dominio)
1. **`auth_service` (`:5001`):** Usuarios, Login, JWT y verificación de roles (RBAC).
2. **`orders_service` (`:5002`):** Catálogo de productos (tortas, kilos, extras), CRM de clientes y gestión de pedidos.
3. **`kitchen_service` (`:5003`):** Tablero de comandas del cocinero, totales acumulados de tortas/kilos y salida de cocina.
4. **`whatsapp_service` (`:5004`):** Generación de respuestas automáticas, plantillas de confirmación y futuro webhook de WhatsApp Cloud API.
5. **`cash_service` (`:5005`):** Apertura de caja, movimientos (ingresos/gastos) y corte de caja diario.

### Estructura de Carpetas Objetivo
```text
FlaskProyect/
├── shared/                        # Utilidades comunes reutilizables (respuestas JSON, errores, validación JWT)
│   ├── responses.py
│   ├── decorators.py
│   └── errors.py
├── services/
│   ├── auth_service/              # Microservicio 1: Usuarios y RBAC
│   │   ├── app/ (models, services, routes, config, __init__.py)
│   │   └── run.py
│   ├── orders_service/            # Microservicio 2: Productos, CRM y Pedidos
│   │   ├── app/ (models, services, routes, config, __init__.py)
│   │   └── run.py
│   ├── kitchen_service/           # Microservicio 3: Comandas y Producción
│   │   ├── app/ (models, services, routes, config, __init__.py)
│   │   └── run.py
│   ├── whatsapp_service/          # Microservicio 4: Automatización WhatsApp
│   │   ├── app/ (services, routes, config, __init__.py)
│   │   └── run.py
│   └── cash_service/              # Microservicio 5: Caja y Corte Diario
│       ├── app/ (models, services, routes, config, __init__.py)
│       └── run.py
├── .env.example
├── .gitignore
├── requirements.txt
└── BLUEPRINT_SISTEMA_PEDIDOS.md
```

> **Nota práctica de aprendizaje:** Empezaremos construyendo **`auth_service`** y **`orders_service`** primero para que domines Flask sin abrumarte con 5 servidores a la vez, y luego iremos sumando `kitchen_service`, `whatsapp_service` y `cash_service` sobre la misma plantilla base.

---

## 3. División por Módulos y Requerimientos

### Módulo 1: Usuarios, Autenticación y Roles (RBAC)
- **Roles del sistema:**
  - `admin`: acceso total (productos, precios, pedidos, cocina, corte de caja y usuarios).
  - `cocinero`: acceso al tablero de comandas, acumulados de producción y cambio de estado (`pendiente` → `en_preparacion` → `listo`).
  - `despacho`: acceso a CRM de clientes, toma de pedidos, cobro y entrega (`listo` → `entregado`).
- **Requerimientos:**
  - `RF-1.1` Inicio y cierre de sesión seguro con contraseña hasheada.
  - `RF-1.2` Protección de rutas según rol mediante decorador reutilizable (`@role_required(...)`).

### Módulo 2: Catálogo de Productos y Disponibilidad del Día
- **Productos base:** Tortas de cochinita (normal, especial, etc.), Cochinita por peso (`1 kg`, `1/2 kg`, `1/4 kg`), extras (cebolla curtida, habanero, tortillas, refrescos).
- **Requerimientos:**
  - `RF-2.1` CRUD de productos con `name`, `category` (`torta` | `kilo` | `extra`), `unit_weight_grams` (para sumar kilos exactos en cocina), `price`, `is_available`.
  - `RF-2.2` Activación/desactivación rápida de productos agotados durante el día.

### Módulo 3: CRM de Clientes y Gestión de Pedidos
- **Requerimientos:**
  - `RF-3.1` Registro rápido de clientes (`name`, `phone` único, `address`, `notes` frecuentes).
  - `RF-3.2` Creación de pedido con 1 o más ítems, cálculo automático de subtotal/total en backend (nunca confiar en totales enviados desde cliente), hora programada de entrega, tipo (`recoger` | `domicilio`) y canal (`whatsapp` | `mostrador`).
  - `RF-3.3` Flujo estricto de estados del pedido: `pendiente` → `en_preparacion` → `listo` → `entregado` (o `cancelado` con motivo).
  - `RF-3.4` Historial de pedidos por cliente (saber qué pide normalmente y cuántas veces ha comprado).

### Módulo 4: Sistema de Comandas y Tablero de Cocina
- **Requerimientos:**
  - `RF-4.1` Cola de comandas activas (`pendiente` y `en_preparacion`) ordenadas por hora de entrega / llegada.
  - `RF-4.2` **Resumen de producción en tiempo real:** endpoint que devuelva el acumulado exacto de **total de tortas pendientes** y **total de kilos de cochinita pendientes** (sumando `1 kg`, `0.5 kg`, `0.25 kg` automáticamente).
  - `RF-4.3` Cambio rápido de estado con un toque (`Comenzar` / `Dar salida - Listo`).

### Módulo 5: Automatización de Respuestas para WhatsApp Business
- **Enfoque pragmático en 2 etapas:**
  - **Etapa MVP (Local, sin costo de API):** Generador automático de mensajes formateados según el evento del pedido (bienvenida/menú del día, confirmación con folio y total, aviso de *"Tu pedido está listo"*, aviso de *"En camino"*), listos para copiar o abrir enlace directo `wa.me/<telefono>?text=...` en WhatsApp Business.
  - **Etapa Online (Opcional futura):** Webhook para **WhatsApp Cloud API** (Meta) o bot de respuestas automáticas cuando el sistema se suba a un servidor público HTTPS.

### Módulo 6: Panel Administrativo y Corte de Caja Diario
- **Requerimientos:**
  - `RF-6.1` Apertura de caja del día con monto inicial (`opening_amount`).
  - `RF-6.2` Registro de pagos de pedidos entregados/pagados desglosados por método (`efectivo`, `transferencia`, `tarjeta`).
  - `RF-6.3` Registro de gastos/egresos del día (compra de insumos, hielo, tortillas, gasolina/reparto).
  - `RF-6.4` **Cierre de caja:** cálculo automático de `efectivo_esperado = fondo_inicial + ventas_efectivo - gastos_efectivo`, captura de `efectivo_contado`, cálculo de diferencia (sobrante/faltante) y bloqueo de la caja cerrada del día.

---

## 4. Modelo de Datos Preliminar (3FN)
- `users` (`id`, `name`, `email`, `password_hash`, `role`, `is_active`, `created_at`)
- `customers` (`id`, `name`, `phone`, `address`, `notes`, `created_at`)
- `products` (`id`, `name`, `category`, `unit_weight_kg`, `price`, `is_available`)
- `orders` (`id`, `folio`, `customer_id` FK, `created_by` FK, `status`, `delivery_type`, `scheduled_time`, `payment_method`, `payment_status`, `total_amount`, `notes`, `created_at`)
- `order_items` (`id`, `order_id` FK, `product_id` FK, `quantity`, `unit_price`, `subtotal`, `notes`)
- `cash_registers` (`id`, `opened_by` FK, `closed_by` FK, `opened_at`, `closed_at`, `opening_amount`, `expected_cash`, `counted_cash`, `difference`, `status`)
- `cash_movements` (`id`, `cash_register_id` FK, `type` [`income`|`expense`], `payment_method`, `amount`, `description`, `order_id` FK nullable, `created_at`)

---

## 5. Alcance Cerrado (¿Dónde termina el proyecto?)

Para evitar programar infinitamente, el proyecto se divide en **dos entregas cerradas**:

### Entrega 1 — MVP Operativo Local (Meta Principal)
Incluye:
- Estructura base Flask + SQLite + Migraciones + RBAC (`Módulo 1`).
- Catálogo de productos (`Módulo 2`).
- CRM de clientes + pedidos completos (`Módulo 3`).
- Tablero de comandas + totales de tortas y kilos (`Módulo 4`).
- Generador de mensajes y enlaces `wa.me` para WhatsApp Business (`Módulo 5 — Etapa MVP`).
- Apertura, movimientos y corte de caja diario (`Módulo 6`).
- Colección de **Postman** probando todo el flujo.

### Entrega 2 — Cierre del Proyecto (Opcional / Mejoras)
Incluye únicamente:
- Pruebas unitarias básicas de los servicios críticos (`tests/`).
- Contenedorización con `Dockerfile` / `docker-compose.yml` (para migrar fácil a servidor online cuando lo decidan).
- Interfaz web mínima o conexión con frontend si desean operarlo sin Postman.

### Fuera de Alcance (NO se construirá en este proyecto)
- App móvil nativa (Android / iOS).
- Facturación electrónica (CFDI / SAT) o timbrado fiscal.
- Pasarela de pagos en línea con tarjeta (Stripe/MercadoPago).
- Inventario complejo de materia prima por gramos (solo disponibilidad por producto terminado).
- Multi-sucursal.

> **Criterio de Proyecto Terminado (Definition of Done):** El sistema está terminado cuando puedan operar un fin de semana completo en local: registrar pedidos, que el cocinero vea cuántas tortas y kilos debe preparar y les dé salida, generar la respuesta de WhatsApp con un clic y cerrar la caja del día con totales cuadrados.

---

## 6. Metodología de Trabajo (Tú programas, yo te guío)
1. Trabajaremos **un módulo a la vez** en orden (`Base` → `Módulo 1` → `Módulo 2` → `Módulo 3` → `Módulo 4` → `Módulo 5` → `Módulo 6`).
2. Antes de cada módulo definimos qué archivos tocan, qué funciones lleva cada capa (`model` → `service` → `route`) y cómo se prueba.
3. Tú escribes el código para ganar experiencia real en Python y Flask; al terminar cada módulo lo revisamos juntos para evitar duplicación, bugs o consultas lentas antes de avanzar al siguiente.

---

## 7. Pruebas de Ciberseguridad por Módulo (Entorno Local — OWASP Top 10)
Al finalizar **cada módulo**, haremos una sesión guiada de pruebas ofensivas **exclusivamente contra nuestro servidor local (`127.0.0.1`)**, seguida de su evaluación y remediación en código:

1. **Módulo 1 (`auth_service`):**
   - Ataques a probar: fuerza bruta en `/login`, tokens JWT manipulados/expirados, escalación de privilegios (ej. `cocinero` intentando entrar a rutas de `admin`), exposición de `password_hash` en respuestas JSON.
   - Protección: rate limiting, validación estricta de firma/expiración JWT, decoradores `@role_required`, serialización explícita sin campos sensibles.
2. **Módulos 2 y 3 (`orders_service`):**
   - Ataques a probar: **SQL Injection** en búsquedas/filtros, manipulación de precios/totales o cantidades negativas (`quantity: -5`, `total: 1`), **Mass Assignment** (inyectar `status: "entregado"` o `role: "admin"`), **IDOR/BOLA** (acceder a pedidos ajenos).
   - Protección: ORM parametrizado (nunca concatenar SQL), whitelist de campos permitidos, recálculo de totales 100% en backend y validación de propiedad/rol.
3. **Módulo 4 (`kitchen_service`):**
   - Ataques a probar: saltos ilegales de estado (ej. pasar de `pendiente` a `entregado` directo) y acceso sin rol de cocina.
   - Protección: máquina de estados estricta en la capa de servicios.
4. **Módulo 5 (`whatsapp_service`):**
   - Ataques a probar: inyección de texto/URLs en parámetros de `wa.me` y teléfonos malformados.
   - Protección: sanitización, codificación URL segura y validación de formato telefónico.
5. **Módulo 6 (`cash_service`):**
   - Ataques a probar: montos negativos, doble cierre/doble cobro y alteración de cajas ya cerradas.
   - Protección: transacciones ACID, bloqueos de estado (`closed`) y validaciones numéricas estrictas.
6. **Auditoría final de código y dependencias:**
   - Escaneo estático SAST en Python con **`bandit`**, revisión de dependencias con **`pip-audit`**, cabeceras seguras/CORS y verificación de que ningún secreto (`.env`, `JWT_SECRET_KEY`) quede en código.
