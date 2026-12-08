# Digital Factory – Gemelo Digital en Siemens NX MCD (Portátil 1)

Este documento describe el **diseño, modelado cinemático, inventario exacto de sensores y actuadores virtuales, y configuración de enlace OPC DA** del gemelo digital de la línea de producción de yogur de la planta *La Hacienda*, desarrollado por **Cremia Automations** en **Siemens NX – Diseñador de Conceptos de Mecatrónica (NX MCD)** (`AMP2.0.prt`).

El gemelo digital opera en el **Portátil 1** acoplado en tiempo real con el controlador virtual **Studio 5000 Logix Emulate (`Emulate 5570 v32.11`, ruta `AB_VBP-1\2`)** a través de **`RSLinx OPC Server` (OPC DA)**, y forma parte de la arquitectura de 3 portátiles conectada por **EtherNet/IP** y **MQTT** hacia el SCADA en Node-RED (Portátil 3) y la celda robotizada ABB RobotStudio (Portátil 2).

---

## 1. Alcance del Gemelo Digital de la Línea

El modelo 3D en NX MCD (`AMP2.0.prt`) integra tanto el **entorno completo de la línea de proceso** como la **zona mecatrónica funcional controlada por PLC**:

- **Zona de proceso modelada en 3D (referencia espacial de planta):** silo/tanque de recepción, tanque de mezcla y fermentación con cinco tolvas dosificadoras superiores, intercambiador de placas, tanque pulmón y tuberías de alimentación hacia las líneas de envasado.
- **Zona mecatrónica funcional automatizada (2 máquinas funcionales + sistema de transporte y encajado):**
  1. **Máquina Empacadora Vertical de Bolsas** (ruta de bolsas de yogur).
  2. **Máquina Envasadora Lineal de Vasos** (ruta de vasos de yogur, con estaciones sincronizadas de dispensado, llenado, tapado y transferencia *pick & place*).
  3. **Sistema de bandas transportadoras y evacuación de cajas:** tres bandas controladas directamente por el PLC (**Banda 1**, **Banda 2** compartida y **Banda 3** de evacuación de cajas), más una cuarta superficie de transporte enlazada visualmente hacia el **robot paletizador** ubicado al extremo de salida de la línea.
- **Integración de múltiples máquinas y rutas/recetas:** desde el SCADA (Portátil 3) y el PLC se selecciona la ruta activa (**Modo Bolsas** o **Modo Vasos**) con enclavamiento mutuo:
  - En **Modo Vasos**, operan la envasadora de vasos, **Banda 1** y **Banda 2** hasta completar la caja en **Banda 3**.
  - En **Modo Bolsas**, opera la empacadora vertical descargando directamente sobre **Banda 2** (manteniendo **Banda 1** detenida) hasta completar la caja en **Banda 3**.

> Vista general de la zona de proceso (tanques, tolvas dosificadoras e intercambiador de placas) en `AMP2.0.prt`  
> ![Zona de proceso 3D en Siemens NX MCD](./imagenes/1b-zona-proceso-tanques-nx.png)

> Vista isométrica de la zona funcional de envasado, empacado y bandas transportadoras en NX MCD  
> ![Vista isométrica de la zona de envasado en NX MCD](./imagenes/1-vista-isometrica-envasado-nx.png)

> Detalle de la arquitectura de 3 bandas (Banda 1 salida de vasos, Banda 2 compartida con empacadora de bolsas y Banda 3 de cajas)  
> ![Zona de envasado y 3 bandas](./imagenes/2-zona-envasado-3-bandas.jpg)

---

## 2. Máquinas Funcionales y Secuencias Cinemáticas en NX MCD

Cada máquina ejecuta su cinemática interna mediante el **Editor de secuencia** (*Sequence Editor*) de NX MCD y se habilita o detiene desde el PLC a través de las señales globales `Bolsas_ON` (`APM.Online.YY_101_B`) y `Vasos_ON` (`APM.Online.YY_101_V`).

### 2.1 Máquina Empacadora de Bolsas

