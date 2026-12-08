# MES/ERP y Despliegue en la Nube - Cremia Automations

Este documento describe el desarrollo de la aplicación web para un **MES/ERP** ligero y la **arquitectura de contenedores** de los servicios, preparados para su despliegue en la nube de **Huawei Cloud**.

El MES/ERP consume la producción real que registra el SCADA en la base de datos compartida y añade planificación, trazabilidad, inventario, calidad, compras, ventas y reportes. **No controla la línea**: el arranque, la parada y las metas siguen siendo responsabilidad exclusiva del SCADA.

El MES/ERP se ejecuta como aplicación web: **FastAPI** en el backend, **React** en el frontend servido por **nginx**, y **PostgreSQL 16** como base de datos compartida con el SCADA. Todo el conjunto se orquesta con **Docker Compose**.

---

## 1. Visión General del MES/ERP

### 1.1 Propósito

El MES/ERP actúa como **capa de gestión** sobre la ejecución real de la planta:

- **Planificación**: órdenes de producción con meta, prioridad y fecha compromiso.
- **Trazabilidad**: lotes ejecutados por el SCADA, con OEE, alarmas, calidad y consumo teórico de materiales.
- **Inventario**: materias primas, empaques y producto terminado, con movimientos y alertas de mínimo.
- **Calidad**: controles por lote con rangos de referencia.
- **Compras**: proveedores, órdenes de compra y recepción de leche cruda.
- **Ventas**: clientes, pedidos y despacho de producto terminado.
- **Reportes**: OEE, producción, mermas y cumplimiento de órdenes, con exportación CSV.

### 1.2 Principios de Diseño

1. **El SCADA es la fuente única de la ejecución.** El MES/ERP lee `batches`, `oee_samples`, `alarms`, `tag_history` y `recipes` de la base de datos compartida. No crea lotes ni altera su estado.
2. **El MES/ERP no controla la línea.** No publica a través de MQTT, no arranca ni detiene máquinas y no fija metas.
3. **Base de datos compartida.** El MES/ERP crea sus propias tablas de forma idempotente al arrancar y **nunca altera la estructura** de las tablas del SCADA.
4. **Roles y trazabilidad de usuario.** Tres roles (`admin`, `operador`, `calidad`) con permisos diferenciados.
5. **Aplicación stateless.** Backend y frontend no guardan estado local, la persistencia vive en PostgreSQL.

### 1.3 Diagrama de Integración

```mermaid
flowchart LR
    subgraph SCADA["SCADA (documento aparte)"]
        NR["Node-RED 5.0<br/>HMI + lógica"]
    end

    subgraph DB["PostgreSQL 16 (compartida)"]
        T1[("Tablas SCADA<br/>batches · oee_samples<br/>alarms · tag_history · recipes")]
        T2[("Tablas MES/ERP<br/>14 tablas propias")]
    end

    subgraph MES["MES/ERP (este documento)"]
        API["FastAPI<br/>REST + JWT"]
        WEB["React + nginx<br/>SPA"]
    end

    NR -- "escribe producción" --> T1
    API -- "lee solo producción" --> T1
    API -- "lee/escribe sus tablas" --> T2
    WEB -- "/api (proxy)" --> API
    USER["Usuario web"] --> WEB
```

---

## 2. Arquitectura de la Aplicación

### 2.1 Backend - FastAPI

| Elemento | Implementación |
|---|---|
| Lenguaje / runtime | Python 3.12 |
| Framework | FastAPI 0.115.6 + Uvicorn 0.34.0 |
| Documentación API | Swagger UI en `/docs` y ReDoc en `/redoc` |

**Organización por capas:**

```text
mes/backend/app/
├── api/          → routers REST por dominio (auth, dashboard, órdenes, lotes, inventario, calidad, compras, ventas, reportes, usuarios)
├── services/     → reglas de negocio puras + operaciones de base de datos
├── models/       → tablas SQLAlchemy (SCADA de solo lectura + tablas propias)
├── schemas/      → contratos Pydantic de entrada/salida y paginación
└── core/         → configuración (settings) y seguridad (JWT/bcrypt)
```

