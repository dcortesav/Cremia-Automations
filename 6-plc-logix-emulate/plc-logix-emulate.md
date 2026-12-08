# PLC – Studio 5000 Logix Emulate y GRAFCET (Portátil 1)

Este documento presenta el **diseño GRAFCET (IEC 60848)**, la **traducción paso a paso a diagrama Escalera (*Ladder*, LD)** y la **validación en tiempo real PLC–NX** desarrollados por **Cremia Automations** para la automatización de la línea de producción de yogur de la planta *La Hacienda*.

La lógica de control se implementa en **Rockwell Studio 5000 Logix Designer** ejecutándose sobre el controlador virtual **Studio 5000 Logix Emulate (`Emulate 5570 v32.11`)** en el **Portátil 1**, acoplado simultáneamente con el gemelo digital en **Siemens NX MCD** vía **OPC DA (`RSLinx OPC Server`)** y con el sistema **SCADA (Portátil 3)** a través del puente local **Node-RED (`EtherNet/IP ↔ MQTT`)**.

---

## 1. Arquitectura y Configuración del Controlador Virtual (Portátil 1)

| Parámetro | Configuración verificada |
|---|---|
| Software de programación | **Rockwell Studio 5000 Logix Designer v32.11** |
| Emulador PLC | **Studio 5000 Logix Emulate — `Emulate 5570` rev. `32.11`** |
| Chasis y ubicación virtual | Backplane `1756-A10`, **Slot `2`**, ruta **`AB_VBP-1\2`** |
| Proyecto y rutina | `APM_NX.ACD` → `taller_01 : MainTask : MainProgram : MainRoutine` (`21` rungs) |
| Modo de operación validado | **`Rem Run`** |
| Enlace PLC ↔ Siemens NX MCD | **OPC DA** mediante **`RSLinx Classic` (`RSLinx OPC Server`)**, tópico `APM.Online`, actualización `100 ms` |
| Enlace PLC ↔ SCADA (Portátil 3) | **EtherNet/IP** (`127.0.0.1`, `Slot 2`, `500 ms`) → **Node-RED Portátil 1** → **MQTT** (`mqtt-dashboard.com:1883`, `13` tópicos bajo `G1amp/NX-robot_Studio/`) |

```mermaid
flowchart LR
    SCADA["Portátil 3 · SCADA Node-RED\n(Dashboard 2.0 ISA-101)"]
    MQ["Broker MQTT\nmqtt-dashboard.com:1883"]
    NR1["Portátil 1 · Puente Node-RED\nEtherNet/IP 127.0.0.1 Slot 2"]
    PLC["Portátil 1 · Studio 5000\nEmulate 5570 v32.11 (Slot 2)\nAPM_NX.ACD (21 rungs)"]
    RSL["RSLinx Classic\nRSLinx OPC Server (APM.Online)"]
    NX["Portátil 1 · Siemens NX MCD\nAMP2.0.prt (2 máquinas + 3 bandas)"]

    SCADA <-->|"MQTT (13 tópicos)"| MQ
    MQ <-->|"MQTT"| NR1
    NR1 <-->|"CIP EtherNet/IP"| PLC
    PLC <-->|"Backplane AB_VBP-1\\2"| RSL
    RSL <-->|"OPC DA (100 ms, 10 señales)"| NX
```

---

## 2. GRAFCET (IEC 60848) de la Línea y de la Zona Funcional

Para cumplir íntegramente con el criterio de la rúbrica (*GRAFCET de la línea y transición paso a paso de GRAFCET a Ladder en Logix Emulate*), el control secuencial se presenta en dos niveles:

### 2.1 Macro-GRAFCET de la Línea de Producción de Yogur (Contexto de Planta)

Resume el encadenamiento de fases ISA-88 de la línea completa definida en el Módulo 1 ([`modelo-isa88-linea-yogur.md`](../1-transformacion-digital-industrial/modelo-isa88-linea-yogur.md)), ubicando dónde actúa el sub-sistema automatizado en el gemelo digital PLC–NX:

