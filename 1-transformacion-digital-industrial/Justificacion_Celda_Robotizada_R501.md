# Justificación técnica y económica de la celda robotizada R-501

Diseño completo, integración OT, análisis financiero y criterio de implementación diferida.

| | |
| :--- | :--- |
| **Proyecto** | Transformación Digital Industrial de la planta La Hacienda Productos Alimenticios (Guasca, Cundinamarca · 2.600 msnm) |
| **Módulo** | Módulo 4 · Celdas de Manufactura Robotizada (en articulación con los módulos 1, 2 y 3) |
| **Versión vigente** | Noviembre de 2026 |

---

## 1. La decisión en pocas palabras

> **En pocas palabras.** La celda robotizada R-501 se diseña por completo dentro del proyecto, pero no se compra todavía. Con dos lotes al día no hay ningún cuello de botella que el robot resuelva, y su costo bajaría el VPN de COP 189,4 millones a COP 44,5 millones. Dejamos el espacio, las señales y el programa listos para comprarla cuando la planta crezca.

La celda de encanastado, encajonado y paletizado **R-501** usa un robot industrial de 4 ejes ABB IRB 460. Dentro del alcance del proyecto se hace todo su diseño:

- se reserva su espacio físico al final de la banda CV-501;
- se hace su análisis de riesgos normativo (paquete 1.3.4, 60 h);
- se simula su cinemática y su flujo en ABB RobotStudio y Tecnomatix Plant Simulation (paquete 1.7.2, 60 h);
- se reservan sus interfaces de control en el PLC-01: 1 nodo EtherNet/IP de los 20 del diseño completo y 3 entradas digitales de las 68 señales del diseño completo.

Lo que se difiere a una etapa posterior es la compra y la instalación, que quedan fuera de la inversión inicial de COP 1.495,5 millones. Hay tres razones, todas verificadas con el modelo vigente (`herramientas/modelo.py`):

1. **Con 2 lotes al día, ninguna unidad (U1 a U8) necesita un robot.**
   - Entre U1 y U7 los procesos son recepción variable en cantinas (U1), dosificación gravimétrica y volumétrica dedicada (U2), fluidos en tubería sanitaria cerrada (U3–U5) y envasado automático dedicado de alta velocidad (U6–U7).
   - En U8 el empaque secundario es lento: como máximo 0,21 canastas/min en bolsas (YB-200) y 1,55 cajas/min en vasos (YV-150, una caja cada 39 s). En promedio ocupa 225 min/día, el 54 % del turno de 420 min del operador de empaque y cuarto frío.
   - La mesa acumuladora MA-501 (COP 6,0 millones) y el operario absorben esa carga sin frenar el flujo. El cuello de botella real de la planta es el tanque de proceso T-301, que con los dos lotes está ocupado las 24 h.
2. **Comprar R-501 ahora le quita la viabilidad financiera al proyecto.**
   - Los equipos de la celda cuestan COP 180,0 millones. Con el 8 % de montaje (COP 14,4 millones) y el 8 % de contingencia (COP 15,6 millones), la celda agrega COP 210,0 millones a la inversión, que pasa de COP 1.495,5 millones a COP 1.705,4 millones.
   - Suma además un mantenimiento anual mínimo del 3 % (COP 5,4 millones/año) y no reemplaza al operador de empaque y cuarto frío: el ahorro de nómina es de COP 0/año.
   - El VPN al 15 % después de impuestos cae un 76,5 %, de COP 189,4 millones a COP 44,5 millones. El equilibrio global sube del 91,5 % al 98,0 % de la capacidad máxima de 2 lotes/día.
   - En el umbral de las cartas de intención (90 % del volumen de vasos), el VPN se vuelve negativo: −COP 101,2 millones, con una TIR de 13,1 %.
   - Si se suma la ingeniería de integración en sitio, las adecuaciones neumáticas o civiles, o se evalúa sin valor residual en libros, el VPN es negativo incluso al 100 % del volumen planeado.