**Arranque:** al iniciar, el backend espera a que el contenedor de PostgreSQL se levante, crea sus tablas con `CREATE TABLE IF NOT EXISTS` y ejecuta el *seed* idempotente (usuarios, inventario, BOM, proveedores y clientes). La documentación interactiva queda disponible en `/docs`.

### 2.2 Frontend  - React

| Elemento | Implementación |
|---|---|
| Base | React 18.3 + TypeScript 5.6 + Vite 5.4 |
| Navegación | React Router 6 |
| Tipografía / identidad | IBM Plex Sans; paleta corporativa (`#f6f1e3`, `#0b4f6c`, `#3aa6c9`) |
| Servido en producción | nginx 1.27 (build multi-stage) |

La SPA carga las páginas de forma diferida y consume la API con `VITE_API_URL` vacío por defecto, de modo que nginx resuelve `/api` en el mismo origen. Las rutas principales son:

| Ruta | Pantalla |
|---|---|
| `/` | Panel de producción |
| `/ordenes`, `/ordenes/:id` | Órdenes de producción y detalle |
| `/lotes`, `/lotes/:id` | Lotes y trazabilidad del lote |
| `/recetas`, `/recetas/:code` | Productos/recetas y ficha con BOM |
| `/inventario` | Inventario y movimientos |
| `/compras` | Compras y recepción de leche |
| `/ventas` | Ventas y despachos |
| `/calidad` | Controles de calidad |
| `/alarmas` | Alarmas del SCADA |
| `/reportes` | Reportes OEE, producción y órdenes |
| `/configuracion` | Perfil, sistema y usuarios |
| `/login` | Inicio de sesión y acceso demo |

### 2.3 Modelo de Datos

**Tablas del SCADA:**

| Tabla | Uso en el MES/ERP |
|---|---|
| `batches` | Lotes reales. Base de trazabilidad y métricas planificado vs. real |
| `oee_samples` | Muestras de OEE por lote. El último valor es el OEE final del lote |
| `alarms` | Alarmas del SCADA. Se muestran sin reconocerlas (el Ack vive en el SCADA) |
| `tag_history` | Últimos valores de tags para el estado de línea |
| `recipes` | Recetas y velocidades de referencia del gemelo |

**Tablas propias del MES/ERP:**

| Tabla | Propósito |
|---|---|
| `users` | Usuarios, roles y estado activo |
| `production_orders` | Órdenes de producción (código, receta, meta, prioridad, estado, fechas) |
| `production_order_batches` | Vínculo orden ↔ lote (un lote pertenece a una sola orden) |
| `inventory_items` | Ítems de inventario (SKU, categoría, stock, mínimo, costo) |
| `stock_movements` | Movimientos IN/OUT/ADJUST con referencia documental |
| `recipe_components` | BOM por receta (cantidades por lote estándar de 550 L) |
| `quality_checks` | Controles de calidad por lote (pH, grasa, temperatura, resultado) |

**Tablas propias del ERP:**

| Tabla | Propósito |
|---|---|
| `suppliers` | Proveedores de leche, insumos y empaques |
| `purchase_orders` / `purchase_order_lines` | Órdenes de compra y sus líneas |
| `milk_receptions` | Recepciones de leche cruda con ensayos de plataforma |
| `customers` | Clientes (supermercado, distribuidor, tienda, institucional) |
| `sales_orders` / `sales_order_lines` | Pedidos de venta y sus líneas |

Las tablas del MES/ERP se crean en el esquema `public` de la misma base de datos. El backend **no ejecuta `ALTER` ni `DROP`** sobre las tablas del SCADA. La única escritura permitida sobre ellas es la edición de recetas por un administrador.

### 2.4 API REST