```mermaid
flowchart LR
    M0(["M0 · Reposo\nCIP validado y receta cargada"])
    M1["M1 · PU1 Recepción\ny carga de leche"]
    M2["M2 · PU2 Mezcla,\nhomogeneización y\npasteurización PCC 1"]
    M3["M3 · PU3 Inoculación\ne incubación (pH)"]
    M4["M4 · PU4 Enfriamiento\nPCC 2 y retención T-302"]
    M5["M5 · PU5–PU6 Envasado,\nEmpacado y 3 Bandas\n(Implementado en PLC–NX)"]
    M6["M6 · CIP-901\nLavado sanitario"]

    M0 -->|"Orden + Leche OK"| M1
    M1 -->|"Nivel receta"| M2
    M2 -->|"PCC 1 OK + 43 C"| M3
    M3 -->|"pH corte"| M4
    M4 -->|"Acidez QA OK"| M5
    M5 -->|"Lote completo"| M6
    M6 -->|"Conductividad OK"| M0
```

---

### 2.2 GRAFCET Funcional Detallado · Zona de Envasado, Empacado y 3 Bandas (`APM_NX.ACD`)

Este GRAFCET representa exactamente la lógica implementada en los **`21` rungs** de [`NX_final.pdf`](NX_final.pdf), cubriendo la operación de las **dos máquinas funcionales** (Empacadora de bolsas `YY_101_B` y Envasadora de vasos `YY_101_V`), la **discriminación de ruta por `selector`**, el **control de las 3 bandas (`CV_101_01`, `CV_101_02`, `CV_101_03`)**, la **evacuación y conteo de cajas (`Count_05`)**, la **generación de nueva caja (`GEN_CAJA1`)** y el **paro de emergencia (`HS_101_EMG`)**:

```mermaid
flowchart TD
    E0(["E0 · Reposo / Espera de Orden\nYY_101_B=0, YY_101_V=0\nCV_101_01=0, CV_101_02=0, CV_101_03=0"])

    E1B["E1B · Producción Modo Bolsas\nselector=1, stop=0\nYY_101_B=1, CV_101_02=1 (CV_101_01=0)\nCount_01 (YS_101_B) y Count_03 (ZS_101_02)"]
    E2B["E2B · Paro Máquina Bolsas / Vaciado Banda 2\nYY_101_B=0, CV_101_02=1\nSigue contando Count_03 hasta llenar caja"]

    E1V["E1V · Producción Modo Vasos\nselector=0, stop=0\nYY_101_V=1, CV_101_01=1, CV_101_02=1\nCount_02 (YS_101_V), Count_06 (ZS_101_01) y Count_04 (ZS_101_02)"]
    E2V["E2V · Paro Máquina Vasos / Cierre de Llenado\nYY_101_V=0 (al llegar a Count_02.DN apaga CV_101_01 y CV_101_02)\nEspera confirmación de caja Count_04.DN"]

    E3["E3 · Evacuación de Caja Llena (Banda 3)\nCV_101_03=1, CV_101_01=0, CV_101_02=0\nEspera sensor de salida de caja ZS_101_03"]
    E4["E4 · Registro de Caja y Reposición\nCTU Count_05 (+1), RES Count_03 y Count_04\nCV_101_03=0, GEN_CAJA1=1\nOSF flanco bajada CV_101_03 -> bandera -> reanima bandas"]

    EEMG["E_EMG · Paro de Emergencia\nHS_101_EMG=1 -> corta todas las máquinas y bandas\nActiva HS_101_RESET -> RES Count_01..Count_06"]

    E0 -->|"T0_1B: HS_101_START_B"| E1B
    E0 -->|"T0_1V: HS_101_START_V"| E1V

    E1B -->|"T1B_2B: Count_01.DN OR HS_101_STOP_B"| E2B
    E1B -->|"T1B_3: Count_03.DN"| E3
    E2B -->|"T2B_3: Count_03.DN"| E3

    E1V -->|"T1V_2V: Count_02.DN OR HS_101_STOP_V"| E2V
    E1V -->|"T1V_3: Count_04.DN"| E3
    E2V -->|"T2V_3: Count_04.DN"| E3

    E3 -->|"T3_4: ZS_101_03"| E4
    E4 -->|"T4_1B: GEN_CAJA1 AND NOT stop AND selector=1"| E1B
    E4 -->|"T4_1V: GEN_CAJA1 AND NOT stop AND selector=0"| E1V
    E4 -->|"T4_0: stop=1 (por STOP o Count_05.DN)"| E0

    E1B -.->|"HS_101_EMG"| EEMG
    E1V -.->|"HS_101_EMG"| EEMG
    E3 -.->|"HS_101_EMG"| EEMG
    EEMG -->|"Liberar HS_101_EMG"| E0
```

