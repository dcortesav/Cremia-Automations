# Módulo 2 · Gestión y Evaluación de la Producción

Entregables de la línea de yogur. Los documentos de este repositorio son la versión vigente (noviembre de 2026).

| Entregable | Documento |
| --- | --- |
| Tiempos y capacidades: estado actual y estado propuesto | [`Insumo - Tiempos y capacidades de la línea de yogur.md`](Insumo%20-%20Tiempos%20y%20capacidades%20de%20la%20l%C3%ADnea%20de%20yogur.md) |
| VSM del estado actual e indicadores (takt time, throughput, MLT, OEE) | [`VSM del estado actual e indicadores - Línea de yogur.md`](VSM%20del%20estado%20actual%20e%20indicadores%20-%20L%C3%ADnea%20de%20yogur.md) |
| VSM del estado propuesto e indicadores | [`VSM del estado propuesto e indicadores - Línea de yogur.md`](VSM%20del%20estado%20propuesto%20e%20indicadores%20-%20L%C3%ADnea%20de%20yogur.md) |
| Necesidades de información y funciones del MES y del ERP | [`Necesidades de información y relación con MES y ERP - Línea de yogur.md`](Necesidades%20de%20informaci%C3%B3n%20y%20relaci%C3%B3n%20con%20MES%20y%20ERP%20-%20L%C3%ADnea%20de%20yogur.md) |
| Simulación en Tecnomatix Plant Simulation (resultados, modelos `.spp` y sensibilidad) | [`Simulacion_Tecnomatix_Resultados.md`](Simulacion_Tecnomatix_Resultados.md) · [`simulacion-tecnomatix`](simulacion-tecnomatix) |

## Indicadores

| Indicador | Estado actual | Estado propuesto |
| --- | --- | --- |
| Takt time | 9,9 s por bolsa conforme | 3,9 s por unidad conforme en el envasado |
| Throughput | 2.898 bolsas conformes por día (3.052 llenadas) | 6.505 unidades conformes por día |
| Tiempo estándar por lote | 601,3 min | ≈ 563 min |
| Tiempo de entrega | ≈ 27 h | ≈ 19,6 h en promedio (10,1 h el lote 1 y 29,2 h el lote 2) |
| Cuello de botella | Preparación del yogur: 391 min y el tanque ocupado toda la noche | Tanque de proceso ocupado las 24 h con dos lotes |
| Producto no conforme | 5,06 % | 1,5 % o menos |
| OEE de la empacadora | ≈ 65 %: disponibilidad 90 %, rendimiento 76 % y calidad 94,9 % | Meta de 82 % |

Los diagramas de bloques y de flujo del estado actual están en [`imagenes`](imagenes); el cursograma y el P&ID del estado actual están en Mermaid dentro del documento de tiempos y capacidades. La investigación de la línea de queso campesino está en [`0-estado-del-arte/queso`](../0-estado-del-arte/queso).