| Prefijo | Dominio |
|---|---|
| `/api/auth` | Login, usuario actual y acceso de demostración |
| `/api/users` | Usuarios y roles (solo admin) |
| `/api/dashboard` | KPIs y series del panel |
| `/api/recipes` | Recetas y ficha de producto con BOM |
| `/api/production-orders` | Órdenes de producción y vínculo con lotes |
| `/api/batches` | Lotes del SCADA y trazabilidad |
| `/api/inventory` | Ítems, movimientos, stock y consumo por lote |
| `/api/quality` | Controles de calidad y valores de referencia |
| `/api/alarms` | Alarmas del SCADA (solo lectura) |
| `/api/purchasing` | Proveedores, órdenes de compra y leche |
| `/api/sales` | Clientes y pedidos de venta |
| `/api/erp` | Resumen del ERP |
| `/api/reports` | OEE, producción y cumplimiento (JSON/CSV) |
| `/api/health` | Salud del servicio y de la base de datos |

---

## 3. Funcionalidades del MES/ERP

### 3.1 Autenticación, Roles y Acceso de Demostración

- **JWT HS256** con expiración por defecto de **480 minutos**. Contraseñas con **bcrypt**.
- Roles: **Administrador**, **Operador de línea** y **Analista de calidad**.
- `DEMO_ACCESS` activado por defecto: muestra en el login **un botón por rol** que permite entrar sin contraseña, pensado para la demostración.

| Acción | Admin | Operador | Calidad |
|---|:-:|:-:|:-:|
| Ver panel, lotes, recetas, órdenes, inventario, alarmas, calidad y reportes | ✔ | ✔ | ✔ |
| Crear/editar órdenes y vincular lotes | ✔ | ✔ | |
| Crear/editar ítems y movimientos de inventario | ✔ | ✔ | |
| Registrar controles de calidad | ✔ | | ✔ |
| Proveedores, órdenes de compra y ventas | ✔ | ✔ | |
| Recepción de leche cruda | ✔ | ✔ | ✔ |
| Editar recetas | ✔ | | |
| Gestionar usuarios | ✔ | | |

> Login MES/ERP\
> ![Login MES/ERP](./imagenes/9-mes-login.png)

### 3.2 Panel de Producción

El panel resume el estado de la planta con datos reales del SCADA:

- **KPIs del periodo** (día o turno): unidades producidas y empacadas, lotes en curso, lotes completados, OEE promedio y alarmas activas por severidad.
- **Estado de línea**: máquina de bolsas ON/OFF, envasadora ON/OFF, estado del robot, antigüedad de los datos y contadores; los tags con más de **60 s** sin actualizar se marcan como desactualizados.
- **Lotes en curso**: tarjetas con receta, ruta, progreso, producido/meta y OEE.
- **Tendencias**: OEE en el tiempo, producción por receta y tasa de producción (u/min), en rangos de **24 h** o **7 días**.
- Actualización automática de KPIs cada **15 s** y de series cada **60 s**.

> Panel de producción\
> ![panel de produccion](./imagenes/26-mes-panel-produccion.png)

### 3.3 Órdenes de Producción

- Estados y transiciones: **Borrador → Liberada → En proceso → Completada**, con cancelación desde los tres primeros estados.
- Código automático `OP-AAAAMMDD-NNN`.
- Campos: receta, meta de unidades, prioridad, fecha compromiso y notas.
- **Vinculación de lotes reales**: solo a órdenes liberadas o en proceso, solo si la receta coincide y solo un lote por orden. Al vincular una orden liberada pasa a *En proceso*.
- **Métricas planificado vs. real**: producido, empacado, cumplimiento (% producido/meta), merma (producido − empacado) y porcentaje de merma.
- Edición restringida: la receta solo se cambia en borrador; las órdenes finalizadas solo permiten editar notas.

> Ordenes de producción\
> ![ordenes de produccion](./imagenes/27-mes-ordenes-produccion.png)

### 3.4 Lotes y Trazabilidad

- Listado filtrable por estado (`RUNNING`, `DONE`, `CLOSED`), receta, ruta, fechas y búsqueda por id.
- Detalle del lote con:
  - Datos del lote y progreso producido/meta.
  - **Orden de producción** vinculada.
  - **Evolución del OEE** del lote.
  - **Alarmas ocurridas durante la ventana del lote**.
  - **Controles de calidad** del lote.
  - **Consumo teórico de materiales** (BOM escalado por producido/meta) y acción **“Registrar consumo”** cuando el lote finalizó.