| Etapa | Estado operativo | Acciones asociadas (salidas y memorias PLC) | Condición de transición de salida | Rungs asociados en `NX_final.pdf` |
|---|---|---|---|---|
| **E0** | Reposo / Espera | Todas las salidas desenclavadas (`YY_101_B=0`, `YY_101_V=0`, `CV_101_01/02/03=0`). | `HS_101_START_B` (→ `E1B`) o `HS_101_START_V` (→ `E1V`) | Rungs `1`, `3`, `5` |
| **E1B** | Producción Bolsas | `stop=0`, `selector=1`, `YY_101_V=0`, **`YY_101_B=1`**, **`CV_101_02=1`** (`CV_101_01=0`). Cuenta `Count_01` (`YS_101_B`) y `Count_03` (`ZS_101_02` con `selector=1`). | `HS_101_STOP_B` o `Count_01.DN` (apaga máquina); `Count_03.DN` (pasa a `E3`) | Rungs `1`, `2`, `6`, `8`, `9`, `14` |
| **E2B** | Cierre / Vaciado Bolsas | Desenclava `YY_101_B=0` y enclava `stop=1`; permite completar el conteo final en `Count_03`. | `Count_03.DN = 1` (→ `E3`) | Rungs `2`, `9`, `14`, `15` |
| **E1V** | Producción Vasos | `stop=0`, `selector=0`, `YY_101_B=0`, **`YY_101_V=1`**, **`CV_101_01=1`**, **`CV_101_02=1`**. Cuenta `Count_02` (`YS_101_V`), `Count_06` (`ZS_101_01`) y `Count_04` (`ZS_101_02` con `selector=0`). | `HS_101_STOP_V` o `Count_02.DN`; `Count_04.DN` (pasa a `E3`) | Rungs `3`, `4`, `7`, `10`, `11`, `12`, `13` |
| **E2V** | Cierre Vasos | Desenclava `YY_101_V=0` (y `CV_101_01/02` al cumplirse `Count_02.DN`) y enclava `stop=1`. | `Count_04.DN = 1` (→ `E3`) | Rungs `4`, `11`, `13`, `15` |
| **E3** | Evacuación Banda 3 | Enclava **`CV_101_03=1`**; desenclava **`CV_101_01=0`** y **`CV_101_02=0`** mientras evacúa la caja; arma instrucción **`OSF`** sobre `CV_101_03`. | `ZS_101_03 = 1` (caja llega al final de Banda 3 → `E4`) | Rungs `15`, `16` |
| **E4** | Registro y Nueva Caja | Incrementa **`Count_05`** (`+1`), ejecuta `RES(Count_03)` y `RES(Count_04)`, apaga `CV_101_03=0` (disparando flanco de bajada `OSF → bandera` que reactiva `CV_101_01/02`), activa **`GEN_CAJA1=1`**. | Si `NOT stop`: reanuda `HS_101_START_B` (`selector=1`) o `HS_101_START_V` (`selector=0`). Si `stop=1` (o `Count_05.DN`): fin de ciclo (`E0`). | Rungs `16`, `17`, `18`, `19`, `20` |
| **E_EMG** | Paro de Emergencia | `HS_101_EMG=1` desenclava `YY_101_B`, `YY_101_V`, `CV_101_01`, `CV_101_02`, `CV_101_03` y activa `HS_101_RESET` (`RES Count_01..Count_06`). | Retorno seguro a `E0` al desactivar `HS_101_EMG`. | Rungs `0`, `5` |

