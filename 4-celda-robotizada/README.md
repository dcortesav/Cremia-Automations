# Celda Robotizada · ABB RobotStudio

Este documento describe el **diseño, justificación, simulación y comunicación de la celda robotizada**, parte de la línea de producción de yogur.

La celda se desarrolla en **ABB RobotStudio 2025** con **RobotWare 6.16.04** (controlador virtual IRC5). El robot es un **ABB IRB 460_110_240** que toma cajas del final de una banda transportadora y las apila sobre una estiba. La celda se comunica con el SCADA mediante **IoT Gateway (OPC UA)**, **Node-RED local** y **MQTT**.

Con el objetivo de evidenciar el desarrollo técnico, este documento hace referencia a los archivos entregados de la celda robótica.

---

## 1. Descripción General de la Celda

### 1.1 Componentes

| Componente | Descripción | Origen |
|---|---|---|
| Robot | ABB **IRB 460_110_240** (4 ejes, 110 kg de capacidad, 2,4 m de alcance) | Biblioteca ABB de RobotStudio |
| Efector final | **Vacuum gripper** (ventosas) con TCP `TCP_VacuumGripper` | Modelo de terceros (GrabCAD), ver [Referencias](#referencias) |
| Banda | Banda que transporta **una caja** a la vez hasta el final de la banda | Biblioteca ABB de RobotStudio |
| Sensor `DI_sensor` | Detecta la caja al final de la banda | Smart Component propio |
| Estiba | Zona donde el robot apila las cajas una sobre otra | Biblioteca ABB de RobotStudio |
| Cerca perimetral | Calculada según el área de trabajo del robot | Biblioteca ABB de RobotStudio |
| Paros de emergencia (×2) | Uno junto a la banda y otro en la parte posterior de la cerca | Modelo de terceros (GrabCAD), ver [Referencias](#referencias) |
| Columna de luz industrial | Indicación visual del estado de la celda | Modelo de terceros (GrabCAD), ver [Referencias](#referencias) |

> Vista general de la celda\
> ![Vista general de la celda](./imagenes/01-vista-general-celda.png)


> Vista superior (layout)\
> ![Vista superior de la celda](./imagenes/02-vista-superior.png)


### 1.2 Descripción del Proceso

1. El gemelo digital de la línea en **Siemens NX** activa un sensor. Esa señal viaja por MQTT hasta Node-RED, que la escribe en la variable `bSensorCaja` del robot.
2. El robot detecta `bSensorCaja = TRUE`, **genera una caja** en la banda y reinicia la variable a `FALSE`.
3. La caja avanza por la banda hasta el final, donde la detecta el sensor `DI_sensor`.
4. Si el comando **START** está activo (`bStart = TRUE`), el robot ejecuta el ciclo de **pick and place**: recoge la caja con el vacuum gripper y la coloca en la estiba.
5. Las cajas se apilan **una encima de la otra** (3 cajas, 150 mm por nivel). Al completar la pila, `off_caja` se reinicia y el robot espera un nuevo START.

Como las cajas llegan aproximadamente cada **1 minuto**, el robot tiene tiempo de completar el ciclo y volver al lazo principal antes de la siguiente caja, por lo que no se requieren tareas RAPID en paralelo.

> Diagrama del proceso\
> ![Diagrama de proceso](./imagenes/03-diagrama-proceso.png)

---

## 2. Diseño y Justificación de la Celda

### 2.1 Selección del Robot: IRB 460_110_240

| Criterio | Justificación |
|---|---|
| Tipo de aplicación | El IRB 460 es un robot de **4 ejes orientado a paletizado**, adecuado para pick and place de cajas. |
| Área de trabajo | Alcance de **2,4 m**, suficiente para cubrir la banda, la estiba y la altura de apilado en una sola posición de base. |
| Capacidad de carga | 110 kg, con amplio margen frente al peso de las cajas simuladas y de la herramienta. |
| Altura de la celda | Alcanza con holgura el nivel superior de la pila, sin posturas límite. |
| Cinemática | Las trayectorias en vertical (aproximación, descenso, ascenso) son sencillas de programar con `MoveL` y offsets. |

### 2.2 Disposición (Layout)

La banda y la estiba se ubican dentro del alcance del robot, de modo que este gira entre el punto de recogida y el de colocación sin pasar por zonas fuera de alcance. Los targets de la simulación se definen en dos *work objects*:

| Work object | Uso |
|---|---|
| `WO_Pick` | Sistema de coordenadas en el punto de recogida (final de banda) |
| `WO_Place` | Sistema de coordenadas en la estiba |
| `wobj0` | Base del robot (posición `HOME`) |

### 2.3 Efector Final

Se utiliza un **vacuum gripper** (ventosas) accionado por la señal digital `DO_ventosa`. Al activarla, la caja queda sujeta; al desactivarla, se suelta. En la simulación esto se resuelve con un Smart Component (`Attacher` / `Detacher`).


### 2.4 Señales de E/S

| Señal | Tipo | Función |
|---|---|---|
| `DO_caja` | Salida digital | Activa el *Source* que genera una caja en la banda |
| `DI_sensor` | Entrada digital | Caja presente al final de la banda |
| `DO_ventosa` | Salida digital | Activa/desactiva el vacío del gripper |


---

## 3. Análisis de Alternativas

### 3.1 Alternativa de robot: IRB 140 vs. IRB 460

| Criterio | IRB 140 | **IRB 460 (seleccionado)** |
|---|---|---|
| Ejes | 6 | 4 |
| Área de trabajo | Menor | **Mayor (2,4 m de alcance)** |
| Alcance a la altura de la celda | Más limitado para el nivel superior de la pila | **Llega con holgura** |
| Riesgo de trayectorias imposibles | Mayor (singularidades y límites de ejes con una celda de este tamaño) | **Menor** |
| Orientación a paletizado | General | **Específico para paletizado** |

**Decisión:** se consideró el IRB 140, pero se eligió el **IRB 460** porque ofrece mayor área de trabajo, alcanza mejor la altura de la celda y es menos propenso a generar trayectorias inalcanzables o problemas de configuración durante la programación.

### 3.2 Alternativa de patrón: apilar vs. colocar lado a lado

| Criterio | Colocar lado a lado | **Apilar verticalmente (seleccionado)** |
|---|---|---|
| Programación | Offsets en X e Y | **Offset solo en Z** |
| Ocupación de superficie | Mayor | **Menor** |
| Claridad de la demostración | Menor | **Ilustra mejor el apilado** |

**Decisión:** se evaluó colocar las cajas una al lado de la otra, pero se eligió **apilarlas verticalmente** porque ilustra mejor el proceso de paletizado y es más sencillo de programar y de verificar (un único offset en Z de 150 mm por caja).

---

## 4. Simulación Funcional en RobotStudio

### 4.1 Configuración del Sistema

| Parámetro | Valor |
|---|---|
| Versión de RobotStudio | 2025 |
| RobotWare | 6.16.04 |
| Controlador | IRC5 virtual (`Controlador_Pick_Place_1`) |
| Opción adicional | 616-1 PC Interface (necesaria para el IoT Gateway) |
| Modo de operación | Automático |

### 4.2 Secuencia de Simulación

| Paso | Evento | Resultado esperado |
|---|---|---|
| 1 | Robot en `HOME`, `bStart = FALSE` | `nEstado = 2`, robot en reposo |
| 2 | NX activa `sensorCaja` | Se crea **una** caja en la banda |
| 3 | La caja llega al final de la banda | `DI_sensor = 1` |
| 4 | `bStart = TRUE` | El robot ejecuta pick and place |
| 5 | Ventosa activa en el pick, se suelta en el place | La caja queda en la estiba |
| 6 | Repetir 3 veces | Pila de 3 cajas, `off_caja` se reinicia a 0 |
| 7 | STOP durante un movimiento | El robot frena en el aire |
| 8 | START de nuevo | El robot continúa el path desde donde quedó |

### 4.3 Tiempo de Ciclo

| Medición | Valor |
|---|---|
| Tiempo de un ciclo pick and place | 12 s |
| Intervalo entre cajas (NX) | ≈ 1 min |

El tiempo de ciclo es muy inferior al intervalo de llegada de cajas, por lo que el robot siempre está disponible cuando llega la siguiente caja.


---

## 5. Programa RAPID

### 5.1 Estructura

| Elemento | Función |
|---|---|
| `main` | Va a `HOME`, conecta la interrupción de paro y entra al lazo principal |
| `trapStop` | Rutina de interrupción: frena el robot y espera el START para reanudar |
| `create_box` | Pulsa `DO_caja` para generar una caja en la banda |
| `PathCaja` | Ejecuta pick, place, cuenta el ciclo y controla el fin de la pila |
| `Path_PICK` | Trayectoria de recogida en el final de la banda |
| `Path_PLACE` | Trayectoria de colocación con offset en Z según `off_caja` |

### 5.2 Variables Expuestas a Node-RED

| Variable | Tipo | Dirección | Significado |
|---|---|---|---|
| `bStart` | `PERS bool` | Node-RED → Robot | `TRUE` = marcha, `FALSE` = paro |
| `bSensorCaja` | `PERS bool` | Node-RED → Robot | Pulso de NX: crear una caja |
| `nEstado` | `PERS num` | Robot → Node-RED | `0` Reposo · `1` Operando · `2` Parado |
| `nCiclos` | `PERS num` | Robot → Node-RED | Cajas paletizadas |


Se utilizan variables `PERS` porque el IoT Gateway las expone como nodos OPC UA y conservan su valor entre ejecuciones.

### 5.3 Lógica Principal

```text
Inicio → ir a HOME → conectar interrupción sobre bStart
Lazo infinito:
    si bSensorCaja = TRUE  → crear caja y bajar bSensorCaja a FALSE
    si bStart = TRUE       → nEstado = 1
                              si DI_sensor = 1 → PathCaja
    si no                  → nEstado = 2 y esperar
```

### 5.4 Parada Inmediata y Reanudación

Para que el STOP detenga el robot **a mitad de una trayectoria** y no solo al final del ciclo, se usa una interrupción sobre `bStart`:

- `IPers bStart, intStop;` dispara la rutina `trapStop` cada vez que `bStart` cambia de valor.
- Si `bStart = FALSE`, `StopMove` frena el robot en el punto actual y la rutina espera `bStart = TRUE`.
- Al llegar el START, `StartMove` **continúa la trayectoria desde donde quedó**, sin reiniciar el ciclo.
- La ventosa no se modifica durante la parada: si el robot lleva una caja, **no la suelta**.
- Al completar la pila, el cambio de `bStart` hecho por el propio robot se protege con `ISleep` / `IWatch` para no disparar la interrupción.

---

## 6. Conexión con Node-RED

### 6.1 Arquitectura de la Conexión

La celda se conecta al SCADA por una cadena de cuatro capas:

```text
RobotStudio (RAPID, PERS) → IoT Gateway (servidor OPC UA) → Node-RED local → Broker MQTT → SCADA (Portátil 3)
```

| Capa | Tecnología | Responsabilidad |
|---|---|---|
| Controlador | RobotStudio + RobotWare 6.16.04 | Ejecuta el RAPID y mantiene las variables `PERS` |
| Gateway | **IoT Data Gateway** | Expone las variables y señales como nodos **OPC UA** |
| Intermediario | **Node-RED** (`node-red-contrib-opcua`) | Traduce entre OPC UA y MQTT |
| Mensajería | **MQTT** | Intercambio de datos y comandos con el SCADA y con NX |

Node-RED no controla el robot directamente: **lee** variables por OPC UA y las **publica** en MQTT, y **recibe** comandos por MQTT y los **escribe** en variables del robot.


### 6.2 Configuración del IoT Gateway

| Parámetro | Valor |
|---|---|
| Controlador | `Controlador_Pick_Place_1` (nodo OPC UA `DESTOP_Controlador_Pick_Place`) |
| Endpoint OPC UA | `opc.tcp://localhost:61510` |
| Seguridad | Ninguna (entorno de pruebas) |
| Ruta de variables | `ns=3;s=DESTOP_Controlador_Pick_Place/RAPID/T_ROB1/Module1/<variable>` |


### 6.3 Flujo de Node-RED del Portátil 2

El flujo se organiza en tres bloques:

| Bloque | Nodos | Función |
|---|---|---|
| **Comandos de marcha/paro** | `mqtt in` (SCADA START / SCADA STOP) → `OPC UA Item` (`bStart`, `bStop`) → `OPC UA Client` (*Escribir*) | Reciben el comando del SCADA y escriben `bStart` , `bStop` en el robot |
| **Señal del sensor de NX** | `mqtt in` (sensor caja) → `function` → `OPC UA Item` (`bSensorCaja`) → *Escribir* | Cada activación del sensor de NX escribe `bSensorCaja = true` y genera una caja |
| **Lectura de estado** | `OPC UA Item` (`nEstado`, `nCiclos`) → `OPC UA Client` (lectura activa) → `mqtt out` (Publicar) | Leen el estado y los ciclos del robot y los publican por MQTT |

El nodo `OPC UA Client` en modo *Write* es compartido por todos los comandos; los nodos `OPC UA Item` definen qué variable se escribe y de qué tipo.

> Flujo de Node-RED (Portátil 2)\
> ![Flujo Node-RED](./imagenes/12-flujo-node-red.png)


### 6.4 Tópicos MQTT

```text
G1amp/
└── NX-robot_Studio/
    ├── plc/      → señales de NX (incluye el sensor de caja)
    ├── robot/    → señales del robot ABB
    └── scada/    → comandos del SCADA hacia la planta
```

**Robot → SCADA (publicación)**

| Tópico | Variable RAPID | Interpretación |
|---|---|---|
| `…/robot/nEstado` | `nEstado` | `0` Reposo · `1` Operando · `2` Parado |
| `…/robot/nCiclos` | `nCiclos` | Cajas paletizadas |

**SCADA y NX → Robot (recepción)**

| Tópico | Variable RAPID | Efecto |
|---|---|---|
| `…/scada/start_robot` | `bStart = TRUE` | El robot arranca o reanuda la trayectoria |
| `…/scada/stop_robot` | `bStart = FALSE` | El robot frena inmediatamente |
| `/NX-out/CV_3/final_de_carrera` | `bSensorCaja = TRUE` | Se genera una caja en la banda |


---

## 7. Seguridad de la Celda

La celda se diseñó tomando como referencia la normativa de seguridad en robótica industrial (**ISO 10218-1/-2**) .

### 7.1 Medidas Implementadas

| Medida | Descripción | Norma de referencia |
|---|---|---|
| **Cerca perimetral** | Dimensionada a partir del área de trabajo del robot, para impedir el acceso a la zona de movimiento. | ISO 10218-2:2025, apartado 5.8 |
| **Paro de emergencia en la banda** | Pulsador ubicado cerca de la banda, en el punto donde se interactúa con la celda. | ISO 10218-2:2025, apartado 5.6 |
| **Paro de emergencia posterior** | Segundo pulsador ubicado en la parte posterior de la cerca. | ISO 10218-2:2025, apartado 5.6 |
| **Columna de luz industrial** | Señalización visual del estado operativo de la celda. | ISO 10218-2:2025, apartado 5.7.4 |
| **STOP por software** | Comando de parada normal que detiene el robot durante su trayectoria y permite reanudar la operación. | ISO 10218-1:2025, apartado 5.4.4 |



### 7.2 Alcance en la Simulación

En RobotStudio, la cerca, los paros de emergencia y la columna de luz están modelados como **elementos 3D**. La parada que se demuestra funcionalmente es el **STOP por software**, que frena el robot en el aire con `StopMove`. Los circuitos de seguridad cableados (relé o PLC de seguridad, redundancia y monitoreo) **no se implementan en hardware** y se justifican a nivel de diseño.

---

## 8. Análisis de Riesgos y Medidas de Mitigación

La valoración es **cualitativa** (Alta / Media / Baja) y se presenta como propuesta de diseño.

| N.º | Peligro | Causa / Situación | Riesgo | Medida de mitigación | Riesgo residual |
|---|---|---|---|---|---|
| R1 | Impacto o aplastamiento por el robot | Persona dentro del área de trabajo con el robot en movimiento | Alto | Cerca perimetral dimensionada según el área de trabajo; paros de emergencia en dos puntos | Bajo |
| R2 | Movimiento inesperado | Arranque sin intención del operador | Alto | El robot solo opera con `bStart = TRUE`; el START es una acción explícita desde el SCADA | Bajo |
| R3 | Imposibilidad de detener el robot a tiempo | Parada solo al final del ciclo | Medio | Interrupción (`trapStop`) con `StopMove`: parada inmediata y reanudación sin reiniciar el ciclo | Bajo |
| R4 | Caída de la caja | Pérdida de vacío o parada con carga | Medio | La ventosa se mantiene activa durante la parada; velocidad reducida en el descenso (`v500`) y espera de 1 s tras activar el vacío | Bajo |
| R5 | Colisión con la estiba, banda o cerca | Offsets o targets incorrectos | Medio | Verificación de alcance y colisiones en RobotStudio; límite de pila (450 mm) con reinicio de `off_caja` | Bajo |
| R6 | Acumulación de cajas en la banda | Llegada de varias cajas antes de que el robot las retire | Bajo | Una sola caja por activación del sensor de NX; el intervalo (≈ 1 min) supera ampliamente el tiempo de ciclo | Bajo |
| R7 | Pérdida de comunicación con el SCADA | Falla de red, broker o Node-RED | Medio | El robot mantiene su lógica local; el SCADA detecta la pérdida por antigüedad de la señal (alarma `COMM_ROBOT`) | Bajo |
| R8 | Comando erróneo desde la red | Escritura accidental de variables por OPC UA/MQTT | Medio | Solo se exponen las variables necesarias; el broker público es solo de pruebas (ver limitaciones) | Medio |
| R9 | Operador no percibe el estado | Falta de señalización | Medio | Columna de luz industrial; `nEstado` visible en el SCADA | Bajo |


---

## 9. Validación Funcional

La validación se ejecuta con la celda en funcionamiento en RobotStudio y la cadena completa de comunicación (IoT Gateway, Node-RED y MQTT).

En el siguiente enlace puede consultar el video de la demostración: [Comunicación y demostración](https://www.youtube.com/watch?v=_JvKInlcccY).

---

## 10. Limitaciones y Trabajo Futuro

| Limitación actual | Mejora propuesta |
|---|---|
| Los paros de emergencia y la cerca son elementos visuales, sin circuito de seguridad | Integrar un relé o PLC de seguridad con entradas `diParo` y `diPuerta` y monitoreo en RAPID |
| Una sola pila de 3 cajas en un único punto de la estiba | Ampliar a patrones de varias columnas y capas con offsets en X e Y |
| La variable `bStop` no se utiliza | Eliminarla o usarla para un rearme explícito tras una parada de emergencia |
| Una sola caja por vez | Añadir una cola de cajas en la banda con control de acumulación |

---

## 11. Archivos Entregados

```text
4-celda-robotizada/
├── README.md                        # Este documento
├── imagenes/                        # Capturas y diagramas referenciados
├── robotstudio/
│   ├── celda.rspag                  # Pack&Go de la estación
│   └── module1.mod                  # Módulo RAPID exportado
└── node-red/
    └── portatil-2.json              # Flujo exportado de Node-RED
```

---

## 12. Comentarios Finales

La celda R-501 integra un robot **IRB 460** que apila cajas con un **vacuum gripper**, alimentado por la señal de un sensor del gemelo digital de NX, con **parada inmediata y reanudación** del movimiento y un conjunto de medidas de seguridad (cerca, paros de emergencia y columna de luz) basado en la normativa. La arquitectura de comunicación por capas (**RAPID → IoT Gateway → OPC UA → Node-RED → MQTT**) permite integrar la celda al SCADA central sin modificar la lógica del robot.

---

## Referencias

**Normas**

- **ISO 10218-1:2011** — *Robots and robotic devices — Safety requirements for industrial robots — Part 1: Robots.*
- **ISO 10218-2:2011** — *Robots and robotic devices — Safety requirements for industrial robots — Part 2: Robot systems and integration.*

**Software y documentación técnica**

- **ABB RobotStudio / RobotWare** — https://new.abb.com/products/robotics/software-and-digital/robotstudio
- **ABB IRB 460** — modelo 3D y datos técnicos de la biblioteca de ABB (ABB Library de RobotStudio).
- **ABB RAPID** — *Technical reference manual: RAPID Instructions, Functions and Data types* (instrucciones `StopMove`, `StartMove`, `IPers`, `ISleep`, `IWatch`).
- **Node-RED** — https://nodered.org/docs
- **node-red-contrib-opcua** — https://flows.nodered.org/node/node-red-contrib-opcua
- **OPC Foundation** — https://opcfoundation.org
- **MQTT** — https://mqtt.org

**Modelos de terceros (no son de autoría propia)**

- **Vacuum robotic gripper** — modelo 3D descargado de GrabCAD. Enlace: `https://grabcad.com/library/vacuum-robotic-gripper-1` · Fecha de descarga: `08/12/2026`.

- **Botón de parada de emergencia (22 mm)** — modelo 3D descargado de GrabCAD. Enlace: `https://grabcad.com/library/tokckybl-22mm-1no-1nc-red-emergency-stop-button-1` · Fecha de descarga: `08/12/2026`.

- **Torre de señalización industrial SB2-3011** — modelo 3D descargado de GrabCAD. Enlace: `https://grabcad.com/library/torre-de-sinalizacao-sb2-3011-1/details?folder_id=10031088` · Fecha de descarga: `08/12/2026`.
- **ABB IRB 460** — modelo de la biblioteca ABB incluida en RobotStudio (© ABB).