- El consumo genera salidas de inventario por cada componente y una **entrada de producto terminado** con las unidades empacadas (o producidas si no hay empacadas). Solo se puede registrar una vez por lote.

### 3.5 Recetas y BOM

- Catálogo de recetas del SCADA (YB‑200, YV‑150, YV‑300) con ficha de producto.
- **BOM por lote estándar de 550 L**: materias primas (leche, azúcar, estabilizante, leche en polvo, cultivo, saborizante, colorante, pulpa/trozos) y empaques (bolsas/vasos y cajas), con costo estimado.
- Estadísticas de la receta: lotes producidos, unidades producidas/empacadas, OEE final promedio y último lote.
- **Aviso**: el SCADA vuelve a sembrar las recetas desde su propia configuración al reiniciar Node‑RED. Los cambios del MES/ERP son informativos y pueden sobrescribirse.

> Sección de recetas\
> ![Sección de recetas](./imagenes/10-mes-recetas.png)

### 3.6 Inventario

- Ítems en tres categorías: **materia prima**, **empaque** y **producto terminado**, con SKU, unidad de medida, stock actual, stock mínimo y costo unitario.
- **Movimientos** IN (entrada), OUT (salida) y ADJUST (ajuste con delta firmado). Toda operación actualiza el stock en la misma transacción y **rechaza stocks negativos**.
- **Alertas de bajo mínimo** y valorización del inventario (stock × costo).
- Consumo automático por lote y entrada de producto terminado al registrar el consumo.
- *Seed* inicial: **17 ítems** (materias primas, empaques y producto terminado), varios de ellos bajo mínimo para demostrar las alertas.

> Sección de inventario\
> ![Sección de inventario](./imagenes/11-mes-inventario.png)

### 3.7 Compras y Recepción de Leche

- **Proveedores** clasificados por tipo: leche, insumos y empaques.
- **Órdenes de compra** con estados **Borrador → Enviada → Recibida**. Al recibir, cada línea entra al inventario y actualiza el costo unitario.
- **Sugerencias de compra** para ítems bajo mínimo: cantidad sugerida = `2 × mínimo − stock`.
- **Recepción de leche cruda** con evaluación automática según **Decreto 616 de 2006**:
  - Temperatura ≤ 6 °C.
  - Acidez 13–17 °Th.
  - Grasa ≥ 3,0 % (si se mide).
  - Densidad 1,030–1,033 g/mL (si se mide).
  - Antibióticos negativos.
  - Si es **ACEPTADA**, los litros entran a `MP-LECHE`; si es **RECHAZADA**, queda el registro con los motivos y no afecta el stock.

> Sección de recepción de leche\
> ![Sección de recepción de leche](./imagenes/12-mes-recepcion-leche.png)

### 3.8 Ventas y Despachos

- **Clientes** por canal: supermercado, distribuidor, tienda e institucional.
- **Pedidos de venta** con estados **Pendiente → Despachado**.
- Solo se venden **productos terminados**.
- Antes de despachar se valida el stock. Si falta, se muestra el detalle de faltantes y no se permite el despacho.

> Sección de ventas y despachos\
> ![Sección de recepción de leche](./imagenes/13-mes-ventas.png)

### 3.9 Calidad

- Controles de calidad vinculados a un lote: pH, grasa, temperatura, resultado y observaciones.
- Referencias: **pH final 4,4–4,6** y **grasa 2,6–3,1 %**.
- El sistema **sugiere** `CONFORME`/`NO_CONFORME` según los valores medidos, pero el analista puede registrar el resultado final.
- Historial filtrable por lote y resultado.

> Panel de calidad\
> ![panel de calidad](./imagenes/28-mes-calidad.png)

### 3.10 Alarmas

- Visualización **solo lectura** de las alarmas del SCADA, con filtros por severidad, estado, código y fechas.
- El reconocimiento se realiza **únicamente en el SCADA**. El MES/ERP no escribe `acked_at` para no interferir con el escritor del SCADA.

> Sección de alarmas\
> ![Sección de alarmas](./imagenes/14-mes-alarmas.png)

### 3.11 Reportes

