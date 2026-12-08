# Resultados de la simulación en Tecnomatix Plant Simulation

| | |
| :--- | :--- |
| **Proyecto** | Línea de yogur · planta La Hacienda (Cremia Automations, APM 2026-2) |
| **Herramienta** | Siemens Tecnomatix Plant Simulation 2606 (2606.0008): modelos 2D de eventos discretos |

> **En pocas palabras.** Simulamos la línea tal como funciona hoy y como funcionaría con la propuesta. Los dos modelos reproducen los VSM con diferencias menores al 2 %. Con dos lotes al día, la línea produce 124 % más unidades conformes, el OEE de la empacadora sube de 66,2 % a 81,0 % y no hay choques entre la limpieza CIP y el tanque T-302, ni siquiera con la incubación más larga.

## 1. Modelos y evidencias

- Estado actual (1 lote/día): [`modelo1-estado-actual.spp`](simulacion-tecnomatix/modelo1-estado-actual.spp)
- Estado propuesto (2 lotes/día, mezcla de 10 lotes en 5 días): [`modelo2-estado-propuesto.spp`](simulacion-tecnomatix/modelo2-estado-propuesto.spp)
- Reporte de sensibilidad (ExperimentManager): [`modelo2-estado-propuesto-experiment-manager.htm`](simulacion-tecnomatix/modelo2-estado-propuesto-experiment-manager.htm)

---

## 2. Indicadores: estado actual frente a estado propuesto

| Indicador | Estado actual (simulado) | Estado propuesto (simulado) | Cambio |
| :--- | :--- | :--- | :---: |
| Escala y mezcla | 1 lote/día (YB-200) | 2 lotes/día (5 YB-200, 3 YV-150 y 2 YV-300 en 5 días) | **+100 % de leche** |
| Producción conforme (*throughput*) | 2.905 bolsas conformes/día | **6.502 uds conformes/día** (32.511 en 5 días) | **+124 %** |
| OEE de la empacadora EMP-401 | 66,2 % (91,6 × 76 × 95,2) | **81,0 %** (91,4 × 90 × 98,5; meta: 82 %) | **+14,8 pp** |
| Producto no conforme | 4,83 % | **1,55 %** | **−68 %** |
| Tiempo de entrega (MLT) promedio | 27,05 h (1.622,7 min) | **19,4 h** (lote 1: 9,9 h; lote 2: 28,9 h) | **−28 %** |
| Takt del envasado | 9,9 s por bolsa conforme | **3,9 s por unidad conforme** (EMP-401 ocupada el 54 %) | **−61 %** |
| Productividad | 726 uds por operario al día (4 operarios) | **1.300 uds por operario al día** (5 operarios) | **+79 %** |
| Conflictos entre CIP-901 y T-302 | No aplica | **0**, incluso con incubación de 300 min | **Validado** |

---

## 3. ¿Los modelos reproducen los VSM? (corrida de 5 días)

Cada modelo se comparó con su VSM. La tabla muestra el valor simulado, el del VSM y la diferencia.

### Modelo 1 · Estado actual (5 lotes de YB-200)

| Indicador | Simulado | VSM | Diferencia |
| :--- | ---: | ---: | ---: |
| Bolsas conformes por día | 2.905 | 2.898 | +0,24 % |
| Bolsas llenadas por lote | 3.052 | 3.052 | 0,00 % |
| MLT promedio | 27,05 h | 27,1 h | −0,18 % |
| Takt time | 9,9 s | 9,9 s | 0,00 % |
| Tiempo de ciclo efectivo del empaque | 2,88 s | 2,9 s | −0,7 % |
| OEE de EMP-401 | 66,2 % | ≈ 65 % | +1,8 % |

**Cuello de botella: el tanque T-301.** Está ocupado el 99 % del tiempo, y el 59,86 % de ese tiempo está bloqueado porque el producto se enfría de forma natural durante la noche.

### Modelo 2 · Estado propuesto (10 lotes)

**Flujo validado.** El modelo sigue este recorrido:

- proceso: T-301 → P-301 → F-301 → E-301 → T-302;
- envasado: EMP-401 (estación discreta que agrupa bolsas y vasos con sus velocidades nominales) → MA-501 → CV-501 → CF-501 (R-501 queda para una etapa posterior).

Además cumple tres condiciones:

- T-301 queda libre a las 7:25 de la mañana (tras transferir el lote 2 del día anterior por E-301) y a las 15:05 de la tarde (tras el lote 1);
- CIP-901 nunca atiende dos equipos a la vez;
- la compuerta C6 solo deja pasar el producto entre 12–15 °C y 80–90 °Th.

| Indicador | Simulado | VSM | Diferencia |
| :--- | ---: | ---: | ---: |
| Unidades conformes por día | 6.502 | 6.505 | −0,04 % |
| Unidades llenadas en total | 33.022 | 33.022 | 0,00 % |
| OEE de EMP-401 | 81,0 % | 82,0 % | −1,2 % |
| Ocupación del envasado | 227 min / 54 % | ~225 min / 54 % | +0,9 % |
| Takt | 3,9 s | 3,9 s | 0,00 % |
| MLT | 19,4 h | 19,6 h | −1,0 % |
| Unidades por operario al día | 1.300 | 1.301 | −0,08 % |
| Conflictos de recursos | **0** | — | — |

---

## 4. Sensibilidad en ExperimentManager: incubación de 240 min frente a 300 min

Se corrieron 2 escenarios con 3 réplicas cada uno (intervalo de confianza del 95 %). E es el operador de envasado, K el de empaque y cuarto frío y S el del segundo lote (roles de `herramientas/programa.py`).

| Escenario | Incubación | Unidades conformes en 5 días | Conflictos CIP-901 / T-302 | Tiempo extra máximo de E y K, después de las 17:30 | Tiempo extra máximo de S, después de las 19:00 |
| :--- | :---: | :--- | :---: | :--- | :--- |
| Exp 1 (base) | 240 min | 32.498,7 (6.500/día; rango 32.484–32.511) | **0** | 0 min | 0 min |
| Exp 2 (máximo) | 300 min | 32.498,7 (6.500/día; rango 32.484–32.511) | **0** | **45,0 min** (rango 39,5–55,4 min) | **19,0 min** (exacto) |

**Conclusión.** Aun con la incubación en su máximo de 300 min, la línea produce lo mismo y no hay ningún choque de recursos en CIP-901 ni en T-302. La media de las 3 réplicas (32.498,7 uds, ~6.500/día) coincide dentro de la variación estocástica de paradas de EMP-401 con la corrida base de 32.511 uds (6.502/día), y el tiempo extra que necesitan los operarios E, K y S coincide con el del programa determinístico (`programa.py`), más dicha variabilidad aleatoria.

---

## 5. Conclusiones técnicas

- **Se resuelve el cuello de botella.** Si el producto ya no se enfría de forma natural durante la noche dentro de T-301, la capacidad se duplica, de 550 a 1.100 L/día, con el mismo tanque.
- **El envasado tiene holgura.** EMP-401 queda ocupada el 54 % del tiempo (227 min/día). Sobra margen para cambios de mezcla o para la limpieza CIP.
- **Mejoran la calidad y la productividad.** El OEE sube 14,8 puntos (de 66,2 % a 81,0 %), el rechazo baja un 68 % (de 4,83 % a 1,55 %) y la productividad por operario aumenta un 79 %.
- **La operación aguanta imprevistos.** Con 5 operarios, el programa absorbe fermentaciones lentas de hasta 300 min sin cruces ni represamientos.