La empacadora vertical forma, llena, sella y corta las bolsas de yogur directamente sobre el inicio de la **Banda 2**, con un ciclo secuencial de **`1,90 s`** por bolsa:

| Fase en Editor de secuencia (`bolsas`) | Tiempo inicio (s) | Duración (s) | Acción física simulada |
|---|---:|---:|---|
| `no mostrar_bolsa` | `0,00` | `0,00` | Oculta geometría de bolsa llena al inicio del ciclo |
| `bajar_bolsavacia` | `0,00` | `0,50` | Desciende la película/bolsa vacía (`bolsa_vacia(1)_SJ(1)_PC(2)`) |
| `bandera` | `0,50` | `0,00` | Marca de sincronización de descenso |
| `mostrar bolsa` | `0,50` | `0,50` | Simula el dosificado/llenado de la bolsa (`bolsa_llena2`) |
| `sellado de bolsa` | `1,00` | `0,20` | Cierra mordaza de sellado térmico y corte (`embolsadora(garra_ sellado)`) |
| `aparicion de bolsa ll...` | `1,20` | `0,50` | Libera la bolsa llena hacia la Banda 2 |
| `ocultar bolsa` / `subir bolsa vacia(est...` | `1,20` | `0,00` | Oculta modelo estático y retorna el carro de bolsa vacía |
| `abrir señado` | `1,70` | `0,20` | Abre mordaza de sellado para el siguiente ciclo |
| `bandera` | `1,90` | `0,00` | Fin del ciclo (`1,90 s`) |

> Operación en vivo de la máquina empacadora de bolsas descargando sobre Banda 2  
> ![Máquina de bolsas en operación en NX MCD](./imagenes/3-maquina-bolsas-operacion-nx.png)

> Secuencia temporal de la máquina de bolsas en el Editor de secuencia (`1,90 s/ciclo`)  
> ![Editor de secuencia máquina de bolsas](./imagenes/5-secuencia-mcd-bolsas.jpg)

---

### 2.2 Máquina Envasadora de Vasos

La envasadora lineal procesa filas de **4 vasos en paralelo** transportadas sobre moldes (*hoppers*) que avanzan sobre dos superficies de transporte (`rail1` y `rail2`), emulando un sistema indexado tipo oruga. El ciclo completo dura **`3,70 s`** por fila de 4 vasos y coordina cuatro estaciones:

1. **Dispensado de vasos vacíos:** genera la fila de 4 vasos sobre el *hopper* vacío (`generar hopper` / `generar vasos`).
2. **Estación de llenado:** descenso y retorno vertical del cabezal inyector (`inllector_SJ(1)_PC(1)`): `llenado` (`0,00–0,40 s`), `pausa` (`0,40–0,90 s`) y retorno `llenado 2` (`0,90 s`).
3. **Estación de tapado:** descenso y retorno vertical del cabezal colocador de tapas (`tapa_SJ(1)_PC(1)`): `tapado` (`0,00–0,40 s`), `pausa` (`0,40–0,90 s`), `tapado2` y `aparece hopper tap...` (`0,90 s`).
4. **Mecanismo recogedor (*pick & place* de 3 elementos):** combina desplazamiento vertical en **eje Z** (`eje_Z_ejeX_SJ(1)_PC(1)`), traslado horizontal en **eje X** (`ejeX_SJ(1)_PC(1)`) y sujeción virtual tipo ventosa (`DisplayChanger(vasos)`):
   - `bajar_eje_Z` (`0,00–0,60 s`) → `mostrar vasos` (`0,60 s`) → `subir_eje_z` (`0,60–1,20 s`) → `avanzar_eje_x` (`1,20–1,70 s`) → `bajar_Eje_Z` (`1,70–2,20 s`) → `ocultar vasos` y `generar vasoso en b...` sobre Banda 1 (`2,20 s`) → `subir_eje_Z` (`2,20–2,70 s`) → `retroceder_eje_X` (`2,70–3,20 s`).
