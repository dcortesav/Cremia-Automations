# Línea 2 – Queso Campesino

Documentación de ingeniería de la línea 2 (queso campesino): queso fresco no madurado, prensado y salado. Reúne el P&ID, el proceso y sus parámetros, el análisis del cuello de botella, el modelo ISA-88, el VSM con indicadores, la información para MES y ERP, y la planeación (EDT, presupuesto y análisis económico).

**Proyecto Integrador APM 2026-2S** · Automatización de Procesos de Manufactura – UNAL
**Responsables línea 2:** Cristian S. Hoyos P. · José Andrés Zapata P.
**Referencias de producto:** QC-250 (cuña de 250 g), QC-1K (bloque de 1 kg) y QC-3K (bloque de 3 kg).
**Lote base:** 5.000 L de leche por tina → 666,7 kg de queso campesino.

## Contenido

| Carpeta | Documento | Contenido |
|---|---|---|
| [`diagramas-de-instrumentacion/`](diagramas-de-instrumentacion) | [`pid-queso.md`](diagramas-de-instrumentacion/pid-queso.md) | P&ID (ANSI/ISA-5.1): equipos, índice de 34 instrumentos y lazos de control; plano vectorial `pid-queso.svg` |
| [`diagramas-de-proceso/`](diagramas-de-proceso) | [`proceso-queso-campesino.md`](diagramas-de-proceso/proceso-queso-campesino.md) | Proceso: materia prima, maquinaria, secuencia, DOP, cursograma, EDT de producción, PCC y recursos compartidos |
| | [`receta-y-parametros-queso.md`](diagramas-de-proceso/receta-y-parametros-queso.md) | Receta, dosificación y parámetros de proceso por referencia |
| | [`cuello-de-botella-queso.md`](diagramas-de-proceso/cuello-de-botella-queso.md) | Análisis de capacidad y propuesta de mejora (antes/después) |
| [`gestion-de-la-informacion/`](gestion-de-la-informacion) | [`informacion-mes-erp-queso.md`](gestion-de-la-informacion/informacion-mes-erp-queso.md) | Necesidades de información de la línea y su relación con MES y ERP según ISA-95 |
| [`modelos-isa/`](modelos-isa) | [`modelo-isa88-queso.md`](modelos-isa/modelo-isa88-queso.md) | Modelo físico, modelo procedimental y recetas según ANSI/ISA-88 |
| [`planeacion/`](planeacion) | [`edt-proceso-queso.md`](planeacion/edt-proceso-queso.md) | EDT/WBS de proyecto (PMBOK): entregables, paquetes de trabajo y horas |
| | [`presupuesto-linea-queso.md`](planeacion/presupuesto-linea-queso.md) | Inversión estimada (equipos, software, montaje) |
| | [`analisis-economico-linea-queso.md`](planeacion/analisis-economico-linea-queso.md) | Flujo de caja e indicadores (VPN, TIR, recuperación, B/C) |
| [`vsm-e-indicadores/`](vsm-e-indicadores) | [`vsm-e-indicadores-queso.md`](vsm-e-indicadores/vsm-e-indicadores-queso.md) | VSM actual y propuesto e indicadores (takt, MLT, OEE, WIP); mapas `vsm-queso-actual.svg` y `vsm-queso-propuesto.svg` |

> **Nota sobre los dos "EDT":** `proceso-queso-campesino.md` §8 es el *EDT de producción* (desglose del proceso por etapas); `planeacion/edt-proceso-queso.md` es la *EDT/WBS del proyecto* (entregables y horas, PMBOK). Son documentos distintos y complementarios.

> **Nota:** los parámetros de proceso provienen de la búsqueda y el análisis del sector lácteo. Constituyen la propuesta inicial de ingeniería del estudio exploratorio de la línea 2.
