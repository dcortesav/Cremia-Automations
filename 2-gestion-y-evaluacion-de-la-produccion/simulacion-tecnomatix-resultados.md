# Simulación en Tecnomatix Plant Simulation · Cremia Automations

Este documento describe el **diseño, implementación, validación y análisis de sensibilidad de los modelos de simulación de eventos discretos (DES)** para la línea de producción de yogur de la planta *La Hacienda* (Cremia Automations, APM 2026-2).

Los modelos se implementan en **Siemens Tecnomatix Plant Simulation 2606 (`2606.0008`)** en vista **2D de eventos discretos**, representando tanto el **estado actual** (1 lote/día) como el **estado propuesto** (2 lotes/día con mezcla multiproducto). El objetivo técnico es validar dinámicamente los mapas de flujo de valor (VSM), cuantificar la eliminación del cuello de botella y verificar los indicadores exigidos de producción (**Throughput**, **OEE**, **Takt Time**, **MLT** y capacidad libre de conflictos).

> **Resumen ejecutivo.** Los dos modelos reproducen los VSM del Módulo 2 con desviaciones menores al **2 %**. Al eliminar el enfriamiento natural nocturno dentro de `T-301` para el primer lote y habilitar la operación de 2 lotes/día, el *throughput* conforme aumenta **+124 %** (de 2.905 a **6.502 uds/día**), el **OEE** de `EMP-401` sube de **66,2 % a 81,0 %** (+14,8 pp), el producto no conforme cae **−68 %** (de 4,83 % a **1,55 %**) y el **MLT** promedio desciende de **27,05 h a 19,4 h** (−28 %), sin ningún conflicto de recursos en `CIP-901` ni `T-302` incluso bajo incubación máxima de **300 min**.

---

## 1. Arquitectura e Implementación en Plant Simulation

### 1.1 Herramientas y Objetos Nativos Utilizados

Ambos modelos se construyen con objetos nativos ligeros de la biblioteca estándar de Plant Simulation (pestañas `MaterialFlow`, `Resources`, `InformationFlow` y `Tools`), priorizando claridad en la traza de eventos y reproducibilidad estadística:

| Objeto / Herramienta | Categoría | Responsabilidad en los modelos |
| :--- | :--- | :--- |
| **`Source`** | `MaterialFlow` | Generación programada de lotes de leche cruda (`550 L/lote`) según hora de llegada y ciclo semanal |
| **`Station`** | `MaterialFlow` | Estaciones de recepción (`LAB-101`), preparación térmica e incubación (`T-301`), transferencia (`E-301`), envasado (`EMP-401`) y empaque (`CV-501`) |
| **`Buffer`** | `MaterialFlow` | Almacenamiento intermedio de leche (`TK-101`, `TK-102` a 4 °C), tanque pulmón (`T-302`, 650 L) y mesa de acumulación (`MA-501`) |
| **`Drain`** | `MaterialFlow` | Sumidero de producto terminado en cuarto frío (`CF-501` a 4 °C) y salida de producto no conforme (PNC) |
| **`ShiftCalendar`** | `Resources` | Calendarios escalonados de los operarios (lunes a sábado) y régimen automático nocturno |
| **`WorkerPool` y `Broker`** | `Resources` | Asignación y mediación de mano de obra por rol (`R`, `P`, `E`, `K`, `S`) hacia las estaciones atendidas |
| **`Method` (`SimTalk 2.0`)** | `InformationFlow` | Control del mix semanal de 10 lotes, exclusión mutua del circuito `CIP-901`, validación de compuerta `C6`, liberación de `T-301` y cálculo de KPIs |
| **`EventController`** | Control de corrida | Motor de eventos discretos configurado para horizontes de **5 días** de operación continua |
| **`ExperimentManager`** | `Tools` | Diseño de experimentos y evaluación estadística con múltiples réplicas e intervalos de confianza del **95 %** |

### 1.2 Flujo Físico Modelado