---

## 3. Traducción Paso a Paso de GRAFCET a Ladder (`NX_final.pdf`, 21 Rungs)

La rutina definitiva `MainRoutine` (`taller_01:MainTask:MainProgram`, archivo fuente `APM_NX.ACD`, exportación vectorial adjunta en [`NX_final.pdf`](NX_final.pdf)) traduce el GRAFCET en **21 rungs** organizados en cinco bloques funcionales: **Seguridad y Mandos**, **Enclavamiento Mutuo**, **Conteo de Salida de Máquinas**, **Conteo de Bandas y Evacuación con Flanco `OSF`**, y **Cierre de Caja y Rearranque Automático**.

> Diagrama Ladder definitivo en Studio 5000 Logix Designer — Página 1 (Rungs `0` a `13`)  
> ![Ladder definitivo página 1 Rungs 0 a 13](./imagenes/1-ladder-final-pagina1.png)

> Diagrama Ladder definitivo en Studio 5000 Logix Designer — Página 2 (Rungs `14` a `20`)  
> ![Ladder definitivo página 2 Rungs 14 a 20](./imagenes/2-ladder-final-pagina2.png)

### 3.1 Explicación renglón por renglón (`Rungs 0–20`)

| Rung | Bloque GRAFCET | Instrucciones exactas en Studio 5000 | Función lógica y transición que implementa |
|---:|---|---|---|
| **0** | Seguridad (`E_EMG`) | `XIC(HS_101_EMG)` → `OTE(HS_101_RESET)` `OTU(YY_101_B)` `OTU(YY_101_V)` `OTU(CV_101_01)` `OTU(CV_101_02)` `OTU(CV_101_03)` | **Paro de emergencia prioritario:** desenergiza ambas máquinas y las tres bandas de inmediato, y dispara `HS_101_RESET`. |
| **1** | Transición `T0→1B` | `XIC(HS_101_START_B)` → `OTU(stop)` `OTL(selector)` `OTU(YY_101_V)` `OTL(YY_101_B)` `OTL(CV_101_02)` | **Arranque Modo Bolsas:** limpia `stop`, fija ruta Bolsas (`selector=1`), apaga Vasos y enciende **Máquina de Bolsas + solo Banda 2** (sin Banda 1). |
| **2** | Transición `T1B→2B` | `[XIC(HS_101_STOP_B) , XIC(Count_01.DN)]` → `OTL(stop)` `OTU(YY_101_B)` | **Paro de Máquina de Bolsas:** detiene `YY_101_B` y enclava `stop` por comando de paro SCADA/operador o por completar la meta `Count_01.DN`. |
| **3** | Transición `T0→1V` | `XIC(HS_101_START_V)` → `OTU(stop)` `OTU(selector)` `OTU(YY_101_B)` `OTL(CV_101_01)` `OTL(CV_101_02)` `OTL(YY_101_V)` | **Arranque Modo Vasos:** limpia `stop`, fija ruta Vasos (`selector=0`), apaga Bolsas y enciende **Banda 1 + Banda 2 + Envasadora de Vasos**. |
| **4** | Transición `T1V→2V` | `[XIC(HS_101_STOP_V) , XIC(Count_02.DN)]` → `OTL(stop)` `OTU(YY_101_V)` | **Paro de Envasadora de Vasos:** detiene `YY_101_V` y enclava `stop` por comando de paro o por completar `Count_02.DN`. |
| **5** | Reset global | `[XIC(HS_101_RESET) , XIC(reset)]` → `RES(Count_01)` .. `RES(Count_06)` | **Reinicio de los 6 contadores:** pone a `0` todos los acumulados desde `HS_101_RESET` (emergencia/SCADA) o bit local `reset`. |
| **6** | Enclavamiento mutuo | `XIC(YY_101_B)` → `OTU(YY_101_V)` | Impide que la envasadora de vasos permanezca activa mientras corre la máquina de bolsas. |
| **7** | Enclavamiento mutuo | `XIC(YY_101_V)` → `OTU(YY_101_B)` | Impide que la máquina de bolsas permanezca activa mientras corre la envasadora de vasos. |
| **8** | Conteo `E1B` | `XIC(YS_101_B)` → `CTU(Count_01, PRE=32)` | Cuenta cada bolsa que sale de la empacadora (`YS_101_B`) y publica `Count_01.ACC` hacia el SCADA (`count_bolsas`). |
| **9** | Corte salida bolsas | `XIC(Count_01.DN)` → `OTU(YY_101_B)` | Refuerza el apagado de la máquina de bolsas al alcanzar la meta `Count_01.PRE`. |
| **10** | Conteo `E1V` | `XIC(YS_101_V)` → `CTU(Count_02, PRE=32)` | Cuenta cada vaso que sale de la envasadora (`YS_101_V`) y publica `Count_02.ACC` hacia el SCADA (`count_vasos`). |
| **11** | Corte salida vasos | `XIC(Count_02.DN)` → `OTU(CV_101_01)` `OTU(CV_101_02)` `OTU(YY_101_V)` | Al completar la meta de salida en vasos (`Count_02.DN`), desenclava Banda 1, Banda 2 y la Envasadora. |
| **12** | Supervisión Banda 1→2 | `XIC(ZS_101_01)` → `CTU(Count_06, PRE=64)` | Registra el paso de unidades en el sensor intermedio entre Banda 1 y Banda 2 (`ZS_101_01`). |
| **13** | Conteo caja (`E1V`) | `XIC(ZS_101_02)` + `XIO(selector)` → `CTU(Count_04, PRE=32)` | Discriminación por ruta en el sensor compartido final de Banda 2: si `selector=0` (Vasos), incrementa `Count_04` (`count_vasos_final_banda`). |
| **14** | Conteo caja (`E1B`) | `XIC(ZS_101_02)` + `XIC(selector)` → `CTU(Count_03, PRE=32)` | Si `selector=1` (Bolsas), el mismo sensor `ZS_101_02` incrementa `Count_03` (`count_bolsas_final_banda`). |
| **15** | Transición `T2→3` | `[XIC(Count_04.DN) , XIC(Count_03.DN)]` → `OTL(CV_101_03)` | **Inicio de evacuación (`E3`):** cuando la caja se llena con vasos (`Count_04.DN`) o bolsas (`Count_03.DN`), enciende **Banda 3 (`CV_101_03`)**. |
| **16** | Enclavamiento `E3` y `OSF` | `XIC(CV_101_03)` → `OTU(CV_101_01)` `OTU(CV_101_02)` `OSF(down_bit, bandera)` | Mientras Banda 3 evacúa la caja, mantiene detenidas Banda 1 y Banda 2; la instrucción **`OSF` (*One-Shot Falling*)** genera un pulso de un scan en `bandera` justo cuando `CV_101_03` pasa de `1 → 0`. |
| **17** | Rearme post-evacuación | `XIC(bandera)` → `OTL(CV_101_01)` `OTL(CV_101_02)` | Al completarse la evacuación (flanco descendente de `CV_101_03`), vuelve a habilitar las bandas de transporte. |
| **18** | Transición `T3→4` (`E4`) | `XIC(ZS_101_03)` → rama 1: `CTU(Count_05, PRE=10)`; rama 2: `RES(Count_03)` `RES(Count_04)` `OTU(CV_101_03)` `OTE(GEN_CAJA1)` | Al llegar la caja llena al sensor final de Banda 3 (`ZS_101_03`): suma `+1` a **`Count_05`** (`contador_cajas_finales`), resetea `Count_03`/`Count_04`, detiene Banda 3 y dispara `GEN_CAJA1`. |
| **19** | Transición `T4→1B/1V` | `XIC(GEN_CAJA1)` + `XIO(stop)` → rama 1 (`XIC(selector)`): `OTL(HS_101_START_B)`; rama 2 (`XIO(selector)`): `OTL(HS_101_START_V)` | **Ciclo continuo por lote:** si no existe condición de parada (`stop=0`), relanza automáticamente la ruta seleccionada (`selector`) para llenar la nueva caja. |
| **20** | Fin de lote de cajas | `XIC(Count_05.DN)` → `OTE(stop)` | Al completar la meta de cajas (`Count_05.PRE = 10`), activa `stop` bloqueando el rearranque automático del Rung 19. |