3. **Dejar el diseño y las reservas listos protege el crecimiento.** Reservar hoy la huella física, las 3 señales discretas y el nodo EtherNet/IP en el PLC-01 evita rediseños, sobrecostos de obra y paradas largas. Así, cuando la demanda crezca (3–4 lotes/día o más, o un segundo turno de empaque) y se cumpla el criterio de compra de R-501, la celda se instala sin tropiezos.

| Criterio | Solución del proyecto (MA-501 + 1 operario) | Celda R-501 (ABB IRB 460, etapa posterior) |
| :--- | :--- | :--- |
| Estado en el alcance vigente | Compra, montaje y puesta en marcha (fase 2) | Diseño completo (1.3.4), simulación (1.7.2) y reservas de OT y de espacio; compra diferida |
| Inversión directa en equipos | COP 6,0 millones (mesa acumuladora MA-501) | ≈ COP 180,0 millones (≈ COP 210,0 millones con montaje del 8 % y contingencia del 8 %) |
| Capacidad de empaque (U8) | Hasta ~2,0 cajas/min, con búfer de 2 min en MA-501 | Hasta 10 ciclos/min (utilización < 20 % con 2 lotes/día) |
| Personal en U8 | 1 operario de empaque y cuarto frío (5 operarios en la línea) | El mismo operario sigue siendo necesario para armar cajas, muestrear bolsas y atender CF-501 |
| VPN base (15 %, después de impuestos) | **COP 189,4 millones** (TIR 18,9 %, 3,9 años) | Cae a **COP 44,5 millones** (y a **−COP 101,2 millones** con el 90 % de los vasos) |
| Equilibrio global / vasos | 91,5 % global / 87,0 % vasos | 98,0 % global / 96,9 % vasos (por encima del umbral del 90 %) |

---

## 2. Evaluación etapa por etapa (U1 a U8)

Según el modelo físico y procedimental ANSI/ISA-88 ([Modelo_ISA88_Linea_Yogur.md](Modelo_ISA88_Linea_Yogur.md)), la línea tiene ocho unidades, de U1 a U8. Esta sección explica por qué un robot no aporta valor en las siete primeras y por qué en U8 es prematuro con el régimen de 2 lotes/día (600 lotes/año y 6.505 unidades conformes/día en promedio).

### 2.1 Unidad por unidad

**U1 · Recepción de leche cruda** (PL-101, TK-101, TK-102, P-101, LAB-101)

- La planta recibe 28 cantinas/día de 40 L: 14 para el lote 1, que van a TK-101, y 14 para el lote 2, que van a TK-102 a 4 °C. Son envases de aluminio y de plástico, distintos entre sí, que traen ganaderos de la zona.
- Según el Decreto 616 de 2006, cada cantina requiere inspección sensorial, toma de muestra y análisis individual en LAB-101 (acidez, pH, densidad, prueba de alcohol, temperatura y antibióticos) antes de mezclarla y pesarla (WT-101).
- Un robot no puede hacer ese análisis por cantina ni manejar con ventaja recipientes deformables con tapas distintas. La mejora real viene de la bomba sanitaria P-101 (3 m³/h, que reduce la carga de 28,4 min a 12 min), de TK-102 y del registro digital por cantina en HMI-01.

**U2 · Dosificación de insumos** (DS-201, DS-202, DS-206, P-203/P-204, BL-205)

- Los sólidos (75,7 kg de azúcar en YB-200, 0,206–0,412 kg de estabilizante y 5,7–7,1 kg de leche en polvo) se dosifican de forma automática por pérdida o ganancia de peso (WT-201, WT-202, WT-206). Lo hacen tornillos sinfín con variador, con corte grueso y fino (± 1 %).
- Los líquidos (P-203/P-204) se dosifican por conteo de pulsos.
- La única operación manual es pesar 7 g de cultivo láctico DVS liofilizado en la balanza Ethernet BL-205 (WT-205).
- Las tolvas cerradas de acero inoxidable AISI 316L son más higiénicas, más precisas, más fáciles de limpiar y mucho más baratas que cualquier manipulador robótico de sacos o de microingredientes.

