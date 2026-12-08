# SCADA Cremia Automations

Este documento describe el **diseño, implementación y evidencias del módulo de SCADA** para el gemelo digital de la línea de producción de yogur de la planta *La Hacienda*.

El SCADA se implementa en **Node‑RED 5.0**, junto con el pluggin **Dashboard 2.0**. El SCADA persiste históricos en **PostgreSQL 16** y se comunica con el gemelo mediante **HiveMQ**, un **broker MQTT** alimentado por la capa **OPC UA/DA** del lado del gemelo.

El SCADA se ejecuta como servicio **Node‑RED** dentro de un contenedor y expone la HMI en la ruta `http://localhost:1880/dashboard`. Los detalles de despliegue y del resto de servicios se remiten al documento de arquitectura.

Con el objetivo de evidenciar el desarrollo técnico, en este documento se hace referencia a la estructura del proyecto que contiene el SCADA desarrollado. Para lo anterior, refierase al repositorio del proyecto: [apm-cloud-project](https://github.com/dcortesav/apm-cloud-project.git).

---

## 1. Arquitectura e Implementación del SCADA

### 1.1 Componentes

| Componente | Tecnología | Responsabilidad |
|---|---|---|
| HMI | **Node‑RED Dashboard 2.0** (@flowfuse) | Pantallas, widgets, operación |
| Motor de lógica | **Node‑RED 5.0.10** | Cálculo de estados, tasas, OEE, lotes y alarmas |
| Persistencia | **PostgreSQL 16** | Históricos: tags, OEE, lotes, alarmas y recetas |
| Comunicación | **MQTT** (`mqtt-dashboard.com:1883`) | Intercambio de señales y comandos con el gemelo |

El gemelo digital de la línea de producción se desarrolla en **Siemens NX MCD** y el de la celda robotizada en **ABB RobotStudio**, en computadores externos. Estos exponen sus señales vía **OPC UA/DA** hacia su respectivo *gateway* en **Node-RED**, el cual las publica en el broker MQTT que consume el SCADA.

> Arquitectura de Comunicaciones\
> ![Arquitectura de Comunicaciones](./imagenes/6-arquitectura.png)

### 1.2 Organización del Flujo en Node‑RED

El desarrollo se concentra en `node-red-data/flows.json`, organizado en módulos funcionales:

| Módulo (nodo) | Función |
|---|---|
| **Tag Store** | Normaliza los tags MQTT recibidos (números, booleanos) y los guarda con marca de tiempo en el contexto global. |
| **Engine · supervisión/OEE/alarmas/lote** | Núcleo del SCADA. Calcula tasas, estados, salud de comunicaciones, OEE, progreso, alarmas y tarjeta de lote; actualiza 29 salidas hacia la HMI. |
| **Seleccionar receta** | Carga la receta elegida y prellena sus KPIs y la meta por defecto. |
| **Aplicar receta** | Fija receta, ruta y meta activas. Publica comandos de meta e **interlock**. Conmuta la vista de la HMI.|
| **Reconocer alarmas** | Marca como reconocidas las alarmas activas y las entradas del registro. |
| **DB init** | Crea las tablas defensivamente y actualiza las recetas. |
| **DB historical writer** | Escribe en base de datos cada **5 s**: tags, lotes, alarmas y muestras de OEE. |
| **Hist lotes / Hist OEE / Hist alarmas** | Consultan la base de datos cada **10 s** para las tablas de la pestaña Histórico. |

### 1.3 Seguridad y persistencia del flujo

- Editor Node‑RED protegido con `adminAuth`, y dashboard protegido con `httpNodeAuth`.
- Credenciales de nodo cifradas en `flows_cred.json` mediante `NODE_RED_CREDENTIAL_SECRET`.
- `flows.json` es la fuente versionada del desarrollo; la carpeta `node-red-data/` está montada como volumen persistente.
- Las credenciales por defecto deben rotarse antes de cualquier uso real.

### 1.4 Archivos del módulo SCADA

```text
node-red-data/flows.json      # Flujo SCADA: HMI, lógica, alarmas, recetas e históricos
node-red-data/settings.js     # Runtime y seguridad
node-red-data/package.json    # Paleta: Dashboard 2.0, ui-led y pg
db/init.sql                   # Esquema de base de datos y semilla de recetas
```
> Node‑RED Workspace\
> ![Node-RED Workspace](./imagenes/1-node-red-workspace.png)

---

## 2. Comunicación e Interoperabilidad

### 2.1 Estructura MQTT

```text
G1amp/
└── NX-robot_Studio/
    ├── plc/      → señales del PLC/gemelo de las máquinas
    ├── robot/    → señales del robot ABB
    └── scada/    → comandos del SCADA hacia la planta
```

Broker: `mqtt-dashboard.com:1883` · QoS 0 · autodetección de tipo · reconexión automática cada 15 s.

### 2.2 Señales de Entrada

**Siemens NX / Studio 5000**

| Topic | Señal | Tipo |
|---|---|---|
| `…/plc/on_maquina_bolsas` | Marcha máquina de bolsas | `bool` |
| `…/plc/count_bolsas` | Conteo acumulado de bolsas | `int` |
| `…/plc/count_bolsas_final_banda` | Conteo de bolsas empacadas | `int` |
| `…/plc/on_envasadora` | Marcha máquina de vasos | `bool` |
| `…/plc/count_vasos` | Conteo acumulado de vasos | `int` |
| `…/plc/count_vasos_final_banda` | Conteo de vasos empacados | `int` |
| `…/plc/contador_cajas_finales` | Cajas completadas | `int` |

**RobotStudio**

| Topic | Señal | Interpretación |
|---|---|---|
| `…/robot/nEstado` | Estado del robot | `0` Reposo · `1` Operando · `2` Parado/falla |
| `…/robot/nCiclos` | Ciclos acumulados | Conteo de ciclos |

### 2.3 Comandos de Salida

| Topic | Comando | Payload | Pulso |
|---|---|---|---|
| `…/scada/inicio_bolsas_salida` | Arranque máquina de bolsas | `true` | 500 ms |
| `…/scada/apagado_bolsas` | Paro máquina de bolsas | `true` | 500 ms |
| `…/scada/inicio_vasos_salida` | Arranque máquina de vasos | `true` | 500 ms |
| `…/scada/apagado_vasos` | Paro máquina de vasos | `true` | 500 ms |
| `…/scada/start_robot` | Arranque robot | `true` | 1000 ms |
| `…/scada/stop_robot` | Paro robot | `true` | 1000 ms |
| `…/scada/meta_bolsas` | Meta del lote de bolsas | número | puntual |
| `…/scada/meta_vasos` | Meta del lote de vasos | número | puntual |

Los botones envían un **pulso** para emular el flanco de un pulsador y evitar comandos mantenidos.

### 2.4 Rol de OPC

La comunicación con el gemelo se apoya en **OPC UA/DA** como interfaz de exposición de señales de NX MCD y RobotStudio, se prefiere usar **OPC UA** cuando esté disponible puesto que es una **versión modernizada de OPC DA**. El *gateway* de cada gemelo, el cual consiste en un **Node-RED local**, traduce esas señales a los topics MQTT que consume el SCADA. En este modulo, el SCADA consume y publica **MQTT**; la configuración OPC se evidencia en los módulos de gemelo digital y de celda robotizada.

> Node‑RED MQTT\
> ![Node-RED MQTT](./imagenes/2-node-red-mqtt.png)

---

## 3. Diseño de la HMI Bajo ISA‑101

### 3.1 Filosofía *"Gray is good"*

La HMI sigue el estándar **ANSI/ISA‑101.01** (*High‑Performance HMI*). El principio rector: **con todo normal, la pantalla permanece neutra**; el color se reserva para lo que requiere atención.

- Fondo gris claro, sin degradados ni fondos negros.
- Sin sombras, brillos, ni animaciones. Plano 2D.
- **Estado nunca solo por color**: todo indicador lleva etiqueta de texto.
- Tipografía, tamaños y semántica consistentes en todas las pestañas.
- Botones neutros; colores saturados reservados para alarmas.

### 3.2 Semántica de Color

| Rol | HEX | Representación | Uso |
|---|---|---|---|
| Marcha / comunicación OK | `#2E7D32` | 🟩 | Equipo en marcha, enlace activo |
| Detenido / neutro | `#9E9E9E` | ⬜ | Equipo parado |
| Anormal / crítico | `#C62828` | 🟥 | Falla, alarma crítica |
| Advertencia / medio | `#F57C00` | 🟧 | Alarma media |
| LED sin condición | `#BDBDBD` | ◻️ | Alarma normal |
| Valor normal | `#212121` | — | Texto numérico |
| Etiqueta | `#616161` | — | Rótulos y unidades |

### 3.3 Tipografía, Layout y Tema

| Elemento | Definición |
|---|---|
| Tipografía | `Inter`, `Segoe UI`, `system-ui` |
| Fondo de página | `#E0E0E0` |
| Tarjetas de grupo | `#F0F0F0`, borde `#BDBDBD`, sin sombra |
| Tema | “Gris Neutro” (`superficie #E8E8E8`, `primario #37474F`) |

### 3.4 Reglas de Interacción

- **Vista dinámica por ruta:** al aplicar una receta se muestra solo la máquina de esa ruta y se oculta la otra.
- **Estado global en texto:** “EN MARCHA”, “DETENIDA”, “SIN PRODUCCIÓN”, “FALLA ROBOT”, “SIN COMUNICACIÓN”.
- **Operación explícita:** botones Inicio/Apagado por máquina y robot, con etiquetas claras.

> Aplicación de ISA 101\
> ![SCADA ISA 101](./imagenes/3-contraste-isa-101.png)
---

## 4.HMI

La HMI es una página con **seis pestañas**:

| Pestaña | Contenido principal |
|---|---|
| **Operación** | Cabecera, estado de línea y comunicaciones, indicadores, máquina de bolsas, máquina de vasos, cajas completadas, estado y control del robot |
| **Recetas** | Selección de receta y formulario de meta. Receta activa |
| **Alarmas** | Indicadores críticos/advertencias, LEDs por regla, reconocimiento e historial |
| **Tendencias** | Gráficos en vivo de producción y de componentes del OEE |
| **Histórico** | Tablas de lotes y muestras de OEE desde la base de datos |
| **Lote** | Tarjeta del lote en curso (receta, estado, producido/meta, transcurrido, ETA) |

### 4.1 Operación

- **Cabecera:** título, planta, reloj/fecha en vivo y leyenda En marcha/Detenido.
- **Estado de línea y comunicaciones:** texto de estado global, LEDs de comunicación NX y RobotStudio e indicadores de alarmas.
- **Indicadores de planta:** gauges de Disponibilidad, Eficiencia, Calidad y OEE.
- **Máquina de bolsas / vasos:** LED de marcha, conteos producidos y empacados, tasa (u/min), barra de progreso vs. meta y botones de operación. Solo se muestra la máquina de la ruta activa.
- **Cajas completadas:** contador final.
- **Robot ABB:** LED “Robot Operando”, estado textual, ciclos, tasa y botones de inicio/paro.

> Panel de operación\
> ![panel de operacion](./imagenes/18-scada-operacion.png)

### 4.2 Recetas

Desplegable con las tres recetas, KPIs de la receta (**Producto, Ruta, Llenado, Vel. referencia**), formulario **“Meta y aplicar”** con meta prellenada y texto de **Receta Activa** (ej. `YB‑200 · Bolsas · Meta 3079 u`).

> Recetas\
>![Recetas](./imagenes/4-recetas.png)

### 4.3 Alarmas

Indicador de alarmas **Críticas** y **Advertencias**, botón **“Reconocer todas”**, seis grupos de LEDs por familia (Comunicaciones, Bolsas, Vasos, Robot, Rendimiento) y tabla de **Historial de Alarmas**.

> Alarmas\
>![Alarmas](./imagenes/5-alarmas.png)

### 4.4 Tendencias

Dos gráficos de línea con actualización y retención de 10 minutos:

- **Producción (u/min):** Bolsas/min, Vasos/min, Ciclos/min.
- **OEE (%):** Disponibilidad, Rendimiento, Calidad, OEE.

> Panel de tendencias\
>![panel de tendencias](./imagenes/19-tendencias.png)

### 4.5 Histórico

- **Historial de Lotes:** últimas 20 filas de la tabla en la base de datos `batches` (inicio, receta, ruta, meta, producido, empacado, estado).
- **Muestras de OEE:** últimas 30 filas de la tabla en la base de datos `oee_samples` (hora, receta, disp., rend., cal., OEE, velocidad).

> Panel de históricos\
>![panel de historicos](./imagenes/20-historicos.png)

### 4.6 Lote

Tarjeta del lote actual con receta/lote, estado (`EN CURSO` / `COMPLETADO` / `CERRADO`), producido/meta, tiempo transcurrido y ETA estimada.

> Panel de lote\
> ![panel de lote](./imagenes/21-scada-lote.png)

---

## 5. Supervisión de Estados

### 5.1 Equipos y Comunicaciones

| Equipo | Señal | Estados |
|---|---|---|
| Máquina de bolsas | `on_maquina_bolsas` | LED verde = en marcha · gris = detenida |
| Máquina de vasos | `on_envasadora` | LED verde = en marcha · gris = detenida |
| Robot ABB | `nEstado` | Reposo · Operando (LED verde) · Parado/falla |

La salud de comunicación se calcula por la **antigüedad de la señal más reciente**: si no hay datos en los últimos **15 s**, el dominio se considera **sin comunicación** (LED rojo).

### 5.2 Estado Global de la Línea

| Estado | Significado |
|---|---|
| SIN COMUNICACIÓN | No llegan datos del PLC/gemelo ni del robot |
| FALLA ROBOT | El robot reporta estado Parado (2) |
| EN MARCHA | Equipo encendido y con producción |
| SIN PRODUCCIÓN | Equipo encendido pero sin avance de conteo |
| DETENIDA | Equipos apagados |

---

## 6. Variables de Proceso y Tasas

Los conteos del gemelo son **acumulados**. El SCADA calcula el delta entre muestras y una **media móvil exponencial (EWMA)** para suavizar la tasa:

```text
inst = (Δconteo / Δt_segundos) × 60          → u/min
rate = α · inst + (1 − α) · rate_anterior    → α = 0.2
```

- Si el contador retrocede, se interpreta como reinicio.
- Sin dato, la tasa decae al 50 % para “olvidar” suavemente.
- Se mantienen tres tasas: **bolsas/min**, **vasos/min** y **ciclos/min**.

El progreso frente a meta proviene solo del lote activo de la ruta:

```text
progreso% = min(100, producido / meta × 100)
etiqueta  = "producido / meta"  (o "sin meta")
```

> Tasa y progreso\
> ![tasa y progreso](./imagenes/22-scada-tasa-produccion.png)

---

## 7. Indicadores OEE

El OEE se calcula como:

```text
OEE = Disponibilidad (A) × Rendimiento (P) × Calidad (Q)
```

| Indicador | Definición en el SCADA |
|---|---|
| **Disponibilidad (A)** | Fracción de tiempo con línea en marcha (ventana móvil de 5 min) |
| **Rendimiento (P)** | Tasa real / velocidad de referencia del gemelo (ventana móvil de 5 min) |
| **Calidad (Q)** | Proporción de producto bueno (dato artificial) |
| **OEE** | `A × P × Q / 10000` en % |

Cada receta lleva una **velocidad de referencia calibrada para el gemelo** (`speed_ref_twin`), distinta de la esperada en la producción real de la planta, para que el OEE sea significativo aunque el gemelo corra más lento:

| Receta | Vel. nominal (u/min) | Vel. ref. gemelo (u/min) |
|---|---|---|
| YB‑200 | 30 | **8** |
| YV‑150 | 45 | **10** |
| YV‑300 | 35 | **8** |

La calibración se hace teniendo en cuenta que no se espera que el gemelo digital logre las tasas esperadas en la producción real debido a la alta demanda computacional que esto traería.

**Ventana móvil vs. acumulado:** los gauges usan una ventana móvil de 5 minutos; el OEE acumulado por lote (para histórico) usa todo el lote (`A = tiempo en marcha / planificado`, `P = tasa media / ref. gemelo`) y se muestrea cada 30 s.

> **Nota sobre la calidad.** En el gemelo digital no se modeló la el rechazo por calidad debido a la alta complejidad de esta implementación. Por ello, el indicador de calidad se modela como un paseo suave acotado en el rango **[85 %, 95 %]**.

> Indicadores\
> ![indicadores](./imagenes/23-scada-oee.png)

---

## 8. Gestión de Recetas

| Código | Nombre | Ruta | Llenado | Vel. nominal | Vel. ref. gemelo | Meta (u) | u/caja |
|---|---|---|---|---|---|---|---|
| **YB‑200** | Yogurt bebible con fresa | Bolsas | 200 ml | 30 | 8 | 3079 | 120 |
| **YV‑150** | Yogurt con fruta (mora) | Vasos | 150 ml | 45 | 10 | 4369 | 24 |
| **YV‑300** | Yogurt con trozos (melocotón) | Vasos | 300 ml | 35 | 8 | 2260 | 20 |

Cada receta incluye además sabor, presentación, fruta y porcentaje de azúcar (12 %, 10 % y 9 % respectivamente).

**Flujo de aplicación:** seleccionar receta → se cargan KPIs y meta por defecto → ajustar meta → **Aplicar receta**.

**Reglas:**
- La meta del formulario prevalece; si no es válida, se usa la de la receta.
- **Interlock de ruta:** aplicar bolsas envía `apagado_vasos`; aplicar vasos envía `apagado_bolsas`.
- La meta se publica en `scada/meta_bolsas` o `scada/meta_vasos`.
- La HMI muestra solo el grupo de la ruta activa.
- El lote se abrirá cuando arranque la máquina de esa ruta.

---

## 9. Gestión de Lotes

El lote se gestiona automáticamente:

> Lógica de gestión de lotes\
> ![Lógica de gestión de lotes](./imagenes/7-gestion-de-lotes.png)

| Dato | Descripción |
|---|---|
| `id` | Identificador `L-AAAAMMDDhhmmss-<ms>` |
| `recipeCode` / `route` | Receta y ruta |
| `target` | Meta de unidades |
| `baselineM` / `baselineB` | Conteos base al abrir el lote |
| `produced` / `packaged` | Producido y empacado |
| `runMs` / `planMs` | Tiempo en marcha / planificado |
| `status` | `RUNNING` / `DONE` / `CLOSED` |

**Apertura:** al arrancar la máquina de la ruta activa con receta/meta y sin lote en curso. **Cierre:** al detener la máquina (`CLOSED`) o al alcanzar la meta (`DONE`).

La **ETA** se estima como `(meta − producido) / tasa_media_lote × 60000 ms`.

> Seguimiento de lote\
> ![seguimiento de lote](./imagenes/24-scada-traza-lote.png)

---

## 10. Sistema de Alarmas

### 10.1 Catálogo

| Código | Severidad | Condición | *Debounce* | Mensaje |
|---|---|---|---|---|
| **COMM_NX** | Crítica | Sin datos del PLC/NX > 15 s | 1 s | Sin comunicación con NX/PLC |
| **COMM_ROBOT** | Crítica | Sin datos del robot > 15 s | 1 s | Sin comunicación con RobotStudio |
| **BAG_JAM** | Alta | Bolsas ON y `count_bolsas − count_bolsas_final_banda > 10` | 3 s | Atasco/acumulación en línea de bolsas |
| **CUP_JAM** | Alta | Vasos ON y `count_vasos − count_vasos_final_banda > 10` | 3 s | Atasco/acumulación en línea de vasos |
| **BAG_NO_PROD** | Alta | Bolsas ON y tasa < 0.1 u/min | 15 s | Máquina de bolsas en marcha sin producción |
| **CUP_NO_PROD** | Alta | Vasos ON y tasa < 0.1 u/min | 15 s | Máquina de vasos en marcha sin producción |
| **ROBOT_FAULT** | Alta | `nEstado = 2` | 2 s | Robot en estado Parado |
| **RATE_LOW** | Media | Equipo ON y tasa < 60 % de la referencia | 20 s | Ritmo por debajo de la referencia |
| **OEE_LOW** | Media | Lote en curso y OEE < 60 % | 20 s | OEE por debajo del 60 % |

### 10.2 Generación, Despeje y Reconocimiento

```text
si condición: count++
si no:        count = 0
si no activa y count ≥ debounce → ACTIVAR (registrar en log)
si activa y cesa la condición   → DESPEJAR (clearedAt)
```

> Lógica de gestión de alarmas\
> ![Lógica de gestión de alarmas](./imagenes/8-diagrama-alarmas.png)

- **Reconocer todas** marca `acked = true` en alarmas activas y entradas no reconocidas.
- El log conserva hasta **300** entradas; las **25** más recientes se persisten en `alarms` en la base de datos.
- LEDs por regla: gris (normal), ámbar (media activa), rojo (alta/crítica activa).

> Panel de alarmas\
> ![panel de alarmas](./imagenes/25-scada-alarmas.png)

---

## 11. Tendencias en Tiempo Real

Dos gráficos de línea con acción `append` y retención de **10 minutos**:

| Gráfico | Series | Eje Y |
|---|---|---|
| **Tendencias · Producción** | Bolsas/min, Vasos/min, Ciclos/min | u/min |
| **Tendencias · OEE** | Disponibilidad, Rendimiento, Calidad, OEE | % |

Las series se recalculan y envían cada **1 s** desde el Engine; para horizontes mayores se usan los históricos.

---

## 12. Históricos y Base de Datos

### 12.1 Modelo de Datos

| Tabla | Propósito | Columnas clave |
|---|---|---|
| **`tag_history`** | Serie temporal de tags | `ts`, `tag`, `value`, `quality` |
| **`oee_samples`** | Muestras de OEE por lote | `ts`, `batch_id`, `recipe`, `availability`, `performance`, `quality`, `oee`, `rate_u_min` |
| **`batches`** | Lotes de producción | `id`, `recipe`, `route`, `started_at`, `ended_at`, `target_units`, `units_produced`, `units_packaged`, `status` |
| **`alarms`** | Alarmas activas e históricas | `id`, `ts`, `code`, `severity`, `message`, `acked_at`, `cleared_at` |
| **`recipes`** | Recetas | `code`, `name`, `route`, `fill_ml`, `speed_nominal`, `speed_ref_twin`, `target_units`, `units_per_box`, … |

### 12.2 Escritura y Lectura

| Proceso | Cadencia | Acción |
|---|---|---|
| DB init | Al desplegar | Crea tablas y siembra recetas |
| DB historical writer | 5 s | `tag_history`, *upsert* de `batches`, `alarms` (últimas 25) |
| Muestreo OEE | 30 s (lote en curso) | Inserta en `oee_samples` |
| Consultas de histórico | 10 s | Lotes (20), OEE (30), alarmas (30) |

La conexión usa el módulo `pg` expuesto en `functionGlobalContext` y credenciales desde variables de entorno (`PGDATABASE`, `PG_USER`, `PG_PASSWORD`), nunca en texto plano dentro de los flujos. Las horas se presentan para la zona horaria **America/Bogota**.

---

## 13. Validación Funcional con el Gemelo Digital

La validación se ejecuta contra el gemelo en funcionamiento (NX MCD + RobotStudio), verificando la cadena completa. En el siguiente enlace podrá consultar un video que evidencia la comunicación éxitosa: [Comunicación SCADA - Gemelo Digital](https://youtu.be/_JvKInlcccY)

---

## 14. Limitaciones y Trabajo Futuro

| Limitación actual | Mejora propuesta |
|---|---|
| Calidad modelada artificialmente |Desarrollar e integrar una señal de rechazo por calidad en el gemelo digital |
| Broker MQTT público de pruebas | Migrar a un broker privado con TLS y autenticación |
| Credenciales por defecto del editor/dashboard | Rotarlas y centralizarlas en un gestor de secretos |
| Retención de tendencias de 10 min en pantalla | Análisis de horizontes largos mediante históricos |

---

## 15. Comentarios Finales

El módulo SCADA pretende cumplir con los requisitos instaurados por la industria de automatización: **HMI bajo ISA‑101**, supervisión y operación de la línea, **estados de equipos**, **variables de proceso**, **alarmas**, **tendencias**, **recetas**, **estado de lote**, **indicadores** e **históricos**.

La arquitectura por capas y la estructura de las comunicaciones por MQTT permiten una integración limpia con el gemelo digital en Siemens NX MCD y RobotStudio, mientras que la lógica de negocio permanece centralizada y versionada en el archivo de Node-RED `flows.json`.

---

## Referencias

- **ANSI/ISA‑101.01** — *Human‑Machine Interfaces for Process Automation Systems* (High‑Performance HMI).
- **ISA‑18.2** — *Alarm Systems for the Process Industries*.
- **ISO 22400** — KPIs de manufactura (OEE).
- **Node‑RED** — https://nodered.org/docs
- **Node‑RED Dashboard 2.0 (@flowfuse)** — documentación del paquete.
- **PostgreSQL 16** — https://www.postgresql.org/docs/16/
- **OPC Foundation** — https://opcfoundation.org