---

## 4. Diccionario Completo de Tags (`28` Tags) e Interoperabilidad

### 4.1 Inventario exacto de tags en `APM_NX.ACD`

| Grupo | Tag en Studio 5000 | Tipo | Preset / Rol | Interfaz externa | Descripción |
|---|---|---|---|---|---|
| **Mandos SCADA / Operador** | `HS_101_START_B` | `BOOL` | Entrada mando | EtherNet/IP ← MQTT | Arranque ruta Bolsas (`scada/inicio_bolsas_salida`) |
| **Mandos SCADA / Operador** | `HS_101_STOP_B` | `BOOL` | Entrada mando | EtherNet/IP ← MQTT | Paro ruta Bolsas (`scada/apagado_bolsas`) |
| **Mandos SCADA / Operador** | `HS_101_START_V` | `BOOL` | Entrada mando | EtherNet/IP ← MQTT | Arranque ruta Vasos (`scada/inicio_vasos_salida`) |
| **Mandos SCADA / Operador** | `HS_101_STOP_V` | `BOOL` | Entrada mando | EtherNet/IP ← MQTT | Paro ruta Vasos (`scada/apagado_vasos`) |
| **Mandos SCADA / Operador** | `HS_101_EMG` | `BOOL` | Seguridad | Local / HMI | Paro de emergencia de la zona de envasado |
| **Mandos SCADA / Operador** | `HS_101_RESET` | `BOOL` | Seguridad / Reset | Local / Rung 0 | Reinicio general de contadores `Count_01`..`Count_06` |
| **Sensores NX MCD** | `YS_101_B` | `BOOL` | Sensor DI | OPC DA ← NX | Salida empacadora de bolsas (`SignalAdapter(salida_bolsas)`) |
| **Sensores NX MCD** | `YS_101_V` | `BOOL` | Sensor DI | OPC DA ← NX | Salida envasadora de vasos (`SignalAdapter(salida_vasos)`) |
| **Sensores NX MCD** | `ZS_101_01` | `BOOL` | Sensor DI | OPC DA ← NX | Sensor entre Banda 1 y Banda 2 (`SignalAdapter(zs1)`) |
| **Sensores NX MCD** | `ZS_101_02` | `BOOL` | Sensor DI | OPC DA ← NX | Sensor final Banda 2 / entrada caja (`SignalAdapter(zs2)`) |
| **Sensores NX MCD** | `ZS_101_03` | `BOOL` | Sensor DI | OPC DA ← NX | Sensor final Banda 3 / caja evacuada (`SignalAdapter(salida_cajas)`) |
| **Actuadores NX MCD** | `YY_101_B` | `BOOL` | Actuador DO | OPC DA → NX y EIP → MQTT | Marcha Máquina de Bolsas (`Bolsas_ON` / `plc/on_maquina_bolsas`) |
| **Actuadores NX MCD** | `YY_101_V` | `BOOL` | Actuador DO | OPC DA → NX y EIP → MQTT | Marcha Envasadora de Vasos (`Vasos_ON` / `plc/on_envasadora`) |
| **Actuadores NX MCD** | `CV_101_01` | `BOOL` | Actuador DO | OPC DA → NX | Motor Banda 1 (`Signalbanda1 (CV1)`, solo Modo Vasos) |
| **Actuadores NX MCD** | `CV_101_02` | `BOOL` | Actuador DO | OPC DA → NX | Motor Banda 2 compartida (`Signalbanda2 (CV2)`) |
| **Actuadores NX MCD** | `CV_101_03` | `BOOL` | Actuador DO | OPC DA → NX | Motor Banda 3 de cajas (`Signalbandagrande1 (CV3)`) |
| **Actuadores NX MCD** | `GEN_CAJA1` | `BOOL` | Señal DO / Ciclo | OPC DA (`APM.Online`) | Pulso de generación de nueva caja y disparo de ciclo |
| **Contadores** | `Count_01` | `COUNTER` | `PRE = 32` | EIP ↔ MQTT | Bolsas salida máquina (`ACC`: `count_bolsas`, `PRE`: `meta_bolsas`) |
| **Contadores** | `Count_02` | `COUNTER` | `PRE = 32` | EIP ↔ MQTT | Vasos salida envasadora (`ACC`: `count_vasos`, `PRE`: `meta_vasos`) |
| **Contadores** | `Count_03` | `COUNTER` | `PRE = 32` | EIP → MQTT | Bolsas final Banda 2 (`ACC`: `count_bolsas_final_banda`) |
| **Contadores** | `Count_04` | `COUNTER` | `PRE = 32` | EIP → MQTT | Vasos final Banda 2 (`ACC`: `count_vasos_final_banda`) |
| **Contadores** | `Count_05` | `COUNTER` | `PRE = 10` | EIP → MQTT | Cajas finales evacuadas (`ACC`: `contador_cajas_finales`) |
| **Contadores** | `Count_06` | `COUNTER` | `PRE = 64` | Interno PLC | Conteo intermedio en sensor `ZS_101_01` (Banda 1 → Banda 2) |
| **Memorias internas** | `selector` | `BOOL` | Estado interno | Interno PLC | Ruta seleccionada (`1` = Bolsas, `0` = Vasos) |
| **Memorias internas** | `stop` | `BOOL` | Estado interno | Interno PLC | Bandera de parada operativa / fin de lote (`Count_05.DN`) |
| **Memorias internas** | `reset` | `BOOL` | Auxiliar | Interno PLC | Bit local complementario para reinicio de contadores |
| **Memorias internas** | `down_bit` | `BOOL` | Auxiliar `OSF` | Interno PLC | *Storage Bit* de la instrucción `OSF` en Rung 16 |
| **Memorias internas** | `bandera` | `BOOL` | Auxiliar `OSF` | Interno PLC | *Output Bit* de la instrucción `OSF` (pulso rearme Rung 17) |