El enrutamiento en Plant Simulation sigue estrictamente la secuencia física definida para la línea:

```text
Recepción (TK-101 / TK-102) → T-301 → P-301 → F-301 → E-301 → T-302 → EMP-401 → MA-501 → CV-501 → CF-501
```

- **Área de proceso (`U4`):** tanque de proceso `T-301` (600 L), bomba sanitaria de lóbulos `P-301`, filtro `F-301`, intercambiador de placas `E-301` y tanque pulmón `T-302` (650 L).
- **Área de envasado y cuarto frío:** estación discreta `EMP-401` (agrupa la máquina vertical de bolsas y la llenadora-selladora de vasos con sus respectivas velocidades nominales), mesa acumuladora `MA-501`, estación manual de encanastado/encajonado `CV-501` y cuarto frío `CF-501` a 4 °C.
- **Alcance de paletizado:** el robot paletizador `R-501` queda **diferido a una etapa posterior** y no interviene como recurso activo en los modelos base.

### 1.3 Calendarios y Turnos de Operarios (`ShiftCalendar`)

En el **Modelo 1 (Estado Actual)** operan **4 operarios** en un único turno base de **8 h (480 min)** con inicio a las **7:30 a. m.**.

En el **Modelo 2 (Estado Propuesto)** operan **5 operarios** de lunes a sábado en turnos escalonados de **7 h**, más operación nocturna automática (`A`) supervisada por PLC y un turno corto dominical (2 operarios × 3,5 h de 7:00 a 10:30 para el lote 2 del sábado):

| Rol | Código | Turno (lun–sáb) | Responsabilidad principal en la simulación |
| :--- | :---: | :---: | :--- |
| Recepción y laboratorio | **`R`** | `07:00 – 14:00` | Muestreo de acidez en `LAB-101`, recepción de las 28 cantinas (`TK-101` / `TK-102`) y carga inicial |
| Preparación | **`P`** | `07:00 – 14:00` | Transferencia matutina del lote 2 anterior, `CIP` matutino de `T-301` y tratamiento térmico del lote 1 |
| Envasado | **`E`** | `10:30 – 17:30` | Operación de `EMP-401` (lote 2 anterior desde las 10:30 y lote 1 en la tarde) y `CIP` de `T-302` |
| Empaque y cuarto frío | **`K`** | `10:30 – 17:30` | Encanastado/encajonado en `MA-501` / `CV-501` y traslado a `CF-501` en paralelo al envasado |
| Segundo lote | **`S`** | `12:00 – 19:00` | Cierre del lote 1 (`14:35–15:05`), `CIP` vespertino de `T-301`, preparación e inoculación del lote 2 |
| Automático PLC | **`A`** | Nocturno | Incubación del lote 1, incubación nocturna del lote 2, ruptura automática y enfriamiento en chaqueta (`CH-901`, `TV-304`) |

### 1.4 Reglas Operativas Críticas Implementadas en `SimTalk 2.0`

El Modelo 2 implementa tres restricciones operativas derivadas de `herramientas/parametros.yaml` y `herramientas/programa.py`:

1. **Liberación exacta de `T-301` a las `07:25` y `15:05`:** entre `07:00` y `07:25`, mientras `R` toma la muestra de acidez (`07:00–07:05`), el lote 2 del día anterior se transfiere por `E-301` hacia `T-302` (`25 min`). Así, `T-301` queda libre a las **`07:25`**, ejecuta `CIP` (`07:25–08:05`, `40 min`), procesa el lote 1 y vuelve a liberarse a las **`15:05`** tras transferir por `E-301`. La leche fresca del lote 1 recibida en `TK-101` (`07:05–07:25`) espera ~40 min mientras concluye el `CIP` matutino.
2. **Exclusión mutua en `CIP-901`:** la estación de limpieza compartida atiende **un solo circuito a la vez** (`40 min` de `CIP` completo o `15 min` de enjuague entre lotes de la misma referencia), impidiendo el lavado simultáneo de `T-301` y `T-302` / envasado.
3. **Compuerta de calidad `C6` en `T-302`:** el lote 2 anterior permanece retenido en `T-302` a **`12–15 °C`** (máximo **6 h**) y solo se libera a `EMP-401` a partir de las `10:30` tras confirmar acidez en el rango **`80–90 °Th`** en `LAB-101`.