| Reporte | Agrupaciones | Contenido |
|---|---|---|
| **OEE** | Día, semana o receta | Último OEE de cada lote, disponibilidad, rendimiento, calidad, OEE mínimo/máximo y tasa |
| **Producción** | Día o receta | Lotes, meta, producido, empacado, merma y % de merma |
| **Cumplimiento de órdenes** | — | Planificado vs. real, cumplimiento, merma y entrega a tiempo |

Todos los reportes permiten **exportación CSV** y usan por defecto los **últimos 30 días**.

> Panel de reportes\
> ![panel de reportes](./imagenes/29-mes-reportes.png)

### 3.12 Configuración y Usuarios

- **Perfil** del usuario autenticado y permisos.
- **Sistema**: sitio operativo, zona horaria, URL de la API, enlace a `/docs` y enlace al SCADA.
- **Gestión de usuarios** (solo admin): crear, editar nombre, rol, estado y contraseña. Un administrador **no puede desactivarse ni quitarse su propio rol**.

---

## 4. Integración con el SCADA

### 4.1 Base de Datos Compartida

El MES/ERP y el SCADA usan **la misma instancia de PostgreSQL 16** y el mismo esquema `public`. El SCADA escribe la producción y el MES/ERP la consume.

| Dato | Origen | Uso en el MES/ERP | Regla |
|---|---|---|---|
| `batches` | SCADA | Lotes, trazabilidad y métricas | Solo lectura |
| `oee_samples` | SCADA | OEE final del lote y series | Último muestreo por lote |
| `alarms` | SCADA | Consulta de alarmas | Solo lectura. Ack en SCADA |
| `tag_history` | SCADA | Estado de línea y contadores | Último valor por tag. Obsoleto > 60 s |
| `recipes` | SCADA | Catálogo y BOM | Lectura. Edición admin informativa |

### 4.2 Reglas de Convivencia

- **Sin comandos**: el MES/ERP no publica MQTT ni modifica el estado de la línea.
- **Lotes huérfanos**: una fila `RUNNING` sin muestras de OEE ni inicio reciente se excluye del panel y de los lotes en curso para no arrastrar estados antiguos tras reinicios del SCADA.
- **Recetas**: el SCADA las vuelve a sembrar al iniciar Node‑RED y controla la línea con su copia en memoria. El MES/ERP advierte que los cambios pueden sobrescribirse.
- **Tablas propias**: el backend crea las 14 tablas del MES/ERP de forma idempotente. `db/init.sql` solo se ejecuta con un volumen nuevo.

---

## 5. Arquitectura de Contenedores

### 5.1 Servicios de Docker Compose

| Servicio | Imagen / build | Puerto | Persistencia | Rol |
|---|---|---|---|---|
| `postgres` | `postgres:16-alpine` | `127.0.0.1:5432` | Volumen `postgres-data` + `db/init.sql` | Base de datos compartida |
| `node-red` | `nodered/node-red:5.0.10` | `127.0.0.1:1880` | Bind mount `./node-red-data` | SCADA |
| `mes-backend` | Build `./mes/backend` | `127.0.0.1:8000` | Stateless | API FastAPI |
| `mes-frontend` | Build `./mes/frontend` | `127.0.0.1:8080` | Stateless | SPA React servida por nginx |

**Características comunes:** `restart: unless-stopped`, red interna por defecto de Compose y resolución por nombre de servicio (`postgres`, `mes-backend`).

### 5.2 Arranque, Dependencias y Healthchecks

```mermaid
flowchart TB
    PG[("postgres:16-alpine<br/>healthcheck pg_isready")]
    NR["node-red<br/>nodered/node-red:5.0.10"]
    BE["mes-backend<br/>FastAPI :8000<br/>healthcheck /api/health"]
    FE["mes-frontend<br/>nginx :8080<br/>healthcheck /healthz"]

    PG -->|"service_healthy"| NR
    PG -->|"service_healthy"| BE
    BE -->|"service_healthy"| FE
    FE -- "/api → proxy" --> BE
    BE -- "SQL" --> PG
    NR -- "SQL" --> PG
```