**U3 a U5 · Tanque de proceso, homogeneización, enfriamiento y transferencia** (T-301, H-301, E-301, P-301, T-302)

- En estas unidades el producto es un fluido: leche estandarizada, mezcla pasteurizada a 85–90 °C, gel fermentado y yogur batido enfriado a 15–20 °C.
- Todo se mueve en circuito cerrado por tubería sanitaria AISI 316L (rugosidad Ra ≤ 0,8 µm, pendiente ≥ 1 %), con bombas centrífugas o de lóbulos (P-101, P-301 y H-301 a 150–200 bar). Lo dirigen válvulas sanitarias de asiento y de doble asiento (XV-101/102, XV-301/302, XV-401/402), y la limpieza es automática con CIP-901.
- Un robot, que manipula piezas sueltas, no tiene nada que hacer en un proceso cerrado de fluidos.

**U6 y U7 · Envasado de bolsas y vasos** (EMP-401, LL-402, P-403/MX-403, CK-401/402, CD-401/402)

- El envasado primario lo hacen máquinas dedicadas:
  - EMP-401 forma, llena y sella en vertical las bolsas YB-200 a 30 bolsas/min nominales;
  - LL-402 es una llenadora-selladora lineal de dos carriles: YV-150 a 45 vasos/min y YV-300 a 35 vasos/min, con dosificación de fruta en línea (P-403/MX-403);
  - ZS-403 verifica la tapa, CD-401/402 codifican y CK-401/402 controlan el peso del 100 % de las unidades con rechazo neumático.
- A 30–45 uds/min, y con un envase blando (bolsa) o un vaso abierto antes de la tapa, estas máquinas superan en higiene, repetibilidad y costo a la robótica *pick-and-place*, como los robots delta.

**U8 · Encanastado, encajonado y paletizado** (MA-501, CV-501, CF-501)

Es la única unidad donde un robot sería técnicamente posible, pero con 2 lotes/día no hace falta. Con la meta de OEE del envasado (disponibilidad del 92 % × rendimiento del 90 % = 82,8 % de velocidad efectiva sobre el tiempo de corrida), estas son las cadencias que llegan a U8:

| Formato | Unidades por empaque | Velocidad nominal | Velocidad efectiva | Cadencia de empaque | Por lote |
| :--- | ---: | :--- | :--- | :--- | :--- |
| Bolsas YB-200 (canastas) | 120 | 30 bolsas/min = 0,25 canastas/min (una cada 4,0 min) | 24,84 bolsas/min | **0,21 canastas/min** (una cada 4,8 min) | 26 canastas en 124 min |
| Vasos YV-150 (cajas) | 24 | 45 vasos/min | 45 × 0,828 = 37,3 vasos/min | **1,55 cajas/min** (una cada 39 s) | 183 cajas en 117 min |
| Vasos YV-300 (cajas) | 20 | 35 vasos/min | 35 × 0,828 = 29,0 vasos/min | **1,45 cajas/min** (una cada 41 s) | 113 cajas en 78 min |

- En el ciclo de 10 lotes en 5 días (5 de YB-200, 3 de YV-150 y 2 de YV-300), el envasado y el empaque activo promedian solo 225 min/día. Eso es el 54 % del turno de 420 min del operador de empaque y cuarto frío, que trabaja de 10:30 a 17:30.
- El takt global del envasado (3,9 s/unidad) es bastante mayor que el tiempo de ciclo (1,6–2,4 s/unidad).
- La mesa acumuladora MA-501 guarda 2 min de producto (~75–90 vasos). Con ese margen, el operario cierra cajas o hace un relevo breve, porque las cajas vienen armadas desde antes del turno. CV-501 lleva el producto al cuarto frío CF-501 sin cuellos de botella.

### 2.2 Resumen: ¿dónde aportaría un robot?