---

## 2. Modelo 1 · Estado Actual (1 lote/día)

### 2.1 Configuración de Entrada y Operación Base

El modelo reproduce una corrida de **5 días** (5 lotes de **550 L** de leche, referencia única `YB-200` en bolsa de 200 ml, ~610 L de yogur tras adiciones):

- **Llegada y paralelo inicial:** 1 lote/día a las `07:30`. Recepción (`48,07 min`, 2 op.) y alistamiento manual de insumos (`10,21 min`, 1 op.) corren en paralelo.
- **Proceso en `T-301`:** tratamiento térmico (`117,55 min`, 1 op.) + incubación fija (`240,00 min`, 0 op.) + espera por enfriamiento natural nocturno hasta el día siguiente (**≈ 1.024 min / 17,1 h**), seguida de acondicionamiento (`33,64 min`, 1 op.) y paso por `T-302` (650 L).
- **Empaque y traslado (`EMP-401` → `CF-501`):** `148,93 min` (2 op.) para **3.052 bolsas llenadas/lote** (velocidad nominal `30 bolsas/min`, paradas supuestas de `15,0 min/lote` por desajuste de corte, velocidad efectiva `20,5 bolsas/min`), más `2,92 min` de traslado manual a `CF-501` en canastas de 120 bolsas.

### 2.2 Validación contra VSM Actual y Diagnóstico del Cuello de Botella

| Indicador (corrida de 5 días) | Simulado | VSM Actual | Diferencia | Lectura operativa |
| :--- | ---: | ---: | ---: | :--- |
| **Bolsas conformes por día** | **2.905** | 2.898 | +0,24 % | Consistente dentro de variación estocástica |
| **Bolsas llenadas por lote** | **3.052** | 3.052 | 0,00 % | Balance másico exacto (`630,5 kg` producto) |
| **MLT promedio** | **27,05 h** | 27,1 h | −0,18 % | `1.622,7 min` simulados vs. `≈ 1.625 min` VSM |
| **Takt Time** | **9,9 s** | 9,9 s | 0,00 % | `480 min × 60 / 2.898` |
| **Tc efectivo del empaque** | **2,88 s** | 2,9 s | −0,7 % | Muy inferior al Takt (capacidad ociosa) |
| **OEE de `EMP-401`** | **66,2 %** | ≈ 65 % | +1,8 % | `91,6 % × 76,0 % × 95,2 %` |

**Diagnóstico del cuello de botella (`T-301`):** en las estadísticas de utilización del Modelo 1, el tanque `T-301` permanece ocupado el **99 %** del tiempo simulado y **bloqueado el 59,86 %** de ese tiempo porque el yogur se enfría de forma natural durante toda la noche. Esta retención inmoviliza la línea e impide procesar un segundo lote diario.

> *[Espacio reservado · Captura 01]* — Layout 2D completo del Modelo 1 (`modelo1-estado-actual.spp`) al finalizar la corrida de 5 días en `EventController` · Archivo destino: `simulacion-tecnomatix/imagenes/01-modelo1-layout-2d-estado-actual.png`

> *[Espacio reservado · Captura 02]* — Estadísticas de utilización (`Working / Waiting / Blocked`) de `T-301` y `EMP-401` evidenciando el 99 % de ocupación y 59,86 % de bloqueo nocturno en `T-301` · Archivo destino: `simulacion-tecnomatix/imagenes/02-modelo1-cuello-botella-t301.png`

---

## 3. Modelo 2 · Estado Propuesto (2 lotes/día)

### 3.1 Mezcla Semanal y Especificaciones por Referencia