5. **Indexado de rieles:** `rail1` y `rail2` permanecen detenidos durante el intervalo `1,70–3,70 s` (`rail1 apagado` / `rail2 apagado`) mientras actúan las estaciones, y se reactivan al cierre del ciclo (`3,70 s`).

> Operación en vivo de la máquina envasadora de vasos (estaciones de dispensado, llenado, tapado y recogedor hacia Banda 1)  
> ![Máquina de vasos en operación en NX MCD](./imagenes/4-maquina-vasos-operacion-nx.png)

> Secuencia temporal de la máquina de vasos en el Editor de secuencia (`3,70 s/ciclo`)  
> ![Editor de secuencia máquina de vasos](./imagenes/6-secuencia-mcd-vasos.jpg)

---

## 3. Inventario Exacto de Sensores, Actuadores y Juntas Virtuales (Rúbrica Módulo 5)

El navegador de física de NX MCD (`AMP2.0.prt`) contiene exactamente **`36` elementos** bajo **`Sensores y actuadores`**, **`11` juntas cinemáticas** bajo **`Juntas y restricciones`**, y **`11` elementos de señalización** bajo **`Señales`** (`3` señales globales y `8` adaptadores de señales).

### 3.1 Resumen cuantitativo exacto

| Categoría en NX MCD | Cantidad total en el modelo | Desglose funcional vs. auxiliar de simulación |
|---|---:|---|
| **Actuadores virtuales** | **13** *(+ **2** permutadores complementarios)* | • **7 Controles de posición** (3 en máquina de bolsas + 4 en máquina de vasos)<br>• **6 Superficies de transporte** (2 rieles internos `rail1`/`rail2` en máquina de vasos + 4 bandas transportadoras de línea)<br>• **2 Permutadores de pantalla** (*Display Changer* complementarios para simular llenado de bolsa y ventosa de vasos) |
| **Sensores virtuales (`Sensor de colisión`)** | **21** | • **5 sensores de línea enlazados al PLC vía OPC DA** (`YS_101_B`, `YS_101_V`, `ZS_101_01`, `ZS_101_02`, `ZS_101_03`)<br>• **8 sensores internos de estación/presencia** para coordinación de estaciones y posicionamiento en NX MCD<br>• **8 sensores auxiliares de simulación virtual** propios de NX MCD (disparo de generación y eliminación de *hoppers*, vasos y sumidero) |
| **Juntas cinemáticas (`Juntas y restricciones`)** | **11** | • **6 Juntas deslizantes** (*Sliding Joint*)<br>• **2 Juntas acharneladas** (*Hinge Joint*)<br>• **3 Juntas fijas** (*Fixed Joint*) |
| **Señales y adaptadores (`Señales`)** | **11** | • **3 Señales globales** (`Bolsas_ON`, `Vasos_ON`, `Ciclo_Bolsas`)<br>• **8 Adaptadores de señales** (`5` de sensores hacia PLC + `3` de bandas desde PLC) |

> **Resumen ejecutivo para defensa de rúbrica:** El gemelo digital de NX MCD utiliza **`13` actuadores virtuales** (`7` controles de posición y `6` superficies de transporte, apoyados por **`2` permutadores de pantalla** complementarios) y **`21` sensores virtuales de colisión** (de los cuales **`5`** corresponden a sensores industriales de conteo y evacuación conectados en tiempo real al PLC vía OPC DA, **`8`** coordinan posiciones internas en las máquinas y **`8`** cumplen funciones auxiliares de generación/eliminación propias del entorno de simulación virtual).

---

### 3.2 Listado detallado de actuadores virtuales (`13` + `2` complementarios)