| Unidad ISA-88 | Qué se hace | Tecnología elegida | ¿Aporta valor un robot en el proyecto? |
| :--- | :--- | :--- | :--- |
| U1 Recepción | Manejo de 28 cantinas/día distintas y análisis de cada una | TK-101, TK-102, P-101, WT-101, LAB-101 | **No.** Envases no estandarizados e inspección fisicoquímica manual obligatoria |
| U2 Dosificación | Sólidos (0,2–75,7 kg), líquidos y 7 g de cultivo | Tolvas gravimétricas DS-201/202/206, P-203/204, BL-205 | **No.** La automatización fija es más higiénica, más precisa (± 1 %) y más barata |
| U3–U5 Proceso térmico y fluidos | Reacción biológica, transferencia de calor y bombeo cerrado | T-301, H-301, E-301, P-301, T-302, válvulas sanitarias | **No.** Fluidos en tubería cerrada AISI 316L |
| U6–U7 Envasado | Formado, llenado, sellado y control de peso a 30–45 uds/min | EMP-401, LL-402, CK-401/402, CD-401/402 | **No.** Las máquinas dedicadas son más rápidas y sellan mejor |
| U8 Empaque y frío | Encanastado (0,21/min) y encajonado (1,45–1,55 cajas/min) | MA-501 + CV-501 + 1 operario (R-501 diferida) | **Técnicamente sí, económicamente no** con 2 lotes/día (ver sección 3) |

---

## 3. Análisis económico

La evaluación vigente está en [Propuesta_Economica_y_Comercial.md](../3-planeacion-y-evaluacion-del-proyecto/Propuesta_Economica_y_Comercial.md) y en `herramientas/resultados.md`, y se calcula con `herramientas/modelo.py`. Usa pesos de 2026 sin IVA, una tasa de descuento del 15 %, un impuesto de renta del 35 % y un horizonte de 5 años. Con los 20 rubros, la línea base es esta:

| Concepto | Valor |
| :--- | :--- |
| Inversión total (20 rubros) | **COP 1.495,5 millones**: equipos y software COP 975,7 M, ingeniería de Cremia COP 333,7 M (4.780 h), montaje del 8 % COP 75,3 M y contingencia del 8 % COP 110,8 M |
| Desembolso del año 0 | **COP 1.502,8 millones**, que incluyen 5 días de parada (COP 7,3 M) |
| Costos anuales de operación adicionales | **COP 135,8 millones/año**: quinto operario COP 33,6 M, turno del domingo COP 12,1 M, mantenimiento COP 24,8 M, plan de servicio Cremia COP 36,0 M, mantenimiento de Studio 5000 COP 8,2 M, conectividad COP 4,0 M, horas extra COP 5,0 M y laboratorio externo COP 12,0 M |
| Beneficio operativo anual a plena producción (antes de impuestos) | **COP 711,1 millones/año**: COP 846,9 millones/año de margen de contribución adicional para 6.505 uds conformes/día, menos COP 135,8 M/año de costos de operación |
| Indicadores después de impuestos | VPN al 15 % = **COP 189,4 millones**; TIR = **18,9 %**; recuperación = **3,9 años**; relación beneficio-costo = **1,13** |
| Equilibrio | Volumen de equilibrio global = **91,5 %** del plan; vasos de equilibrio (con las bolsas al 100 %) = **87,0 %** del plan |

Por eso la oferta exige **cartas de intención por al menos el 90 % del volumen de vasos**. En ese escenario el proyecto mantiene un VPN positivo de COP 43,7 millones (TIR 15,9 %).

### 3.1 ¿Qué pasaría si R-501 se comprara desde el principio?

Los equipos de la celda R-501 tienen un costo de referencia de **COP 180,0 millones**: el robot ABB IRB 460, la herramienta de vacío multifunción, los transportadores de indexado, el alimentador de estibas y el vallado de seguridad. Con la misma estructura de costos del proyecto:

$$\Delta\text{CAPEX}_{\text{mínimo}} = 180,0 + \underbrace{0,08 \times 180,0}_{\text{Montaje } (14,4)} + \underbrace{0,08 \times (180,0 + 14,4)}_{\text{Contingencia } (15,6)} = \mathbf{COP\ 210,0\ millones}$$