El Modelo 2 simula **5 días consecutivos (10 lotes)** a razón de **2 lotes/día** (`1.100 L leche/día`, 28 cantinas) con el ciclo semanal **`5 YB-200 / 3 YV-150 / 2 YV-300`**:

- **Día 1:** `YB-200`, `YB-200` · **Día 2:** `YV-150`, `YB-200` · **Día 3:** `YB-200`, `YV-300` · **Día 4:** `YV-150`, `YB-200` · **Día 5:** `YV-300`, `YV-150`.

| Referencia | Presentación | Llenadas / lote | Conformes / lote (1,5 % NC) | Vel. nominal | Tiempo envasado (`EMP-401`) | Empaque secundario (`CV-501`) |
| :--- | :--- | ---: | ---: | :---: | :---: | :--- |
| **`YB-200`** | Bolsa 200 ml | 3.079 | 3.033 | 30 u/min | `124 min` (`2,4 s/ud` ef.) | Canastas de 120 bolsas |
| **`YV-150`** | Vaso 150 ml (mora) | 4.369 | 4.303 | 45 u/min | `117 min` (`1,6 s/ud` ef.) | Cajas de 24 vasos (`1,55 cajas/min`) |
| **`YV-300`** | Vaso 300 ml (melocotón) | 2.260 | 2.226 | 35 u/min | `78 min` (`2,1 s/ud` ef.) | Cajas de 20 vasos |

En los 5 días del ciclo completo de 10 lotes se llenan exactamente **`33.022` unidades** (`5×3.079 + 3×4.369 + 2×2.260`).

### 3.2 Lógica Diaria de Proceso y Validación contra VSM Propuesto

1. **Mañana (`07:00–10:30+`):** el lote 2 del día anterior se muestrea (`5 min`, `LAB-101`, `R`) mientras se transfiere por `E-301` hacia `T-302` (`25 min`, `P`). La leche fresca del día llega en paralelo (`19,6 min` L1 a `TK-101`; `19,6 min` L2 a `TK-102` a 4 °C). El lote 2 anterior espera en `T-302` (`12–15 °C`, compuerta `C6` `80–90 °Th`) hasta iniciar su envasado a las `10:30` (`E`, `K`), seguido de `40 min` de `CIP` (`T-302` y línea).
2. **Lote 1 en `T-301` (`07:25–15:05`):** `CIP` `40 min`, carga `12 min`, precalentamiento/dosificación `12 min`, homogeneización y pasteurización `95 min` (`26 + 45 + 17 + 7`), enfriamiento a 43 °C `25 min`, inoculación `5 min`, incubación `240 min`, ruptura/saborizado `5 min` (acidez en paralelo `5 min`) y transferencia por `E-301` `25 min`. Su envasado inicia a las `15:05` (`E`, `K`) y cierra con `40 min` de `CIP` de fin de día.
3. **Lote 2 en `T-301` (`15:05–07:00` día sig.):** `CIP` `40 min`, carga desde `TK-102` `12 min`, precalentamiento desde 4 °C `18 min`, homogeneización/pasteurización `95 min`, enfriamiento `25 min`, inoculación `5 min`, incubación nocturna automática `240 min`, ruptura automática `5 min` y enfriamiento por chaqueta (`CH-901`, `TV-304`) manteniendo `12–15 °C` hasta las `07:00`.

| Indicador (corrida de 5 días · 10 lotes) | Simulado | VSM Propuesto | Diferencia |
| :--- | ---: | ---: | ---: |
| **Unidades conformes por día** | **6.502** (`32.511` en 5 días) | 6.505 | −0,04 % |
| **Unidades llenadas en total** | **33.022** | 33.022 | 0,00 % |
| **OEE de `EMP-401`** | **81,0 %** (`91,4 × 90,0 × 98,5`) | 82,0 % (meta) | −1,2 % |
| **Ocupación del envasado** | **227 min/día (54 %)** | ~225 min/día (54 %) | +0,9 % |
| **Takt Time del envasado** | **3,9 s** | 3,9 s | 0,00 % |
| **MLT promedio** | **19,4 h** (L1: 9,9 h · L2: 28,9 h) | 19,6 h (L1: 10,1 h · L2: 29,2 h) | −1,0 % |
| **Productividad** | **1.300 uds/op·día** | 1.301 uds/op·día | −0,08 % |
| **Conflictos de recursos (`CIP-901` / `T-302`)** | **0** | — | Validado |