- `postgres` define `pg_isready` cada 5 s (20 reintentos) como condición de salud.
- `mes-backend` espera a que PostgreSQL esté *healthy* y expone `/api/health` (200 si la base responde, 503 si no).
- `mes-frontend` espera a que el backend esté *healthy*; nginx resuelve `mes-backend` por DNS interno y hace proxy de `/api`, `/docs` y `/openapi.json`.
- El frontend es una **SPA**: `index.html` y las rutas del cliente se redirigen a `index.html`.

### 5.3 Imágenes y Build

- **Backend:** `python:3.12-slim`; instala `requirements.txt` y ejecuta `uvicorn` en el puerto 8000.
- **Frontend:** build multi-stage `node:20-alpine` → `nginx:1.27-alpine`. Usa `npm ci` si existe `package-lock.json`.
- **SCADA:** imagen oficial `nodered/node-red:5.0.10`. Un *entrypoint* instala automáticamente la paleta declarada en `node-red-data/package.json` antes de arrancar.

### 5.4 Persistencia y Configuración

| Recurso | Tipo | Contenido |
|---|---|---|
| `postgres-data` | Volumen nombrado | Datos de PostgreSQL (producción, históricos del SCADA y tablas del MES/ERP) |
| `./node-red-data` | Bind mount | Flujos, configuración y credenciales del SCADA |
| `mes-backend` / `mes-frontend` | Sin volumen | Contenedores stateless. Se recrean sin perder datos |

La configuración se toma de `.env` (no versionado). `.env.example` documenta todas las variables. **El repositorio nunca contiene secretos reales**.

### 5.5 Operación Local

```bash
cp .env.example .env          # completar credenciales y secretos
docker compose up -d --build  # construir y arrancar todos los servicios
docker compose ps             # verificar estado "healthy"
docker compose logs -f mes-backend
docker compose down           # detener sin borrar datos
```

> No usar `docker compose down -v` como limpieza habitual: elimina los volumenes persistentes `postgres-data` y `node-red-data`.

> Verificación en terminal del entorno Docker
> ![Verificación en terminal del entorno Docker](./imagenes/15-docker-compose.png)

---

## 6. Despliegue en Huawei Cloud

### 6.1 Arquitecturas del Servicio en la Nube

#### 6.1.1 Arquitectura de Producción

![Arquitectura de producción](./imagenes/16-prod-architecture.png)

#### 6.1.2 Arquitectura Demostrativa

![Arquitectura demostrativa](./imagenes/17-demo-architecture.png)

La arquitectura usa máquinas virtuales en la nube de Huawei con Docker y Docker Compose. El servicio de máquina virtual en Huawei Cloud lleva el nombre de **ECS**. Los servicios se publican por defecto en `127.0.0.1`, de modo que **no quedan expuestos directamente a Internet**; el acceso se realiza mediante **túnel SSH** y el acceso se restringe a través del **Security Group** y se protege usando el servicio **NAT Gateway** de Huawei Cloud.

### 6.2 Requisitos de la ECS

- Docker Engine y el plugin **Docker Compose**.
- Git para clonar el repositorio.
- Grupo de seguridad con **SSH (22/tcp)** habilitado solo para las IP administrativas.
- Suficiente disco para las imágenes y el volumen de PostgreSQL.

### 6.3 Pasos de Despliegue

```bash
# 1. Clonar el repositorio
git clone https://github.com/dcortesav/apm-cloud-project.git
cd apm-cloud-project

# 2. Crear el .env propio del ECS (no copiar secretos locales)
cp .env.example .env
# Editar: POSTGRES_*, JWT_SECRET, ADMIN_PASSWORD, DEMO_ACCESS=false,
#         NODE_RED_CREDENTIAL_SECRET, MES_BIND_ADDR=127.0.0.1

# 3. Construir y arrancar todos los servicios
docker compose up -d --build
docker compose ps
```

### 6.4 Acceso Desde el Bastión

Con la configuración por defecto (`127.0.0.1`), usar un túnel SSH:

```bash
ssh -L 8080:localhost:8080 -L 8000:localhost:8000 -L 1880:localhost:1880 <usuario>@<ip-ecs>
```