| # | Nombre exacto en NX MCD | Tipo en NX MCD | Subsistema | Función |
|---:|---|---|---|---|
| 1 | `bolsa_vacia(1)_SJ(1)_PC(2)` | Control de posición | Máquina de bolsas | Desplazamiento vertical para bajar la bolsa vacía |
| 2 | `embolsador(giro_1)_HJ(1)_PC(1)` | Control de posición | Máquina de bolsas | Giro de arrastre/alimentación del film de bolsa |
| 3 | `embolsadora(garra_ sellado)` | Control de posición | Máquina de bolsas | Mordaza de termosellado y corte de la bolsa |
| 4 | `inllector_SJ(1)_PC(1)` | Control de posición | Máquina de vasos | Cabezal vertical de llenado de vasos |
| 5 | `tapa_SJ(1)_PC(1)` | Control de posición | Máquina de vasos | Cabezal vertical colocador de tapas |
| 6 | `eje_Z_ejeX_SJ(1)_PC(1)` | Control de posición | Máquina de vasos | Recogedor de vasos — movimiento vertical (eje Z) |
| 7 | `ejeX_SJ(1)_PC(1)` | Control de posición | Máquina de vasos | Recogedor de vasos — traslado horizontal (eje X) |
| 8 | `rail1` | Superficie de transporte | Máquina de vasos | Riel 1 de avance de *hoppers* (sistema tipo oruga) |
| 9 | `rail2` | Superficie de transporte | Máquina de vasos | Riel 2 de avance de *hoppers* (sistema tipo oruga) |
| 10 | `transportsurface(small1)` | Superficie de transporte | Bandas | **Banda 1 (`CV_101_01`)** — salida de envasadora de vasos hacia Banda 2 |
| 11 | `TRANSPORTSURFACE(SMALL2)` | Superficie de transporte | Bandas | **Banda 2 (`CV_101_02`)** — banda compartida (vasos y bolsas hacia caja) |
| 12 | `TRANSPORTSURFACE(BIG1)` | Superficie de transporte | Bandas | **Banda 3 (`CV_101_03`)** — evacuación de cajas llenas |
| 13 | `TransportSurface(BIG2)` | Superficie de transporte | Bandas | **Banda 4** — tramo de transporte posterior hacia zona de robot paletizador |
| C1 | `bolsa_llena2` | Permutador de pantalla | Máquina de bolsas *(comp.)* | Visibilidad de bolsa llena (simulación de llenado) |
| C2 | `DisplayChanger(vasos)` | Permutador de pantalla | Máquina de vasos *(comp.)* | Visibilidad de vasos sujetos por la ventosa del recogedor |

---

### 3.3 Listado detallado de sensores virtuales (`21` sensores de colisión)

| Grupo | # | Nombre exacto en NX MCD | Rol en el gemelo digital |
|---|---:|---|---|
| **Enlazados al PLC (OPC DA)** | 1 | `CollisionSensor(salida de bolsas)` | Cuenta bolsas saliendo de la empacadora → `SignalAdapter(salida_bolsas)` → `YS_101_B` |
| **Enlazados al PLC (OPC DA)** | 2 | `CollisionSensor(salida de vasos)` | Cuenta vasos saliendo de la envasadora → `SignalAdapter(salida_vasos)` → `YS_101_V` |
| **Enlazados al PLC (OPC DA)** | 3 | `CollisionSensor(zs2)` | Cuenta productos al final de Banda 2 entrando a caja → `SignalAdapter(zs2)` → `ZS_101_02` |
| **Enlazados al PLC / Bandas** | 4–9 | `CollisionSensor(1)`, `CollisionSensor(2)`, `CollisionSensor(3)`, `CollisionSensor2(1)`, `CollisionSensor2(2)`, `CollisionSensor2(3)` | Sensores fotoeléctricos de tránsito/estación en bandas y máquina; incluyen las detecciones mapeadas a `SignalAdapter(zs1)` (`ZS_101_01`, entre Banda 1 y Banda 2) y `SignalAdapter(salida_cajas)` (`ZS_101_03`, final de Banda 3) |
| **Internos de estación (Vasos)** | 10 | `CollisionSensor(inlleccion)` | Detecta llegada de *hopper* a la estación de llenado de vasos |
| **Internos de estación (Vasos)** | 11 | `tapadora` | Detecta llegada de *hopper* a la estación de tapado de vasos |
| **Internos de estación (Vasos)** | 12 | `posicion de reubicacion` | Detecta llegada de *hopper* a la estación de recogida (*pick & place*) |
| **Internos de estación (Vasos)** | 13 | `CollisionSensor(vasos2)` | Detección interna de presencia de vasos en estación |
| **Auxiliares de simulación NX** | 14–21 | `generar hopper`, `generar hoper2`, `generar vasos`, `eliminar hopper`, `eliminarhopper1`, `elimina hopper2`, `desaparecer vasos sueltos`, `CollisionSensor(sumidero)` | Elementos complementarios exclusivos de simulación virtual en NX MCD para crear instancias periódicas de *hoppers*/vasos y destruir objetos al finalizar su recorrido (*sumidero*) |