---

### 4.2 Correspondencia con los `13` Tópicos MQTT Oficiales del SCADA (Portátil 1 ↔ Portátil 3)

| # | Tópico MQTT (`G1amp/NX-robot_Studio/...`) | Dirección | Tag en PLC (`APM_NX.ACD`) | Tipo CIP |
|---:|---|:---:|---|---|
| 1 | `G1amp/NX-robot_Studio/plc/on_maquina_bolsas` | PLC → SCADA | `YY_101_B` | `BOOL` |
| 2 | `G1amp/NX-robot_Studio/plc/on_envasadora` | PLC → SCADA | `YY_101_V` | `BOOL` |
| 3 | `G1amp/NX-robot_Studio/plc/count_bolsas` | PLC → SCADA | `Count_01.ACC` | `DINT` |
| 4 | `G1amp/NX-robot_Studio/plc/count_vasos` | PLC → SCADA | `Count_02.ACC` | `DINT` |
| 5 | `G1amp/NX-robot_Studio/plc/count_bolsas_final_banda` | PLC → SCADA | `Count_03.ACC` | `DINT` |
| 6 | `G1amp/NX-robot_Studio/plc/count_vasos_final_banda` | PLC → SCADA | `Count_04.ACC` | `DINT` |
| 7 | `G1amp/NX-robot_Studio/plc/contador_cajas_finales` | PLC → SCADA | `Count_05.ACC` | `DINT` |
| 8 | `G1amp/NX-robot_Studio/scada/inicio_bolsas_salida` | SCADA → PLC | `HS_101_START_B` | `BOOL` |
| 9 | `G1amp/NX-robot_Studio/scada/inicio_vasos_salida` | SCADA → PLC | `HS_101_START_V` | `BOOL` |
| 10 | `G1amp/NX-robot_Studio/scada/apagado_bolsas` | SCADA → PLC | `HS_101_STOP_B` | `BOOL` |
| 11 | `G1amp/NX-robot_Studio/scada/apagado_vasos` | SCADA → PLC | `HS_101_STOP_V` | `BOOL` |
| 12 | `G1amp/NX-robot_Studio/scada/meta_bolsas` | SCADA → PLC | `Count_01.PRE` | `DINT` |
| 13 | `G1amp/NX-robot_Studio/scada/meta_vasos` | SCADA → PLC | `Count_02.PRE` | `DINT` |