> *[Espacio reservado · Captura 03]* — Layout 2D del Modelo 2 (`modelo2-estado-propuesto.spp`) al finalizar la corrida de 5 días (10 lotes) con contadores de producción y `EventController` · Archivo destino: `simulacion-tecnomatix/imagenes/03-modelo2-layout-2d-estado-propuesto.png`

> *[Espacio reservado · Captura 04]* — Configuración de `ShiftCalendar` (5 operarios), tabla del mix semanal y `Method` (`SimTalk 2.0`) de control de `CIP-901` y compuerta `C6` · Archivo destino: `simulacion-tecnomatix/imagenes/04-modelo2-turnos-y-logica-simtalk.png`

---

## 4. Comparativa de Indicadores (KPIs)

La siguiente tabla consolida los indicadores exigidos por la rúbrica del Módulo 2 comparando ambos escenarios simulados en Plant Simulation 2606:

| Indicador | Estado Actual (simulado) | Estado Propuesto (simulado) | Cambio |
| :--- | :--- | :--- | :---: |
| **Escala y mezcla** | 1 lote/día (`YB-200`) | 2 lotes/día (`5 YB-200`, `3 YV-150`, `2 YV-300` en 5 días) | **+100 % leche** |
| **Throughput conforme** | 2.905 bolsas conformes/día | **6.502 uds conformes/día** (`32.511` en 5 días) | **+124 %** |
| **OEE de `EMP-401` (`A × P × Q`)** | 66,2 % (`91,6 % × 76,0 % × 95,2 %`) | **81,0 %** (`91,4 % × 90,0 % × 98,5 %`; meta 82 %) | **+14,8 pp** |
| **Producto no conforme (PNC)** | 4,83 % | **1,55 %** (meta ≤ 1,5 %) | **−68 %** |
| **Tiempo de entrega (MLT) promedio** | 27,05 h (`1.622,7 min`) | **19,4 h** (Lote 1: `9,9 h`; Lote 2: `28,9 h`) | **−28 %** |
| **Takt Time del envasado** | 9,9 s / bolsa conforme | **3,9 s / unidad conforme** (`EMP-401` al 54 %) | **−61 %** |
| **Productividad de mano de obra** | 726 uds / op·día (4 op.) | **1.300 uds / op·día** (5 op.) | **+79 %** |
| **Cuello de botella** | `T-301` bloqueado 59,86 % por enfriamiento nocturno | `T-301` ocupado 24 h con 2 lotes; envasado al 54 % | **Capacidad ×2** |
| **Conflictos `CIP-901` / `T-302`** | No aplica | **0**, incluso con incubación de 300 min | **Validado** |

**Lectura de capacidad.** Mientras el tiempo estándar por lote de `YB-200` baja a **≈ 563 min** (−6 % frente a `601,32 min`) y el tiempo de ciclo de `EMP-401` (`1,6–2,4 s/ud`) permanece holgadamente por debajo del *Takt Time* (`3,9 s/ud`), la restricción del sistema se traslada a la utilización plena de `T-301` en dos ciclos diarios sin tiempo improductivo diurno.

> *[Espacio reservado · Captura 05]* — Gráfica comparativa de utilización (`Working / Waiting / Blocked`) de `T-301`, `E-301`, `T-302`, `CIP-901` y `EMP-401` en el Modelo 2 demostrando el 54 % de ocupación en envasado y ausencia de bloqueos · Archivo destino: `simulacion-tecnomatix/imagenes/05-modelo2-utilizacion-y-cuello-botella.png`