| Servicio | URL local |
|---|---|
| MES/ERP (frontend) | `http://localhost:8080` |
| API / Swagger | `http://localhost:8080/docs` |
| Editor Node‑RED | `http://localhost:1880` |
| SCADA | `http://localhost:1880/dashboard/SCADA` |

**Recomendación:** construir el frontend con `VITE_API_URL=` vacío para que nginx haga el proxy en el mismo origen; así solo es necesario tunelizar el puerto **8080**.

### 6.5 Actualizaciones y Respaldo

- **Cambios de MES/ERP o Frontend:** `git pull` + `docker compose up -d --build`.
- **Cambios de flujos del SCADA:** `git pull` + `docker compose restart node-red`.
- **Respaldo:** `pg_dump` periódico de la base de datos y copia de seguridad del volumen `postgres-data`.
- **Registro:** `docker compose logs -f` por servicio.

### 6.6 Seguridad en Producción

| Medida | Acción |
|---|---|
| Acceso demo | `DEMO_ACCESS=false` en las variables de entorno|
| Contraseñas | `ADMIN_PASSWORD` fuerte y cambio tras el primer login; `POSTGRES_PASSWORD` fuerte |
| Credenciales SCADA | `NODE_RED_CREDENTIAL_SECRET` estable y respaldado |
| Exposición | Mantener `127.0.0.1` + túnel SSH|
| Base de datos | **Nunca** publicar PostgreSQL en Internet |

**Credenciales iniciales.** En el primer arranque, si no existe un usuario con `ADMIN_EMAIL`, el backend lo crea con `ADMIN_PASSWORD`. Si esta variable está vacía, se genera una contraseña aleatoria que se imprime **una sola vez** en `docker compose logs mes-backend`. Cambiar las variables después no modifica un usuario existente.

### 6.7 Evidencias del Despliegue con Terraform