> Mapeo activo de las 10 señales bidireccionales PLC ↔ NX MCD mediante `RSLinx OPC Server` (OPC DA)  
> ![Mapeo de señales OPC DA PLC-NX](./imagenes/5-mapeo-senales-opcda-plc-nx.jpg)

---

## 5. Evolución del Programa y Evidencias de Validación PLC–NX

### 5.1 Evolución iterativa del Ladder

1. **Iteración 1 — Prototipo de pruebas (`07/12/26`, 11 rungs):** validación inicial de arranque/paro con enclavamiento mutuo entre `Bolsas` y `Vasos`, conteo básico en `SENSOR_1` (`Count_01`, `PRE = 5`) y `SENSOR_2` (`Count_02`, `PRE = 20`) sobre `banda_1`.
2. **Iteración 2 — Estandarización ISA y 3 bandas (`08/12/26 09:35`, 17 rungs):** adopción de nomenclatura ISA (`HS_101_*`, `YY_101_*`, `YS_101_*`, `CV_101_*`, `ZS_101_*`), adición de `HS_101_EMG`, `HS_101_RESET`, `selector` y evacuación por Banda 3 (`CV_101_03`) con generación `GEN_CAJA1`.
3. **Versión definitiva — [`NX_final.pdf`](NX_final.pdf) (`08/12/26 14:56`, 21 rungs):** incorporación de la discriminación de conteo al final de Banda 2 mediante `selector` (`Count_03` para bolsas y `Count_04` para vasos), enclavamiento de Bandas 1 y 2 durante la evacuación con flanco de bajada **`OSF` (`down_bit` / `bandera`)**, parada automática por fin de lote de cajas (`Count_05.DN → stop`) y bloqueo del rearranque automático cuando `stop = 1`.