---

## 5. Análisis de Sensibilidad (`ExperimentManager`)

Para verificar la robustez operativa frente a fermentaciones lentas, se configuró `.Models.Model.ExperimentManager` sobre `modelo2-estado-propuesto.spp` evaluando el parámetro de entrada `root.Param_Incubacion_min` en **2 escenarios** con **3 réplicas por escenario** (6 observaciones totales, intervalo de confianza del **95 %**). Los roles evaluados corresponden a `E` (envasado), `K` (empaque y cuarto frío) y `S` (segundo lote) definidos en `herramientas/programa.py`.

| Escenario | `Param_Incubacion_min` | `Tag_Uds_Conformes` (5 días) | `Tag_Conflictos_Recursos` | `Tag_MaxExtra_EK_min` (tras 17:30) | `Tag_MaxExtra_S_min` (tras 19:00) |
| :--- | :---: | :--- | :---: | :--- | :--- |
| **Exp 1 (base)** | `240 min` | **32.498,7** (`≈ 6.500/día`; DE `13,65`; mín `32.484`, máx `32.511`; IC 95 % `[32.464,8; 32.532,6]`) | **0** | **0 min** | **0 min** |
| **Exp 2 (máximo)** | `300 min` | **32.498,7** (`≈ 6.500/día`; DE `13,65`; mín `32.484`, máx `32.511`; IC 95 % `[32.464,8; 32.532,6]`) | **0** | **45,0 min** (DE `8,98`; rango `39,5–55,4 min`; IC 95 % `[22,7; 67,3] min`) | **19,0 min** (exacto; DE `0`) |

**Conclusión estadística.** Al incrementar la incubación de `240 min` a su límite máximo de **`300 min`**, la producción conforme en 5 días permanece idéntica (`p = 1` en la prueba *t*; diferencia nula respecto a la variabilidad estocástica de paradas en `EMP-401`) y se mantienen **0 conflictos** en `CIP-901` y `T-302`. El desfase de `+60 min` en la incubación del lote 1 se absorbe con tiempos extra acotados en `E`/`K` (media `45,0 min`, máx. `55,4 min`) y `S` (`19,0 min` exactos tras las 19:00), coherentes con el programa determinístico (`programa.py`) y cubiertos dentro de la bolsa presupuestal de horas extra.

> *[Espacio reservado · Captura 06]* — Ventana de configuración y tabla de resultados del `ExperimentManager` en `modelo2-estado-propuesto.spp` (2 experimentos × 3 réplicas) · Archivo destino: `simulacion-tecnomatix/imagenes/06-experiment-manager-configuracion.png`

> *[Espacio reservado · Captura 07]* — Reporte estadístico (`modelo2-estado-propuesto-experiment-manager.htm`) con los gráficos de intervalos de confianza del 95 % para `Tag_Uds_Conformes`, `Tag_MaxExtra_EK_min` y `Tag_MaxExtra_S_min` · Archivo destino: `simulacion-tecnomatix/imagenes/07-experiment-manager-intervalos-confianza.png`

---

## 6. Validación Funcional contra VSM y Parámetros de Diseño

La verificación cruzada de ambos modelos frente a `vsm-estado-actual-e-indicadores.md`, `vsm-estado-propuesto-e-indicadores.md` y `herramientas/parametros.yaml` confirma fidelidad cuantitativa y lógica:

- **Desviación menor al 2 % en todos los KPIs:** las diferencias entre la simulación estocástica y los VSM analíticos se ubican entre **0,00 %** (`bolsas llenadas`, `unidades llenadas`, `Takt Time`) y **+1,8 %** (`OEE` de `EMP-401` en el estado actual por la distribución aleatoria de microparadas y rechazos).
- **Coherencia temporal exacta:** `T-301` libera el lote 2 anterior a las `07:25` (tras transferencia por `E-301` iniciada a las `07:00`), garantizando la ventana de `40 min` de `CIP` (`07:25–08:05`) antes de cargar la leche fresca de `TK-101`.
- **Integridad de restricciones sanitarias y de calidad:** ninguna réplica viola la exclusión mutua del circuito `CIP-901`, la capacidad de `T-302` (`650 L`, máx. `6 h`) ni la liberación condicionada a `12–15 °C` y `80–90 °Th` en la compuerta `C6`.