---

### 3.4 Juntas cinemáticas (`11` juntas en `Juntas y restricciones`)

| Tipo de junta | Cantidad | Nombres exactos en NX MCD |
|---|---:|---|
| **Junta deslizante** (*Sliding Joint*) | **6** | `bolsa_vacia(1)_SJ(1)`, `eje_Z_ejeX_SJ(1)`, `ejeX_SJ(1)`, `embolsadora(gara)_SJ(1)`, `inllector_SJ(1)`, `tapa_SJ(1)` |
| **Junta acharnelada** (*Hinge Joint*) | **2** | `embolsador(giro_1)_HJ(1)`, `embolsador(giro_2)_HJ(1)` |
| **Junta fija** (*Fixed Joint*) | **3** | `bolsa llena2_FJ(1)`, `eje_Z_FJ(1)`, `vasos esteticos_eje_Z_FJ(1)` |

> Árbol completo de `Sensores y actuadores` en el Navegador de físicas de NX MCD (`36` elementos)  
> ![Árbol de sensores y actuadores en NX MCD](./imagenes/7-arbol-sensores-actuadores-nx.jpg)

> Árbol completo de `Juntas y restricciones` en el Navegador de físicas de NX MCD (`11` juntas)  
> ![Árbol de juntas y restricciones en NX MCD](./imagenes/8-arbol-juntas-restricciones-nx.jpg)

---

## 4. Configuración de Señales y Enlace OPC DA (NX MCD ↔ Studio 5000 Logix Emulate)

La comunicación bidireccional entre el gemelo digital en **Siemens NX MCD** y el controlador virtual **Studio 5000 Logix Emulate (`Emulate 5570 v32.11`, chasis `1756-A10`, `Slot 2`, ruta `AB_VBP-1\2`)** se ejecuta localmente en el **Portátil 1** mediante el protocolo **OPC DA**:

| Parámetro de configuración | Valor verificado en NX MCD |
|---|---|
| Protocolo de señal externa | **OPC DA** |
| Servidor OPC DA (`ProgID`) | **`RSLinx OPC Server`** (*RSLinx Classic*) |
| Anfitrión (*Host*) | `Local` |
| Tiempo de actualización | **`0,100000 s` (`100 ms`)** |
| Modo de recepción de datos | **`Lectura asincrónica`** |
| Tópico OPC / Trayectoria | **`APM.Online`** (pieza propietaria `AMP2.0`) |
| Estado de enlace verificado | **`Conectado`** |

### 4.1 Tabla de las `10` señales mapeadas activas (PLC ↔ NX MCD)