> Iteración inicial de pruebas en Studio 5000 (`07/12/26`, 11 rungs) utilizada para validar el enlace OPC DA con ambas máquinas  
> ![Ladder inicial de pruebas en Studio 5000](./imagenes/3-ladder-pruebas-inicial.png)

### 5.2 Evidencia de ejecución en línea (`Rem Run`) y verificación PLC–NX

En la exportación online de [`NX_final.pdf`](NX_final.pdf) (`08/12/26 14:56:58`, barras laterales verdes en `Rem Run`) se observan en vivo las variables de estado tras completar un ciclo de bolsas en co-simulación con NX MCD:

- `selector = 1` (ruta **Modo Bolsas** activa), `CV_101_01 = 0` (**Banda 1** apagada en ruta bolsas) y `CV_101_02 = 1` (**Banda 2** activa).
- `Count_01.ACC = 32 / 32` (`Count_01.DN = 1`, meta de bolsas cumplida y máquina detenida en Rungs 2 y 9).
- `Count_05.ACC = 1 / 10` (primera caja evacuada y registrada al cruzar `ZS_101_03` en Rung 18) y `Count_03.ACC = 1` iniciando el conteo de la siguiente caja.

> Validación simultánea en vivo en el Portátil 1: Studio 5000 Logix Designer (`Emulate 5570 v32.11`, `AB_VBP-1\2`, `Rem Run`, `RSLinx Classic`) operando junto al gemelo digital en Siemens NX MCD  
> ![Validación en vivo PLC-NX en modo Rem Run](./imagenes/4-validacion-plc-nx-rem-run.png)
