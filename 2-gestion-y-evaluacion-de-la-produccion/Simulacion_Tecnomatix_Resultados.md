# Resultados de Simulación en Tecnomatix Plant Simulation

**Proyecto:** Línea de yogur · Planta La Hacienda (`Cremia Automations`, APM 2026-2)  
**Herramienta:** Siemens Tecnomatix Plant Simulation `2606` (`2606.0008`) — modelos 2D de eventos discretos.

## 1. Modelos y evidencias

- Estado actual (1 lote/día): [`Modelo1_Estado_Actual.spp`](simulacion-tecnomatix/Modelo1_Estado_Actual.spp)
- Estado propuesto (2 lotes/día, mix de 10 lotes en 5 días): [`Modelo2_Estado_Propuesto.spp`](simulacion-tecnomatix/Modelo2_Estado_Propuesto.spp)
- Reporte de sensibilidad (`ExperimentManager`): [`Modelo2_Estado_Propuesto-ExperimentManager.htm`](simulacion-tecnomatix/Modelo2_Estado_Propuesto-ExperimentManager.htm)

---

## 2. Comparativa de KPIs · Estado Actual vs. Estado Propuesto

| KPI | Estado actual (simulado) | Estado propuesto (simulado) | Mejora |
| :--- | :---: | :---: | :---: |
| **Escala y mix** | `1 lote/día` (`YB-200`) | `2 lotes/día` (`5 YB-200 / 3 YV-150 / 2 YV-300` en 5 días) | **`+100 %` leche** |
| **Throughput** | `2.905 bolsas conf./día` | **`6.502 uds conf./día`** (`32.511` en 5 días) | **`+124 %`** |
| **OEE `EMP-401`** | `66,2 %` (`91,6 × 76 × 95,2`) | **`81,0 %`** (`91,4 × 90 × 98,5`; meta `82 %`) | **`+14,8 pp`** |
| **Producto no conforme (NC)** | `4,83 %` | **`1,55 %`** | **`-68 %`** |
| **MLT promedio** | `27,05 h` (`1.622,7 min`) | **`19,4 h`** (`L1: 9,9 h` / `L2: 28,9 h`) | **`-28 %`** |
| **Takt Time envasado** | `9,9 s/bolsa conf.` | **`3,9 s/ud conf.`** *(ocupación `EMP-401`: `54 %`)* | **`-61 %`** |
| **Productividad** | `726 uds/op·día` (`4 op.`) | **`1.300 uds/op·día`** (`5 op.`) | **`+79 %`** |
| **Conflictos `CIP-901 / T-302`** | N/A | **`0`** *(incluso con incubación de `300 min`)* | **Validado** |

---

## 3. Validación frente a los VSM (corrida de 5 días)

### Modelo 1 · Estado Actual (5 lotes `YB-200`)
- **Throughput:** `2.905` vs `2.898` bolsas conf./día (`+0,24 %`) · llenadas: `3.052` vs `3.052` (`0,00 %`).
- **MLT promedio:** `27,05 h` vs `27,1 h` (`-0,18 %`).
- **Takt Time / Tc empaque:** `9,9 s` vs `9,9 s` (`0,00 %`) · Tc efectivo `2,88 s` vs `2,9 s` (`-0,7 %`).
- **OEE `EMP-401`:** `66,2 %` vs `≈ 65 %` (`+1,8 %`).
- **Cuello de botella (`T-301`):** ocupación `99 %` (`59,86 %` bloqueado por enfriamiento natural nocturno).

### Modelo 2 · Estado Propuesto (10 lotes)
- **Flujo validado:** `T-301 -> P-301 -> F-301 -> E-301 -> T-302` y `EMP-401 -> MA-501 -> CV-501 -> CF-501` (`R-501` diferido a etapa posterior), con `T-301` libre a las `7:25`, exclusión mutua en `CIP-901` y compuerta `C6` (`12–15 °C`, `80–90 °Th`).
- **Throughput y llenadas:** `6.502` vs `6.505` uds conf./día (`-0,04 %`) · `33.022` llenadas totales (`0,00 %`).
- **OEE `EMP-401`:** `81,0 %` vs `82,0 %` (`-1,2 %`) · **ocupación envasado:** `227 min / 54 %` vs `~225 min / 54 %` (`+0,9 %`).
- **Takt Time y MLT:** `3,9 s` (`0,00 %`) · MLT `19,4 h` vs `19,6 h` (`-1,0 %`).
- **Productividad y conflictos:** `1.300` vs `1.301` uds/op·día (`-0,08 %`) · **`0` conflictos**.

---

## 4. Sensibilidad en `ExperimentManager` (`240 min` vs. `300 min`)

Corrida estadística de **2 escenarios × 3 réplicas** (IC 95 %):

| Escenario | Incubación | Conformes (5 días) | Conflictos `CIP-901 / T-302` | Extra máx. `E / K` (tras 17:30) | Extra máx. `S` (tras 19:00) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`Exp 1` (Base)** | `240 min` | `32.498,7` (`6.500/día`, rango `32.484–32.511`) | **`0`** | `0 min` | `0 min` |
| **`Exp 2` (Máx.)** | `300 min` | `32.498,7` (`6.500/día`, rango `32.484–32.511`) | **`0`** | **`45,0 min`** *(rango `39,5–55,4 min`)* | **`19,0 min`** *(exacto)* |

**Conclusión:** al extender la incubación al límite máximo de `300 min`, la línea mantiene intacto el throughput con **cero colisiones de recursos** en `CIP-901` y `T-302`; el tiempo extra requerido en `E/K` y `S` coincide con la programación determinística (`programa.py`) más la variabilidad estocástica de paradas en `EMP-401`.

---

## 5. Puntos clave para sustentación

- **Cuello de botella resuelto:** eliminar el enfriamiento natural nocturno dentro de `T-301` permite duplicar la capacidad de `550` a `1.100 L/día` usando el mismo reactor principal.
- **Holgura en envasado:** `EMP-401` queda al `54 %` de ocupación (`227 min/día`), dejando margen amplio para variaciones de mix o limpieza CIP.
- **Calidad y productividad:** el OEE sube `+14,8 pp` (`66,2 %` → `81,0 %`), el rechazo cae `-68 %` (`4,83 %` → `1,55 %`) y la productividad por operario aumenta `+79 %`.
- **Robustez operativa:** la programación con 5 operarios absorbe fermentaciones lentas de hasta `300 min` sin cruces ni represamientos.