El despliegue de los servicios en la nube se automatizó haciendo uso de la herramienta de IaC, **Terraform**. Puede acceder al repositorio del proyecto de terraform en el siguiente [enlace](https://github.com/dcortesav/apm-cloud-terraform-project.git).

> Confirmación de despliegue exitoso en la terminal\
> ![terraform terminal](./imagenes/30-cloud-terraform-terminal.png)

> Confirmación de despliegue en la consola de Huawei Cloud\
> ![consola huawei cloud](./imagenes/31-cloud-console.png)
> ![ecs huawei cloud](./imagenes/36-cloud-ecs-console.png)

> Creación exitosa de tunel SSH\
> ![tunel ssh](./imagenes/32-cloud-ssh-access.png)

> Confirmación de salud de los contenedores Docker\
> ![docker huawei cloud](./imagenes/33-cloud-docker.png)

> Consulta de la contraseña del MES/ERP dentro de la ECS\
> ![contrasena mes/erp ecs](./imagenes/34-cloud-password.png)

> Acceso al SCADA y al MES/ERP en Huawei Cloud\
> ![acceso huawei cloud services](./imagenes/35-cloud-mes-running.png)

---

## 7. Limitaciones y Trabajo Futuro

| Limitación actual | Mejora propuesta |
|---|---|
| MES/ERP de un solo tenant (Planta La Hacienda) | Multitenancy si se despliega para varias plantas |
| `DEMO_ACCESS=true` por defecto | Desactivarlo en producción y usar usuarios nominales |
| Sin CI/CD ni registro de imágenes | Pipeline de build/publicación y despliegue automatizado |
| Recetas editables desde el MES/ERP pero sobrescritas por el SCADA | Convertir al SCADA en fuente única también de la edición, o sincronizar |
| Sin respaldo automático programado | Política de backups de PostgreSQL y del volumen |

---

## 8. Comentarios Finales

El MES/ERP implementado extiende el SCADA con una capa de gestión completa y coherente con la operación real: **planificación de órdenes, trazabilidad de lotes, inventario con BOM, calidad, compras de leche, ventas y reportes**, todo sobre una **base de datos compartida** y sin interferir con el control de la línea.

La solución está implementada con **contenedores Docker**, con servicios desacoplados, healthchecks, volúmenes persistentes y configuración por variables de entorno. Esta arquitectura permite reproducir el entorno en local y desplegarlo en la nube, en este caso en **Huawei Cloud** mediante Git y `docker compose`, manteniendo los puertos cerrados y el acceso por túnel SSH.

---

## Anexo A — Variables de entorno principales

| Variable | Servicio | Uso |
|---|---|---|
| `TZ` | Todos | Zona horaria (por defecto `America/Bogota`) |
| `POSTGRES_DB` / `POSTGRES_USER` / `POSTGRES_PASSWORD` | PostgreSQL, Node‑RED, MES/ERP | Base de datos compartida |
| `NODE_RED_CREDENTIAL_SECRET` | Node‑RED | Cifrado de credenciales del SCADA |
| `JWT_SECRET` | MES/ERP backend | Firma de tokens; si falta, se genera uno aleatorio por arranque |
| `JWT_EXPIRE_MINUTES` | MES/ERP backend | Duración del token (480 por defecto) |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` / `ADMIN_NAME` | MES/ERP backend | Administrador inicial (solo se crea si no existe) |
| `DEMO_ACCESS` | MES/ERP backend | Botones de acceso por rol sin contraseña (`true` por defecto) |
| `CORS_ORIGINS` | MES/ERP backend | Orígenes permitidos para llamadas directas a la API |
| `MQTT_URL` | MES/ERP backend | Opcional y de solo lectura; el MVP no se conecta |
| `VITE_API_URL` | Frontend (build) | URL de la API; vacío = mismo origen vía nginx |
| `VITE_SCADA_URL` | Frontend (build) | Enlace al SCADA mostrado en Configuración |
| `MES_BIND_ADDR` | MES/ERP frontend/backend | Dirección de publicación (`127.0.0.1` por defecto) |

---

## Anexo B — Endpoints principales

| Método y ruta | Descripción |
|---|---|
| `POST /api/auth/login` / `POST /api/auth/token` | Inicio de sesión (JSON / OAuth2 para Swagger) |
| `GET /api/auth/me` | Usuario autenticado |
| `GET /api/dashboard/kpis?period=day\|shift` | KPIs del periodo y estado de línea |
| `GET /api/dashboard/series?range=24h\|7d` | Series de OEE y producción |
| `GET/POST /api/production-orders` | Listar / crear órdenes |
| `PATCH /api/production-orders/{id}/status` | Cambiar estado |
| `POST/DELETE /api/production-orders/{id}/batches[/{batch_id}]` | Vincular / desvincular lote |
| `GET /api/batches` / `GET /api/batches/{id}` | Listar / detalle y trazabilidad |
| `POST /api/batches/{id}/order` | Asignar lote a orden |
| `GET/POST/PUT /api/inventory/items` | Ítems de inventario |
| `GET/POST /api/inventory/movements` | Movimientos de stock |
| `GET /api/inventory/stock` | Stock y alertas de mínimo |
| `POST /api/inventory/consume-batch/{batch_id}` | Consumo teórico del lote |
| `GET/POST /api/quality/checks` | Controles de calidad |
| `GET /api/quality/reference` | Rangos de referencia |
| `GET /api/alarms` | Alarmas del SCADA (solo lectura) |
| `GET /api/purchasing/suppliers` · `POST/PUT` | Proveedores |
| `GET/POST /api/purchasing/orders` · `PATCH .../status` | Órdenes de compra |
| `GET /api/purchasing/suggestions` | Sugerencias de compra |
| `GET/POST /api/purchasing/milk` | Recepciones de leche |
| `GET/POST /api/sales/customers` · `PUT` | Clientes |
| `GET/POST /api/sales/orders` · `PATCH .../status` | Pedidos de venta |
| `GET /api/reports/oee` · `production` · `orders` | Reportes (`?export=csv`) |
| `GET /api/health` | Salud del servicio y de la base de datos |

---

## Referencias

- **FastAPI** — https://fastapi.tiangolo.com/
- **SQLAlchemy 2.0** — https://docs.sqlalchemy.org/en/20/
- **React** — https://react.dev/
- **TanStack Query** — https://tanstack.com/query
- **Docker Compose** — https://docs.docker.com/compose/
- **Huawei Cloud ECS** — documentación de Elastic Cloud Server.
