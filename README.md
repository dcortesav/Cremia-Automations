# Cremia Automations

Proyecto Integrador de Automatización de Procesos de Manufactura (APM) 2026-2S, Universidad Nacional de Colombia.

**Cremia Automations** es la empresa integradora del equipo. El proyecto es la Transformación Digital Industrial de la **línea de yogur** de la planta La Hacienda Productos Alimenticios.

Página web: https://dcortesav.github.io/Cremia-Automations/

Versión vigente: diciembre de 2026.

## El proyecto en cifras

| | Situación actual | Propuesta |
|---|---|---|
| Lotes por día (550 L de leche) | 1 | 2 |
| Operación | Un turno de 8 h, lunes a sábado | Lunes a sábado de 7:00 a 19:00 en turnos de 7 h; turno corto el domingo para envasar el lote del sábado |
| Referencias | Bolsa de 200 ml | Bolsa de 200 ml y vasos de 150 y 300 ml |
| Unidades por lote | 3.052 bolsas llenadas, 2.898 conformes | 3.079 bolsas, 4.369 vasos de 150 ml o 2.260 vasos de 300 ml, con 1,5 % no conforme |
| Unidades conformes por día | 2.898 | 6.505 en promedio |
| Tiempo estándar por lote | 601 min | ≈ 563 min; el tanque queda libre a las 15:05 para el segundo lote |
| Enfriamiento | Natural, toda la noche | Lote 1 en intercambiador de placas; lote 2 con agua helada en la chaqueta, de noche y sin operario |
| Producto no conforme | 5,06 % | 1,5 % o menos |
| Instrumentación conectada | Ninguna | 25 sensores, 22 actuadores, 68 señales de E/S y 20 nodos EtherNet/IP (diseño completo) |
| Robots | Ninguno | Uno de paletizado (R-501), diseñado y comprado en una etapa posterior |
| Control | Válvulas manuales, termómetro y acidómetro | Control secuencial ISA-88 y lazos PID en el PLC, sin control avanzado |
| Gestión de la información | Registros en papel | PLC CompactLogix 5380, SCADA desarrollado en Node-RED en la planta y plataforma Cremia MES/ERP en Huawei Cloud, sin licencias de terceros en la supervisión y la gestión; la planta recibe su propia licencia de Studio 5000 para el programa del PLC |

El estado actual se toma del estudio de tiempos de la planta (Grimaldo, Moreno y Salamanca, 2015).

## Propuesta de valor para los dueños

| Dimensión | Resultado esperado |
|---|---|
| Productividad | De 724 a 1.301 unidades conformes por operario al día (+80 %) |
| Costos | Mano de obra de 155 a 95 COP por unidad conforme (−39 %) y costo real por lote |
| Calidad | Producto no conforme de 5,06 % a 1,5 % o menos, con peso del 100 % |
| Trazabilidad | Registro electrónico de cada lote, desde la cantina hasta la estiba |
| Información y decisiones | Tablero diario con OEE, rendimiento, consumos y paradas, en la nube, disponible aunque falle la planta |
| Eficiencia de la empacadora | OEE estimado de 65 % hoy; meta de 82 % |
| Resultado financiero | Inversión de COP 1.495,5 millones; VPN al 15 % después de impuestos de COP 189,4 millones, TIR de 18,9 % y recuperación en 3,9 años |

La transformación incluye a las personas: no hay despidos, el segundo lote crea un puesto, la capacitación es por rol en el gemelo digital, la gestión del cambio sigue el modelo ADKAR y el proyecto incluye seis semanas de estabilización con producción.

## Plan del proyecto

26 semanas, del 18 de enero al 16 de julio de 2027, con una sola parada de planta de 5 días.

- **Cómo avanza.** La ingeniería conceptual de la oferta se valida en sitio. Los equipos de largo plazo se piden en la semana 4 y llegan, ya nacionalizados, en la semana 18; mientras tanto, Cremia desarrolla el software y lo prueba en el gemelo digital.
- **Cómo se cobra la ingeniería.** Por horas reales (4.780 h, COP 333,7 millones) en dos contratos, a una tarifa que refleja el valor que aporta cada integrante y que cubre la nómina completa del proyecto.
- **Qué queda para después.** La celda robotizada de encanastado queda diseñada para una etapa posterior.
- **Qué recibe la planta.** Una licencia perpetua de Studio 5000 a su nombre, para que La Hacienda pueda abrir, diagnosticar y respaldar el programa del PLC sin depender de Cremia.
- **Condición para firmar.** Cartas de intención de los distribuidores por al menos el 90 % del volumen de vasos, porque la viabilidad depende de esas referencias.