- **Inversión.** Pasa de COP 1.495,5 millones a **COP 1.705,4 millones**. Si se descuenta la mesa acumuladora MA-501 (COP 6,0 M más su montaje y contingencia), queda en COP 1.698,4 millones.
- **Costos de operación.** Suben COP 5,4 millones/año (3 % de mantenimiento preventivo sobre COP 180 M) y llegan a **COP 141,2 millones/año**.
- **Lo que no está incluido.** Faltaría aún la ingeniería adicional de programación en sitio (RAPID, seguridad PL d, SAT) y las adecuaciones neumáticas o de piso.

**R-501 no ahorra nómina: COP 0/año.** El operador de empaque y cuarto frío (turno de 10:30 a 17:30) sigue siendo necesario. Arma las cajas de cartón, revisa por muestreo el sellado de las bolsas en HMI-02, maneja el inventario y las estibas dentro de CF-501 y atiende los despachos. Hoy el empaque ocupa solo el 54 % de su turno.

Así queda el flujo de caja calculado con `herramientas/modelo.py` en cada escenario (después de impuestos, tasa del 15 %):

| Escenario | Inversión total (M COP) | Costos de operación (M COP/año) | VPN al 15 % (M COP) | TIR | Recuperación | Equilibrio global (VPN = 0) | Equilibrio de vasos (bolsas al 100 %) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Caso base vigente (sin R-501)** | **1.495,5** | **135,8** | **+189,4** | **18,9 %** | **3,9 años** | **91,5 %** | **87,0 %** |
| Caso base en el umbral de las cartas de intención (90 % de los vasos) | 1.495,5 | 135,8 | +43,7 | 15,9 % | 4,1 años | — | — |
| Con R-501 (+210,0 M, sin ingeniería extra, con valor residual del 50 %) | 1.705,4 | 141,2 | +44,5 | 15,8 % | 4,1 años | 98,0 % | 96,9 % |
| Con R-501 en el umbral contractual (90 % de los vasos) | 1.705,4 | 141,2 | **−101,2** | 13,1 % | > 5 años | — | — |
| Con R-501 más integración en sitio (+35 M de base, +40,8 M con montaje y contingencia) | 1.746,2 | 141,2 | +16,3 | 15,3 % | 4,2 años | 99,3 % | 98,9 % |
| Con R-501 y la inversión +10 % | 1.875,9 | 141,2 | **−66,3** | 13,9 % | > 5 años | > 100 % | > 100 % |
| Con R-501 sin valor residual en libros | 1.705,4 | 141,2 | **−328,8** | 7,8 % | > 5 años | > 100 % | > 100 % |

**Qué nos dice la tabla.**

- **R-501 resta valor.** Tomamos el caso más favorable: COP 0 de ingeniería robótica adicional, COP 0 de adecuación de aire comprimido y piso, y el 50 % del valor en libros recuperado en el año 5. Aun así, la celda le quita **COP 144,9 millones** al VPN. El equilibrio global sube al 98,0 % del plan (96,9 % en vasos), y solo queda un margen del 2,0 % antes del tope físico de 2 lotes/día (600 lotes/año).
- **Con el respaldo de las cartas de intención, el proyecto deja de ser viable.** Si se vende el 90 % de los vasos, el proyecto base crea COP 43,7 millones de valor. Con R-501, el VPN es de **−COP 101,2 millones** (TIR 13,1 %, por debajo del 15 %).
- **Cualquier desviación lleva el equilibrio por encima de la capacidad instalada.** Puede ser la integración, los consumibles de vacío, el mantenimiento especializado de ABB, un sobrecosto del 10 % (VPN = −COP 66,3 millones) o evaluar sin valor residual (VPN = −COP 328,8 millones). En todos esos casos el VPN queda negativo y el punto de equilibrio pasa del 100 % de la capacidad máxima de dos lotes diarios.

---

## 4. Diseño completo y ubicación prevista para la etapa posterior

Diferir la compra no es omitir el diseño. Si la celda se diseña hoy, mañana no habrá que rehacer la planta para que quepa.

### 4.1 Ubicación en la planta (U8)