| # | Conexión en NX MCD (`OPC DA.RSLinx OPC Server`) | Señal MCD | Tipo / Ámbito MCD | Dirección | Tag externo PLC (`APM.Online.*`) | Descripción funcional |
|---:|---|---|---|:---:|---|---|
| 1 | `Global_Bolsas_ON_YY_101_B` | `Bolsas_ON` | Entrada / `Global` (`int`) | `←` PLC → NX | `APM.Online.YY_101_B` | Habilita/detiene ciclo de máquina de bolsas |
| 2 | `Global_Vasos_ON_YY_101_V` | `Vasos_ON` | Entrada / `Global` (`int`) | `←` PLC → NX | `APM.Online.YY_101_V` | Habilita/detiene ciclo de envasadora de vasos |
| 3 | `Signalbanda1 (CV1)_BANDA_1_CV_101_01` | `BANDA_1` | Entrada / `Signalbanda1 (CV1)` (`int`) | `←` PLC → NX | `APM.Online.CV_101_01` | Marcha/paro Banda 1 (solo ruta vasos) |
| 4 | `Signalbanda2 (CV2)_Banda2_CV_101_02` | `Banda2` | Entrada / `Signalbanda2 (CV2)` (`int`) | `←` PLC → NX | `APM.Online.CV_101_02` | Marcha/paro Banda 2 compartida |
| 5 | `Signalbandagrande1 (CV3)_banda3_CV_101_03` | `banda3` | Entrada / `Signalbandagrande1 (CV3)` (`int`) | `←` PLC → NX | `APM.Online.CV_101_03` | Marcha/paro Banda 3 (evacuación caja) |
| 6 | `SignalAdapter(salida_bolsas)_bolsas_YS_101_B` | `bolsas` | Salida / `SignalAdapter(salida_bolsas)` (`int`) | `→` NX → PLC | `APM.Online.YS_101_B` | Pulso conteo bolsas saliendo de máquina |
| 7 | `SignalAdapter(salida_vasos)_salida_vasos_YS_101_V` | `salida_vasos` | Salida / `SignalAdapter(salida_vasos)` (`int`) | `→` NX → PLC | `APM.Online.YS_101_V` | Pulso conteo vasos saliendo de máquina |
| 8 | `SignalAdapter(zs1)_zs1_ZS_101_01` | `zs1` | Salida / `SignalAdapter(zs1)` (`int`) | `→` NX → PLC | `APM.Online.ZS_101_01` | Detección en transferencia entre Banda 1 y Banda 2 |
| 9 | `SignalAdapter(zs2)_zs2_ZS_101_02` | `zs2` | Salida / `SignalAdapter(zs2)` (`int`) | `→` NX → PLC | `APM.Online.ZS_101_02` | Pulso conteo productos al final de Banda 2 |
| 10 | `SignalAdapter(salida_cajas)_sensorfinbanda1_ZS_101_03` | `sensorfinbanda1` | Salida / `SignalAdapter(salida_cajas)` (`int`) | `→` NX → PLC | `APM.Online.ZS_101_03` | Detección de caja evacuada al final de Banda 3 |

*(Adicionalmente, en el servidor OPC DA está expuesta la marca externa `APM.Online.GEN_CAJA1` para generación de caja y en MCD existe la señal global auxiliar `Ciclo_Bolsas`.)*

> Árbol de señales globales y adaptadores de señales en NX MCD (`3` señales + `8` adaptadores)  
> ![Señales y adaptadores en NX MCD](./imagenes/9-arbol-senales-adaptadores-nx.jpg)

> Configuración de señal externa OPC DA en NX MCD conectada a `RSLinx OPC Server` (`APM.Online`, `100 ms`)  
> ![Configuración OPC DA en NX MCD](./imagenes/10-configuracion-opcda-rslinx.jpg)

> Mapeo bidireccional activo de las 10 señales entre NX MCD y el controlador virtual en RSLinx OPC Server  
> ![Mapeo de señales OPC DA NX-PLC](./imagenes/11-mapeo-senales-opcda-nx-plc.jpg)

---

## 5. Evidencia de Co-simulación PLC – NX MCD

La siguiente captura muestra la validación en tiempo real en el **Portátil 1** con **Studio 5000 Logix Designer (`Emulate 5570 32.11`, modo `Rem Run`, `RSLinx Classic`)** a la izquierda y el gemelo digital completo de la línea en **Siemens NX MCD (`AMP2.0.prt`)** a la derecha, incluyendo el área de proceso, las dos máquinas funcionales, el sistema de bandas y el robot paletizador al extremo de salida.

> Validación simultánea de Studio 5000 Logix Emulate v32.11 (modo `Rem Run`) y vista panorámica del gemelo digital en NX MCD  
> ![Validación PLC-NX y vista panorámica de línea](./imagenes/12-validacion-plc-nx-panoramica.png)