El presupuesto completo, con fórmulas y gráficos, está en [`presupuesto-tdi-yogur.xlsx`](3-planeacion-y-evaluacion-del-proyecto/presupuesto-tdi-yogur.xlsx).

## Estructura del repositorio

| Carpeta | Contenido |
|---|---|
| [`0-estado-del-arte`](0-estado-del-arte) | Estado del arte de las tres líneas y justificación de la línea de yogur; análisis exploratorio de las líneas de queso campesino y kumis |
| [`1-transformacion-digital-industrial`](1-transformacion-digital-industrial) | Parámetros de proceso, recetas y lotes, modelos ISA-88, arquitectura ISA-95, flujo de información OT/IT, equipos e instrumentación, plataforma Cremia MES/ERP con SCADA en Node-RED y justificación de la celda robotizada R-501 |
| [`2-gestion-y-evaluacion-de-la-produccion`](2-gestion-y-evaluacion-de-la-produccion) | Tiempos y capacidades, VSM del estado actual y del propuesto, simulación en Tecnomatix Plant Simulation (modelos `.spp`, KPIs y análisis de sensibilidad) y necesidades de información del MES y del ERP |
| [`3-planeacion-y-evaluacion-del-proyecto`](3-planeacion-y-evaluacion-del-proyecto) | Empresa, EDT del proyecto, [EDT del proceso productivo](3-planeacion-y-evaluacion-del-proyecto/edts/proceso/edt-proceso-yogur.md), cronograma, presupuesto (también en Excel), análisis económico, propuesta de valor y gestión del cambio |
| [`4-celda-robotizada`](4-celda-robotizada) | Celda robotizada ABB RobotStudio (Portátil 2), programa RAPID, diseño de seguridad y flujo Node-RED OPC UA ↔ MQTT |
| [`5-digital-factory-nx`](5-digital-factory-nx) | Gemelo digital en Siemens NX MCD (`AMP2.0.prt`), máquinas funcionales de bolsas y vasos, secuencias, inventario exacto de sensores/actuadores/juntas virtuales y enlace OPC DA |
| [`6-plc-logix-emulate`](6-plc-logix-emulate) | GRAFCET (IEC 60848), traducción paso a paso a Ladder en Studio 5000 Logix Emulate v32.11 (`NX_final.pdf`, 21 rungs), diccionario de tags, mapeo MQTT/OPC DA y validación PLC–NX |
| [`7-scada-y-bonus`](7-scada-y-bonus) | SCADA en Node-RED Dashboard 2.0 (ISA-101, alarmas, recetas, históricos y OEE) y plataforma Cremia MES/ERP desplegada en Huawei Cloud |
| [`herramientas`](herramientas) | Fuente única de cifras (`parametros.yaml`), modelo de producción, programa diario y finanzas, generadores de tablas, gráficos y Excel, y verificador de consistencia |
| [`docs`](docs) | Página web del proyecto |

Cada carpeta de módulo tiene un `README.md` con el índice de sus entregables.

## Reproducibilidad de cifras

Todas las cifras económicas, de capacidad y de programación de la propuesta provienen de una única fuente estructurada ([`herramientas/parametros.yaml`](herramientas/parametros.yaml)), a partir de la cual se calculan y verifican de forma automática las tablas, los gráficos, el presupuesto en Excel y la consistencia cruzada entre documentos y sitio web. El detalle técnico de los scripts y pruebas unitarias está en [`herramientas/README.md`](herramientas/README.md).

## Equipo

| Integrante | Rol | Líder técnico de |
|---|---|---|
| David Santiago Cortés Ávila | Gerente de proyecto | Integración de los módulos |
| Ana María Orozco Reyes | Líder de simulación y mejora | Módulo 2 · Simulación en Tecnomatix y mejora (VSM) |
| Jesús Alberto Rivera Molina | Líder de arquitectura digital | Módulo 0 · Estado del arte |
| David Felipe Cárdenas Cubides | Líder de gestión de producción | Módulo 2 · Gestión y evaluación de la producción |
| Cristian Stiven Hoyos Peralta | Líder financiero y comercial | Módulo 3 · Planeación y evaluación del proyecto |
| José Andrés Zapata Piñeros | Líder de procesos e instrumentación | Módulo 1 · Transformación Digital Industrial |

## Fechas

| Hito | Fecha |
|---|---|
| Entrega intermedia | 12 de octubre de 2026 |
| Sustentaciones | 14 y 16 de octubre de 2026 |
| Visita a Alpina (Sopó) | 27 y 28 de octubre de 2026 |
| Entrega final | 7 de diciembre de 2026 |