- R-501 va en la unidad U8, justo **al final de la banda transportadora CV-501**, antes de la entrada al cuarto frío CF-501. Hoy ese espacio lo ocupa de forma transitoria el puesto manual de la mesa acumuladora MA-501.
- En el proyecto, el paquete 1.3.5 (*Distribución en planta*, 50 h) reserva una huella libre de unos **3,8 m × 3,4 m**. La altura libre es de 3,2 m o más, para que el brazo llegue a su máxima extensión vertical sobre una estiba de 1,6 m.
- Se mantiene un pasillo de circulación alrededor y un acceso directo con estibador manual hasta la puerta de CF-501.

```mermaid
flowchart LR
    U6["U6 Bolsas<br/>EMP-401 · CD-401 · CK-401 · CV-401"] -->|YB-200| CV501["CV-501<br/>Banda colectora"]
    U7["U7 Vasos<br/>LL-402 · CD-402 · CK-402 · CV-402"] -->|YV-150 / YV-300| CV501
    CV501 -->|"Proyecto actual"| MA501["MA-501 + 1 Operario<br/>(espacio reservado para R-501)"]
    CV501 -.->|"Etapa posterior"| CELDA["Celda R-501 · ABB IRB 460<br/>Vallado PL d + Cortinas de luz + ZS-501"]
    MA501 --> CF501["CF-501<br/>Cuarto frío a 4 °C"]
    CELDA -.-> CF501
```

### 4.2 La celda y su herramienta de fin de brazo (EOAT)

**Robot.** Es un robot industrial de paletizado de 4 ejes, el ABB IRB 460:

- carga útil nominal de hasta 110 kg, alcance horizontal de 2,40 m y repetibilidad de 0,2 mm;
- protección industrial apta para una zona de empaque lácteo;
- 4 ejes: 3 grados de libertad de posición y 1 rotación vertical de muñeca. Para encajonar y paletizar es la configuración más común, porque es rígida, ocupa poco espacio y cuesta menos que un robot antropomórfico de 6 ejes.

**Capacidad frente a la demanda.** El robot hace 10 ciclos/min (un ciclo completo de *pick-and-place* en 6,0 s o menos) y puede manejar capas parciales o cajas y canastas sueltas. Le sobra capacidad:

- más de 5 veces el pico actual de YV-150 (1,55 cajas/min efectivas; 1,88 cajas/min nominales);
- 40 veces la cadencia de YB-200 (0,25 canastas/min).

**Herramienta de fin de brazo (EOAT).** Es un cabezal de vacío higiénico de aluminio anodizado o acero inoxidable. Lleva ventosas de silicona grado alimentario, libres de BPA y aptas para contacto indirecto con alimentos. Un circuito doble de vacío regulado maneja los tres formatos sin cambiar la herramienta a mano:

1. **Canastas plásticas de 120 bolsas (YB-200).** Se toman con un agarre mecánico-neumático auxiliar o con una placa que sujeta la canasta por sus asas. Una canasta llena pesa ~26,8 kg y se apila en columnas estables.
2. **Cajas de 24 vasos (YV-150, patrón A de estiba).** Se toman con ventosas de fuelle de gran caudal para cartón corrugado. Cada caja cerrada pesa ~4,0 kg. Según la configuración del encajonador previo, la toma puede ser por caja o por camada.
3. **Cajas de 20 vasos (YV-300, patrón B de estiba).** Se usa el mismo cabezal, activando zonas de vacío distintas con una electroválvula. Cada caja pesa ~6,2 kg.

**Periféricos.**

- Transportador de indexado con tope neumático y sensor ZS-501.
- Puesto de formación de estibas (estiba estándar de 1,00 m × 1,20 m) con guías de centrado.
- Rodillos de salida por gravedad hacia CF-501.

**Efecto de la altitud (Guasca, 2.600 msnm, ~74 kPa).** La presión atmosférica es un 27 % menor que a nivel del mar, y el vacío máximo que se puede lograr baja en la misma proporción: en la práctica, ~50–55 kPa frente a ~70–75 kPa a nivel del mar. Para compensarlo, la especificación del paquete 1.3.4 aumenta en +35 % el área efectiva de las ventosas y el caudal de los eyectores o de la bomba de vacío. Así se garantiza un factor de seguridad de agarre de 2,5 o más a 2.600 msnm.

