# Preguntas y respuestas sobre la celda robotizada R-501

Respuestas preparadas para las objeciones más probables en la evaluación. Complementan la [justificación técnica y económica de R-501](Justificacion_Celda_Robotizada_R501.md) y fueron la sección 5 de ese análisis.

## P1. Si R-501 no se compra en este proyecto, ¿para qué gastar 120 horas de ingeniería en diseñarla (1.3.4) y simularla en RobotStudio (1.7.2)?

Esas 120 horas no son todas para el robot. Los paquetes 1.3.4 (60 h) y 1.7.2 (60 h) cubren sobre todo la estación manual que sí se instala: la mesa MA-501, el análisis de riesgos de U8 y la simulación del envasado en Tecnomatix. Reservar el espacio de R-501 y validar su alcance en RobotStudio toma solo unas decenas de horas, menos de COP 3 millones de los COP 333,7 millones de la ingeniería.

No hacer esa reserva hoy saldría más caro después. Habría que reubicar tableros, cortar o desviar bandas, ampliar el conmutador de red, cambiar la lógica base del PLC-01 y parar la planta otra vez.

Con la validación en RobotStudio, la celda queda lista para comprar (*ready-to-procure*). Además, la simulación respalda con números la decisión de diferir la compra.

## P2. ¿Por qué un robot industrial con vallado (ABB IRB 460, ISO 10218-1/-2) y no un robot colaborativo (cobot, ISO/TS 15066), que se ahorra el vallado?

Por tres restricciones concretas, físicas y normativas:

1. **Carga útil y momento de inercia.** Una canasta de 120 bolsas YB-200 pesa ~26,8 kg; con la herramienta de fin de brazo, cerca de 29 kg. La mayoría de los cobots industriales cargan de 5 a 20 kg. Los modelos pesados de 25–30 kg cuestan lo mismo que un paletizador dedicado y son menos rígidos y más lentos.
2. **Límites biomecánicos de ISO/TS 15066.** En modo colaborativo sin resguardos (*Power and Force Limiting*), mover una masa de ~27 kg obliga a bajar mucho la velocidad lineal del brazo. Se pierde la ventaja de cadencia que se necesitaría al crecer a 3–4 lotes/día.
3. **Higiene y ambiente húmedo.** En la zona de lavado de una planta de alimentos conviene un robot industrial con la protección IP adecuada y un vallado perimetral lavable PL d. El vallado protege al operador de salpicaduras y protege la celda de los golpes del estibador y del agua de limpieza.

## P3. Mover a mano canastas de ~27 kg y una caja cada 39 s, ¿no es un riesgo ergonómico inaceptable según las normas de SST?

El riesgo ergonómico no depende solo del peso: también cuentan la frecuencia y el tiempo total de exposición. Con 2 lotes/día:

- **Bolsas (YB-200).** Salen solo 26 canastas por lote, una cada 4,8 min efectivos durante 124 min. Se apilan en una estiba baja sobre plataforma rodante o transpaleta, a la altura de la banda CV-501, sin levantar nada por encima de los hombros.
- **Vasos (YV-150 y YV-300).** Las cajas pesan solo 4,0 kg y 6,2 kg, muy por debajo del límite de referencia para carga manual: 25 kg en levantamiento ideal, según las guías de SST y NIOSH. La mesa acumuladora MA-501 guarda 2 min de producto a una altura cómoda (~850–900 mm) y evita posturas forzadas.
- **Si una auditoría de SST pidiera reducir aún más el esfuerzo** con las canastas de YB-200, bastaría un apilador o elevador neumático de canastas, o una mesa de tijera. Cuesta menos de COP 10 millones, frente a los COP 210 millones de R-501.

## P4. ¿Cómo cumple R-501 con la norma sanitaria (Resolución 2674 de 2013)? ¿Y cómo la afecta la altitud de Guasca (2.600 msnm)?

**Inocuidad.**

- En U8 no hay producto abierto. El robot solo manipula empaque secundario: bolsas selladas dentro de canastas y cajas cerradas de vasos, ya revisados por CK-401/402 y ZS-403.
- Por eso no necesita acero 316L en contacto con el alimento ni limpieza CIP ácida o alcalina.
- Aun así, el diseño usa materiales lavables, lubricante grado alimentario NSF H1 en las articulaciones, ventosas de silicona grado alimentario y aire comprimido filtrado, sin aceite ni humedad.

**Altitud (2.600 msnm, ~74 kPa).** La menor presión atmosférica reduce cerca de un 27 % el vacío que se puede lograr. Es el mismo tipo de verificación que se hizo con el NPSH de la bomba P-101 en U1. El diseño del paquete 1.3.4 lo compensa con ventosas más grandes o en mayor número y con generadores de vacío multietapa de alto caudal. Así las cajas no se sueltan, aunque estén húmedas por condensación.

## P5. ¿Qué deja de hacer La Hacienda si invierte esos COP 210 millones en R-501?

Deja de invertir en capacidad de proceso, que es su verdadera restricción: la unidad U3, porque el tanque T-301 queda ocupado las 24 h con dos lotes.

Gastar COP 210 millones en paletizar un flujo que hoy maneja un solo operario en medio turno produce **0 litros más de yogur** y **0 pesos de ahorro en nómina**. Además le quita **COP 144,9 millones** al VPN y deja el proyecto casi en pérdida, con el equilibrio en el 98,0 %.

En una expansión futura, ese mismo dinero rinde mucho más si primero se invierte en capacidad de fermentación (un segundo tanque de proceso) y solo después en robotizar el final de la línea.

## P6. Cuando la planta llegue a 3–4 lotes/día y decida comprar R-501, ¿cómo se instala sin detener la producción?

Gracias a las reservas que deja este proyecto, la instalación no requiere una parada larga:

1. **Obra civil y mecánica en paralelo.** La huella de 3,8 m × 3,4 m junto a CF-501 ya queda libre. El anclaje del IRB 460, el vallado y las cortinas de luz se montan fuera del horario de envasado: antes de las 10:30 o después de las 17:30.
2. **La interfaz eléctrica y de OT ya existe.** El tablero de envasado tiene un 20 % de reserva y las 3 DI asignadas (ZS-501, puerta y paro de emergencia). El conmutador Stratix 5700 tiene reservado el puerto del nodo #20 EtherNet/IP.
3. **El software es abierto y de la planta.** La Hacienda tiene incluida la licencia perpetua de Studio 5000 (rubro 20). Con ella se habilita en el PLC-01 la subrutina de la celda, probada antes en RobotStudio y en el gemelo digital. La salida de CV-501 se empalma moviendo MA-501 en una ventana del domingo (después de las 10:30), sin afectar el programa semanal de lotes.
