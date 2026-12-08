# Módulo 6 · PLC – Studio 5000 Logix Emulate y GRAFCET (Portátil 1)

Diseño secuencial **GRAFCET (IEC 60848)**, traducción paso a paso a lógica **Ladder (LD)** en **Rockwell Studio 5000 Logix Designer / Emulate 5570 v32.11**, diccionario completo de tags e integración **PLC ↔ Siemens NX MCD (OPC DA) ↔ Node-RED / SCADA (EtherNet/IP y MQTT)** para la línea de yogur de la planta **La Hacienda Productos Alimenticios** (*Cremia Automations*, APM 2026-2).

## Contenido de la carpeta

| Archivo / Carpeta | Descripción |
|---|---|
| [`plc-logix-emulate.md`](plc-logix-emulate.md) | Documentación técnica completa del Módulo 6: arquitectura del PLC virtual, Macro-GRAFCET de la línea, GRAFCET funcional (IEC 60848) de la zona de envasado/empacado y 3 bandas, traducción paso a paso renglón por renglón del Ladder final (`21` rungs), diccionario de los `28` tags, correspondencia con los `13` tópicos MQTT y evidencias de validación PLC–NX. |
| [`NX_final.pdf`](NX_final.pdf) | Exportación vectorial oficial desde Studio 5000 Logix Designer de la rutina definitiva `MainRoutine` (`taller_01:MainTask:MainProgram`, `21` rungs, `APM_NX.ACD`). |
| [`imagenes/`](imagenes) | Capturas en alta resolución de las dos páginas del Ladder definitivo (`NX_final.pdf`), iteración inicial de pruebas (`ladder_de_pruebas_nx.pdf`), mapeo OPC DA y validación en línea (`Rem Run`) junto a Siemens NX MCD. |