### 4.3 Integración OT: red EtherNet/IP y señales en el PLC-01

La arquitectura de control ([Equipos_Sensores_Actuadores_Variables_Comunicaciones.md](Equipos_Sensores_Actuadores_Variables_Comunicaciones.md) y [2_Arquitectura_ISA95.md](2_Arquitectura_ISA95.md)) ya incluye las reservas de R-501 en el diseño completo:

| Recurso de control | Diseño completo | Conectado en el proyecto | Reservado para R-501 | Para qué sirve |
| :--- | :--- | :--- | :--- | :--- |
| Nodos EtherNet/IP | 20 nodos | 19 nodos | **1 nodo (el #20)** | Conecta el controlador ABB (adaptador EtherNet/IP) al conmutador administrable Stratix 5700. Este está en la red de control, en anillo DLR con el PLC-01 (CompactLogix 5380) |
| Entradas digitales (DI) del PLC-01 | 23 DI (68 señales en total; 83 con el 20 % de reserva) | 20 DI (65 señales en total) | **3 DI** | 1) ZS-501: canasta o caja en posición; 2) puerta del vallado abierta; 3) paro de emergencia de la celda |
| Integración ISA-88 / ISA-95 | Unidad U8 (PU6) | Encanastado manual y registro en HMI-02 | Módulo de equipo R-501 | Recibe de la receta de control el patrón de estiba (canastas, patrón A o patrón B) y reporta al MES las estibas completadas, las fallas y el OEE de la celda |

### 4.4 Seguridad (ISO 10218-1/-2 e ISO 13849-1)

La celda se diseña como celda cerrada de robot industrial, según ISO 10218-1, ISO 10218-2 e ISO 13849-1. No se diseña como celda colaborativa abierta, por dos razones: las canastas pesan ~27 kg y el empaque lácteo es un ambiente húmedo.

- **Nivel de desempeño requerido: PL d.** Es la categoría 3 de ISO 13849-1, con arquitectura redundante de doble canal. Aplica a todas las funciones de seguridad: parada de emergencia, enclavamiento de puertas y detección de acceso por cortinas de luz.
- **Vallado perimetral.** Es rígido, de acero inoxidable AISI 304/316, con paneles de policarbonato transparente resistentes a los productos de limpieza. No tiene puntos de atrapamiento ni deja alcanzar el interior por encima o por debajo (distancias de seguridad según ISO 13857).
- **Puerta de acceso.** Tiene un interruptor de seguridad codificado con bloqueo mecánico, cableado como DI al PLC-01 y al circuito de seguridad del robot. La puerta no abre hasta confirmar velocidad cero. Si se abre, el robot ejecuta una parada segura (STO / SS1).
- **Cortinas de luz con *muting*.** Hay una en la entrada de cajas y canastas desde CV-501 y otra en la salida de estibas completas hacia CF-501. Los sensores de *muting* cruzado dejan pasar solo la carga y disparan la parada segura si entra una mano o una persona.

### 4.5 Simulación, análisis de riesgos y trazabilidad en la EDT

La ingeniería de la celda está en dos paquetes de la EDT del proyecto ([4_EDT_Proyecto_TDI_Yogur.md](../3-planeacion-y-evaluacion-del-proyecto/EDTs/Proyecto/4_EDT_Proyecto_TDI_Yogur.md)):

- **Paquete 1.3.4: Estación de encanastado y análisis de riesgos** (semanas 3–9, 60 h, a cargo de Ana María Orozco). Entrega:
  - el diseño detallado de la estación U8, con la operación actual con MA-501 y la reserva de espacio y servicios para R-501;
  - la distribución de los resguardos;
  - las hojas de datos de las interfaces;
  - la matriz de riesgos según ISO 12100 e ISO 10218-2.