---

## 7. Limitaciones y Trabajo Futuro

| Limitación actual | Mejora propuesta |
| :--- | :--- |
| Simulación implementada en 2D sin mallas CAD pesadas para agilizar corridas y experimentación | Vincular los tiempos validados con el gemelo mecatrónico 3D en **Siemens NX MCD** para visualización espacial |
| En `EMP-401`, bolsas y vasos comparten una estación discreta parametrizada por velocidad nominal de receta | Desdoblar en dos objetos físicos paralelos independientes (`EMP-401` bolsas y `LL-402` vasos) si se evalúan cambios de formato simultáneos |
| Paletizado robotizado (`R-501`) excluido de la simulación base por diferirse a una etapa posterior | Incorporar el recurso `R-501` (ABB IRB 460) al evaluar escenarios futuros con **3 o más lotes/día** y un segundo tanque `T-301` |
| Horizonte de corrida estándar fijado en 5 días hábiles (`lunes a viernes`) | Extender la corrida a semana completa incluyendo el turno corto dominical de `3,5 h` y mantenimiento programado |

---

## 8. Archivos Entregados

```text
2-gestion-y-evaluacion-de-la-produccion/
├── simulacion-tecnomatix-resultados.md                          # Este documento técnico
└── simulacion-tecnomatix/
    ├── modelo1-estado-actual.spp                                # Modelo 2D Estado Actual (1 lote/día)
    ├── modelo2-estado-propuesto.spp                             # Modelo 2D Estado Propuesto (2 lotes/día)
    ├── modelo2-estado-propuesto-experiment-manager.htm          # Reporte estadístico HTML (IC 95 %)
    └── imagenes/                                                # Carpeta destinada a las capturas PNG (01..07)
```

---

## 9. Comentarios Finales

Los modelos desarrollados en **Siemens Tecnomatix Plant Simulation 2606** demuestran de forma cuantitativa y reproducible que la automatización del enfriamiento en placas (`E-301`), la incorporación del tanque refrigerado de recepción (`TK-102`), el control automático nocturno y el escalonamiento de **5 operarios** eliminan el bloqueo nocturno del cuello de botella (`T-301`), duplican la leche procesada diaria (`550` a `1.100 L/día`) y elevan el **OEE** de envasado hasta `81,0 %`. Asimismo, el análisis estadístico con `ExperimentManager` comprueba que la línea soporta variaciones de fermentación hasta `300 min` con **cero conflictos** de recursos compartidos.

---

## Referencias

- **Siemens Digital Industries Software** — *Tecnomatix Plant Simulation 2606 (v2606.0008): Discrete Event Simulation & SimTalk 2.0 Reference*.
- **VSM del estado actual e indicadores** — [`vsm-estado-actual-e-indicadores.md`](vsm-estado-actual-e-indicadores.md).
- **VSM del estado propuesto e indicadores** — [`vsm-estado-propuesto-e-indicadores.md`](vsm-estado-propuesto-e-indicadores.md).
- **Tiempos y capacidades de la línea de yogur** — [`tiempos-y-capacidades-linea-yogur.md`](tiempos-y-capacidades-linea-yogur.md).
- **Fuente única de parámetros y programa diario** — [`parametros.yaml`](../herramientas/parametros.yaml) · [`programa.py`](../herramientas/programa.py).
- **Grimaldo, G., Moreno, D. y Salamanca, M. (2015)** — *Medición del trabajo de una línea de producción de yogurt – Empresa La Hacienda*. Revista I3+, 2(2), 62–81.