- **Paquete 1.7.2: Simulación del envasado y el encanastado** (semanas 9–16, 60 h, a cargo de Ana María Orozco). Incluye dos modelos:
  1. **Simulación de eventos discretos en Tecnomatix Plant Simulation.** Revisa cómo interactúan EMP-401, LL-402, CK-401/402, la mesa acumuladora MA-501 (2 min) y el operario de empaque con los tres formatos. Muestra que con 2 lotes/día no hay bloqueos ni colas.
  2. **Simulación cinemática 3D en ABB RobotStudio.** Valida el montaje previsto de R-501. Comprueba que el IRB 460 (2,40 m de alcance) llega a todas las esquinas de la estiba sin singularidades ni choques con el vallado o con la banda CV-501. También mide los tiempos de ciclo por capa (6 s/ciclo o menos, 10 ciclos/min) y valida las rutinas RAPID de los tres patrones: canastas de YB-200, patrón A de YV-150 y patrón B de YV-300.

### 4.6 Cuándo comprar la celda

R-501 se compra e instala solo cuando la plataforma Cremia MES/ERP muestre que la planta cumple al menos uno de estos dos criterios:

1. **La planta pasa a 3–4 lotes/día o más** (1.650–2.200 L/día de leche o más). Para eso primero hace falta un segundo tanque de proceso en paralelo con T-301, o una pasteurización continua HTST. El empaque subiría a más de 10.000–13.000 unidades/día y U8 necesitaría más de un turno continuo (más de 450 min/día).
2. **Se abre un segundo turno completo o se juntan productos en el final de línea.** Por ejemplo, otra línea de la planta (queso campesino o kumis) comparte el final de línea. La cadencia combinada supera 3,5–4,0 cajas/min (más de 210 cajas/h), o la carga de estibado manual supera lo que un operario puede hacer en su turno sin riesgo ergonómico.

---

## Referencias

**Documentación del repositorio Cremia Automations (versión vigente, noviembre de 2026):**

- [`Equipos_Sensores_Actuadores_Variables_Comunicaciones.md`](Equipos_Sensores_Actuadores_Variables_Comunicaciones.md)
- [`Modelo_ISA88_Linea_Yogur.md`](Modelo_ISA88_Linea_Yogur.md)
- [`Recetas_y_Lotes_ISA88.md`](Recetas_y_Lotes_ISA88.md)
- [`2_Arquitectura_ISA95.md`](2_Arquitectura_ISA95.md)
- [`VSM del estado propuesto e indicadores - Línea de yogur.md`](../2-gestion-y-evaluacion-de-la-produccion/VSM%20del%20estado%20propuesto%20e%20indicadores%20-%20L%C3%ADnea%20de%20yogur.md)
- [`Propuesta_Economica_y_Comercial.md`](../3-planeacion-y-evaluacion-del-proyecto/Propuesta_Economica_y_Comercial.md)
- [`Cronograma_Proyecto_TDI_Yogur.md`](../3-planeacion-y-evaluacion-del-proyecto/Cronograma_Proyecto_TDI_Yogur.md)
- [`4_EDT_Proyecto_TDI_Yogur.md`](../3-planeacion-y-evaluacion-del-proyecto/EDTs/Proyecto/4_EDT_Proyecto_TDI_Yogur.md)
- [`herramientas/resultados.md`](../herramientas/resultados.md) y [`herramientas/modelo.py`](../herramientas/modelo.py)

**Normas técnicas y sanitarias:**

- ISO 10218-1:2011 / ISO 10218-2:2011. *Robots and robotic devices — Safety requirements for industrial robots*.
- ISO 13849-1:2015. *Safety of machinery — Safety-related parts of control systems*.
- ISO/TS 15066:2016. *Robots and robotic devices — Collaborative robots*.
- ISO 12100:2010 / ISO 13857. *Safety of machinery — Risk assessment and safety distances*.
- ANSI/ISA-88.00.01 / ANSI/ISA-95.00.01 / ANSI/ISA-18.2.
- Decreto 616 de 2006 y Resolución 2674 de 2013 (Ministerio de Salud y Protección Social, Colombia).
