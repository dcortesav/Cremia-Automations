"""Genera el libro de Excel del presupuesto de la propuesta de la línea de yogur.

El libro toma los supuestos de herramientas/parametros.yaml y repite con fórmulas de Excel los
cálculos de herramientas/modelo.py (inversión, ingeniería, producción, costos de operación, flujo
de caja, indicadores, sensibilidad, crédito y pagos por hitos). Las celdas azules son supuestos;
las negras, fórmulas de la misma hoja; las verdes, vínculos a otra hoja. Si cambia un supuesto,
todo el libro se recalcula.

La fuente oficial de las cifras sigue siendo parametros.yaml: para cambiar la propuesta se edita
el YAML y se vuelve a generar el libro. Para revisar que el libro coincide con el modelo, se abre
en Excel (que recalcula al abrir) o se ejecuta con --verificar sobre un libro ya recalculado.

Uso:
  .venv\\Scripts\\python.exe -X utf8 herramientas\\generar_excel.py
  .venv\\Scripts\\python.exe -X utf8 herramientas\\generar_excel.py --verificar
"""
from __future__ import annotations

import sys
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as col

sys.path.insert(0, str(Path(__file__).resolve().parent))
import modelo  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "3-planeacion-y-evaluacion-del-proyecto" / "Presupuesto_TDI_Yogur.xlsx"

# --------------------------------------------------------------------------- estilo
FUENTE = "Arial"
AZUL, NEGRO, VERDE, BLANCO = "0000FF", "000000", "008000", "FFFFFF"
F_TITULO = Font(name=FUENTE, size=14, bold=True, color=NEGRO)
F_SUB = Font(name=FUENTE, size=11, bold=True, color=NEGRO)
F_NOTA = Font(name=FUENTE, size=9, italic=True, color="595959")
F_TEXTO = Font(name=FUENTE, size=10)
RELLENO_ENC = PatternFill("solid", fgColor="95B3D7")   # azul claro clásico de Excel (Énfasis 1, claro 40 %)
RELLENO_TOTAL = PatternFill("solid", fgColor="D9E1F2")
RELLENO_CLAVE = PatternFill("solid", fgColor="FFF2CC")
RELLENO_SECCION = PatternFill("solid", fgColor="F2F2F2")
LINEA = Side(style="thin", color="BFBFBF")
BORDE = Border(top=LINEA, bottom=LINEA, left=LINEA, right=LINEA)

MM = '#,##0.0;(#,##0.0);"-"'          # millones de COP, un decimal
MM2 = '#,##0.00;(#,##0.00);"-"'
N0 = '#,##0;(#,##0);"-"'
N1 = '#,##0.0;(#,##0.0);"-"'
P0 = '0%;(0%);"-"'
P1 = '0.0%;(0.0%);"-"'
P2 = '0.00%;(0.00%);"-"'
F2 = '0.00'
ANOS = '0.0 "años"'


Q3 = '#,##0.0##;(#,##0.0##);"-"'   # cantidades de receta (hasta tres decimales)

# insumos con precio fijo: clave de parametros.yaml, nombre, unidad del precio
INSUMOS = [
    ("leche_litro", "Leche cruda", "COP/L"),
    ("leche_polvo_kg", "Leche en polvo descremada", "COP/kg"),
    ("azucar_kg", "Azúcar", "COP/kg"),
    ("estabilizante_kg", "Estabilizante", "COP/kg"),
    ("cultivo_sobre", "Cultivo láctico", "COP/sobre"),
    ("saborizante_kg", "Saborizante", "COP/kg"),
    ("colorante_kg", "Colorante", "COP/kg"),
    ("preparado_mora_kg", "Preparado de mora", "COP/kg"),
    ("trozos_melocoton_kg", "Trozos de melocotón", "COP/kg"),
]

# notas para la columna «Nota» de la hoja Supuestos (por clave de parametros.yaml)
NOTAS = {
    "propuesta.litros_leche_lote": "Capacidad útil de la línea",
    "insumos.leche_litro": "Compra de leche bajo la Resolución 017 de 2012",
    "insumos.cultivo_sobre": "Un sobre por lote",
    "insumos.preparado_mora_kg": "Solo en el vaso de 150 ml",
    "insumos.trozos_melocoton_kg": "Solo en el vaso de 300 ml",
    "estado_actual.costo_variable_bolsa": "Dato del caso; hoy no se usa leche en polvo",
    "propuesta.no_conforme": "La automatización baja el desperdicio de 5,06 % a 1,5 %",
    "general.domingos": "Turno corto para envasar el lote del sábado",
    "general.tasa_cambio_cop_usd": "Para pasar a pesos la licencia de Studio 5000",
    "estado_actual.lotes_dia": "Estudio de tiempos (Grimaldo et al., 2015)",
    "estado_actual.operarios": "Estudio de tiempos (Grimaldo et al., 2015)",
    "estado_actual.bolsas_llenadas_lote": "Dato del caso",
    "estado_actual.no_conforme": "Estudio de tiempos (Grimaldo et al., 2015)",
    "propuesta.operarios": "Se suma uno para el segundo lote; no hay despidos",
    "personal.horas_extra_y_disponibilidad": "Por si una fermentación se alarga",
    "equipo_cremia.factor_aiu_minimo": "Lo mínimo que debe cobrar la ingeniería frente a la nómina",
    "software.costo_hora_promedio_interno": "Promedio ponderado del equipo",
    "operacion.licencia_studio5000_anual_usd": "Rango de USD 1.000 a 2.000; tomamos el alto",
    "operacion.conectividad": "Fibra con respaldo 4G",
    "operacion.laboratorio_externo.analisis": "Uno de cada cinco lotes, más lotes con cultivo o fruta nuevos",
    "finanzas.tasa_descuento": "Rentabilidad mínima que se le exige al proyecto",
    "finanzas.cartas_intencion_vasos": "Condición para firmar el contrato",
}


def poner(ws, ref, valor, fmt=None, negrita=False, relleno=None, alinear=None, borde=True, color=None):
    """Escribe una celda con el código de color de los modelos financieros."""
    c = ws[ref]
    c.value = valor
    if color is None:
        if isinstance(valor, str) and valor.startswith("="):
            color = NEGRO
        elif isinstance(valor, (int, float)):
            color = AZUL
        else:
            color = NEGRO
    c.font = Font(name=FUENTE, size=10, bold=negrita, color=color)
    if fmt:
        c.number_format = fmt
    if relleno:
        c.fill = relleno
    texto = isinstance(valor, str) and not valor.startswith("=")
    c.alignment = Alignment(horizontal=alinear, vertical="center", wrap_text=bool(alinear) or texto)
    if borde:
        c.border = BORDE
    return c


def encabezado(ws, fila, textos, col0=1):
    for i, t in enumerate(textos):
        c = ws.cell(row=fila, column=col0 + i, value=t)
        c.font = Font(name=FUENTE, size=10, bold=True, color=NEGRO)
        c.fill = RELLENO_ENC
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORDE


def titulo(ws, texto, sub=None):
    ws["A1"] = texto
    ws["A1"].font = F_TITULO
    if sub:
        ws["A2"] = sub
        ws["A2"].font = F_NOTA
    ws.sheet_view.showGridLines = True


def seccion(ws, fila, texto):
    ws.cell(row=fila, column=1, value=texto).font = F_SUB


def nota(ws, ref, texto):
    ws[ref] = texto
    ws[ref].font = F_NOTA
    ws[ref].alignment = Alignment(wrap_text=False, vertical="top")


def anchos(ws, valores):
    for i, w in enumerate(valores, start=1):
        ws.column_dimensions[col(i)].width = w


def comentar(ws, ref, texto):
    ws[ref].comment = Comment(texto, "Cristian Hoyos")


def hoja(nombre):
    """Referencia absoluta a otra hoja: 'Hoja'!$B$5."""
    return lambda ref: f"'{nombre}'!" + "".join(f"${p}" for p in _partes(ref))


def _partes(ref):
    letras = "".join(ch for ch in ref if ch.isalpha())
    return letras, ref[len(letras):]


def grafico_ejes(ch):
    ch.roundedCorners = False
    if ch.legend is not None:
        ch.legend.overlay = False
    if ch.title is not None:
        ch.title.overlay = False
    ch.x_axis.tickLblPos = "low"   # etiquetas de categoría fuera de las barras negativas
    for s in ch.series:
        s.invertIfNegative = False
    if ch.dataLabels is not None:
        for k in ("showSerName", "showCatName", "showLegendKey", "showPercent"):
            setattr(ch.dataLabels, k, False)
    ch.x_axis.delete = False
    ch.y_axis.delete = False


# --------------------------------------------------------------------------- cotizaciones de referencia
# Por rubro: proveedor, origen, alcance, moneda, Incoterm, precio base, flete y seguro, importación y
# transporte (M COP) y observación. None en el precio base: se toma el valor de la hoja Inversión.
COTIZACIONES_META = {
    1: ("Ingeniería Láctea Sabana / Mettler Toledo", "Colombia (Bogotá) / Suiza", "Nacional", "COP", "DDP Planta Guasca",
        67.5, 0.0, 2.5, "Estimación sector lácteo (tolvas DS-201/202, bombas P-203/204, celdas WT-201/202/205). Confirmar en paquete 1.4.1."),
    2: ("Endress+Hauser / Siemens", "Suiza / Alemania (FOB Hamburgo)", "Importado", "USD", "FOB Puerto origen",
        46.5, 3.5, 7.0, "Estimación catálogo sanitario 3-A/EHEDG (PT100, nivel, pH AT-301, caudal, presión). Confirmar en paquete 1.4.1."),
    3: ("Alfa Laval / Festo / Bürkert", "Dinamarca / Alemania (FOB Hamburgo)", "Importado", "USD", "FOB Puerto origen",
        28.5, 2.0, 4.5, "Estimación catálogo industrial (válvulas modulantes TV-301/302/303, desvío sanitario y neumática). Confirmar en 1.4.1."),
    4: ("Alfa Laval / SPX Flow (APV) / Fristam", "Suecia / Alemania (FOB Hamburgo)", "Importado", "USD", "FOB Puerto origen",
        49.0, 3.5, 7.5, "Estimación sanitaria AISI 316L (E-301 1.500 L/h, bomba lóbulos P-301, P-101 3 m³/h). Confirmar en 1.4.1."),
    5: ("Frío Industrial Sabana / Copeland-Bitzer", "Colombia (Bogotá)", "Nacional", "COP", "DDP Planta Guasca",
        57.5, 0.0, 2.5, "Estimación fabricante nacional con compresor importado (CH-901 15 kW y banco agua helada 2 °C). Confirmar en 1.4.1."),
    6: ("Fabricante maquinaria láctea (ej. Trepko / Hamba)", "Unión Europea / Asia (FOB Puerto origen)", "Importado", "USD", "FOB Puerto origen",
        131.0, 10.0, 19.0, "Estimación orden de magnitud para LL-402 (45 vasos/min, 150 y 300 ml misma boca). Equipo crítico; OC semana 4."),
    7: ("SPX Flow / Fabricante sanitario nacional", "Colombia (Medellín / Bogotá)", "Nacional", "COP", "DDP Planta Guasca",
        28.8, 0.0, 1.2, "Estimación referencia sanitaria (bomba dosificadora fruta P-403 y mezclador estático MX-403). Confirmar en 1.4.1."),
    8: ("Mettler Toledo Garvens / Minebea Intec", "Alemania (FOB Hamburgo)", "Importado", "USD", "FOB Puerto origen",
        65.5, 4.5, 10.0, "Estimación catálogo industrial (CK-401 bolsas y CK-402 vasos, hasta 60 und/min con rechazo neumático). Confirmar en 1.4.1."),
    9: ("Intralox / Fabricante sanitario nacional", "Colombia (Bogotá)", "Nacional", "COP", "DDP Planta Guasca",
        38.4, 0.0, 1.6, "Estimación ensamble local con banda modular grado alimenticio (CV-401, CV-402, CV-501 en AISI 304/316). Confirmar en 1.4.1."),
    10: ("Rockwell Automation / Rittal / Fortinet", "EE. UU. / Alemania (FOB Miami / Distr. Colombia)", "Importado", "USD", "FOB Puerto origen",
         68.5, 4.0, 10.5, "Estimación distribuidor autorizado (CompactLogix 5380, 2 E/S remotas, tableros Rittal IP66, PowerFlex, Stratix 5700, firewall DMZ)."),
    11: ("Advantech / Schneider Electric / Moxa", "Taiwán / EE. UU. (FOB Miami)", "Importado", "USD", "FOB Puerto origen",
         24.8, 1.5, 3.7, "Estimación catálogo OT (2 PC industriales Node-RED, 2 paneles HMI-01/02 IP65, UPS, router 4G, equipo de salto). Confirmar en 1.4.1."),
    12: ("Huawei Cloud (ECS + OBS)", "Nube pública (Región Latinoamérica)", "Servicio nube", "USD", "Suscripción nube",
         6.0, 0.0, 0.0, "Suscripción directa durante las 26 semanas del proyecto (entornos desarrollo, pruebas y producción en un mismo ECS)."),
    13: ("Inoxcol / Fabricante sanitario nacional", "Colombia (Bogotá / Sabana)", "Nacional", "COP", "DDP Planta Guasca",
         48.0, 0.0, 2.0, "Estimación fabricante nacional en AISI 316L (CIP-901 dos tanques automatizados). Confirmar en paquete 1.4.1."),
    14: ("GEA Niro Soavi / SPX Flow APV", "Italia / Dinamarca (FOB Génova / Hamburgo)", "Importado", "USD", "FOB Puerto origen",
         77.5, 6.0, 11.5, "Estimación sanitaria (H-301 dos etapas, 1.500 L/h, 200 bar, motor 11 kW). Equipo de largo plazo; OC semana 4."),
    15: ("Fabricante sanitario nacional / Mettler Toledo", "Colombia (Bogotá)", "Nacional", "COP", "DDP Planta Guasca",
         19.2, 0.0, 0.8, "Estimación ensamble nacional con celdas de carga certificadas (DS-206, 20 kg/lote). Confirmar en paquete 1.4.1."),
    16: ("Videojet / Domino Printing", "EE. UU. / Reino Unido (FOB Miami)", "Importado", "USD", "FOB Puerto origen",
         20.5, 1.5, 3.0, "Estimación codificación continua (CD-401 bolsas y CD-402 vasos, 60 und/min, enlace MES). Confirmar en 1.4.1."),
    17: ("Instalaciones Sanitarias Sabana / Bürkert", "Colombia (Bogotá)", "Nacional", "COP", "DDP Planta Guasca",
         9.5, 0.0, 0.5, "Estimación suministro local y accesorios sanitarios para agua helada en chaqueta de T-301 (TV-304, XV-904)."),
    18: ("Fabricante lácteo nacional / Packo-DeLaval", "Colombia (Sabana de Bogotá)", "Nacional", "COP", "DDP Planta Guasca",
         28.5, 0.0, 1.5, "Estimación tanque enfriador comercial 1.000 L (4 kW) con válvulas XV-101/102 para conservar lote 2 a 4 °C."),
    19: ("Taller metalmecánico sanitario local", "Colombia (Bogotá)", "Nacional", "COP", "DDP Planta Guasca",
         5.7, 0.0, 0.3, "Estimación fabricación local en acero inoxidable AISI 304 sanitario (MA-501, acumulador 2 min para encajonado manual)."),
    20: ("Rockwell Automation (ref. plc.company 2026)", "EE. UU. (entrega electrónica)", "Licencia digital", "USD", "Licencia electrónica",
         None, 0.0, 0.0, "Precio referencia edición Professional USD 5.000–7.000/puesto (plc.company, extremo alto USD 7.000). Confirmar con distribuidor en 1.4.1."),
}


# --------------------------------------------------------------------------- libro
def construir(p: dict, r: dict) -> Workbook:
    wb = Workbook()
    R: dict = {}  # registro de celdas clave: nombre -> referencia absoluta con hoja

    res = wb.active
    res.title = "Resumen"
    S = wb.create_sheet("Supuestos")
    INV = wb.create_sheet("Inversión")
    COT = wb.create_sheet("Cotizaciones")
    ING = wb.create_sheet("Ingeniería")
    PRO = wb.create_sheet("Producción")
    OPE = wb.create_sheet("Operación")
    FLU = wb.create_sheet("Flujo de caja")
    SEN = wb.create_sheet("Sensibilidad")
    FIN = wb.create_sheet("Financiación")

    # ======================================================================= Supuestos
    titulo(S, "Supuestos",
           "Todos los datos de entrada del presupuesto. Millones de COP de 2026, sin IVA, salvo que diga otra unidad. "
           "Los negativos van entre paréntesis y el cero se muestra como «-».")
    anchos(S, [52, 14, 16, 58])
    s = hoja("Supuestos")
    fila = 4

    def entrada(clave, etiqueta, valor, unidad, fmt, fuente, clave_yaml=True):
        nonlocal fila
        poner(S, f"A{fila}", etiqueta)
        poner(S, f"B{fila}", valor, fmt)
        poner(S, f"C{fila}", unidad)
        poner(S, f"D{fila}", NOTAS.get(fuente, "") if clave_yaml else fuente)
        S[f"D{fila}"].font = F_NOTA
        R[clave] = s(f"B{fila}")
        fila += 1

    def bloque(texto):
        nonlocal fila
        fila += 1
        seccion(S, fila, texto)
        fila += 1
        encabezado(S, fila, ["Supuesto", "Valor", "Unidad", "Nota"])
        fila += 1

    g, ea, pr, per, eq = p["general"], p["estado_actual"], p["propuesta"], p["personal"], p["equipo_cremia"]
    o, c, fz = p["operacion"], p["capex"], p["finanzas"]
    fila = 3
    bloque("Generales")
    entrada("dias", "Días de operación al año (lunes a sábado, 50 semanas)", g["dias_operacion"], "días", N0, "general.dias_operacion")
    entrada("domingos", "Domingos con envasado al año", g["domingos"], "días", N0, "general.domingos")
    entrada("trm", "Tasa de cambio", g["tasa_cambio_cop_usd"], "COP/USD", N0, "general.tasa_cambio_cop_usd")
    entrada("litros", "Litros de leche por lote", pr["litros_leche_lote"], "L", N0, "propuesta.litros_leche_lote")

    bloque("Precios de los insumos (fijos)")
    ins = p["insumos"]
    for k, et, u in INSUMOS:
        entrada("ins_" + k, et, ins[k], u, N0, "insumos." + k)

    bloque("Situación actual (bolsa de 200 ml)")
    entrada("lotes_act", "Lotes por día", ea["lotes_dia"], "lotes", N0, "estado_actual.lotes_dia")
    entrada("operarios_act", "Operarios", ea["operarios"], "personas", N0, "estado_actual.operarios")
    entrada("bolsas_lote", "Bolsas llenadas por lote (incluye no conformes)", ea["bolsas_llenadas_lote"], "unidades", N0, "estado_actual.bolsas_llenadas_lote")
    entrada("nc_act", "Producto no conforme", ea["no_conforme"], "%", P2, "estado_actual.no_conforme")
    entrada("cv_act", "Costo variable por bolsa", ea["costo_variable_bolsa"], "COP", N0, "estado_actual.costo_variable_bolsa")
    entrada("precio_act", "Precio de venta por bolsa", ea["precio_bolsa"], "COP", N0, "estado_actual.precio_bolsa")
    entrada("leche_act", "Costo de la leche por bolsa",
            f"=ROUND({R['litros']}*{R['ins_leche_litro']}/{R['bolsas_lote']},0)", "COP", N0,
            "Litros por lote × precio del litro ÷ bolsas por lote", clave_yaml=False)

    bloque("Propuesta")
    entrada("lotes_pro", "Lotes por día", pr["lotes_dia"], "lotes", N0, "propuesta.lotes_dia")
    entrada("operarios_pro", "Operarios", pr["operarios"], "personas", N0, "propuesta.operarios")
    entrada("nc_pro", "Producto no conforme", pr["no_conforme"], "%", P2, "propuesta.no_conforme")
    fila += 1
    seccion(S, fila, "Referencias de la propuesta")
    fila += 1
    encabezado(S, fila, ["Referencia", "Unidades por lote", "Precio (COP)", "Costo variable (COP)",
                         "Leche por unidad (COP)", "Lotes por ciclo de 10", "¿Es vaso?"])
    S.column_dimensions["E"].width = 14
    S.column_dimensions["F"].width = 14
    S.column_dimensions["G"].width = 11
    fila += 1
    R["refs"] = {}
    refs = list(pr["referencias"])
    fila_ref = {}
    for ref, d in pr["referencias"].items():
        poner(S, f"A{fila}", ref, negrita=True)
        valores = [d["unidades_lote"], d["precio"], None, None, pr["ciclo_lotes"].get(ref, 0),
                   0 if ref == "YB-200" else 1]
        for i, v in enumerate(valores):
            poner(S, f"{col(2 + i)}{fila}", v, N0, alinear="right")
        R["refs"][ref] = {k: s(f"{col(2 + i)}{fila}") for i, k in
                          enumerate(["unid", "precio", "cv", "leche", "ciclo", "vaso"])}
        fila_ref[ref] = fila
        fila += 1
    nota(S, f"A{fila}", "En «¿Es vaso?», el vaso es 1 y la bolsa es 0 (el cero se muestra como «-»). "
                        "El costo variable y la leche salen de las dos tablas siguientes.")
    R["ciclo_rango"] = s(f"F{fila - 3}") + ":" + f"$F${fila - 1}"
    fila += 2

    # receta de cada referencia (cantidades por lote)
    seccion(S, fila, "Receta de cada referencia (cantidades por lote de 550 L)")
    fila += 1
    encabezado(S, fila, ["Insumo"] + refs)
    fila += 1
    fila_rec = {}
    for k, et, u in INSUMOS:
        poner(S, f"A{fila}", f"{et} ({u.split('/')[1]})")
        for j, ref in enumerate(refs):
            if k == "leche_litro":
                poner(S, f"{col(2 + j)}{fila}", f"={R['litros']}", Q3, alinear="right")
            else:
                poner(S, f"{col(2 + j)}{fila}", p["recetas"][ref].get(k, 0), Q3, alinear="right")
        fila_rec[k] = fila
        fila += 1
    for k, et in (("envase_und", "Envase (COP por unidad)"),
                  ("energia_und", "Energía, agua, limpieza CIP y codificado (COP por unidad)")):
        poner(S, f"A{fila}", et)
        for j, ref in enumerate(refs):
            poner(S, f"{col(2 + j)}{fila}", p["recetas"][ref][k], N0, alinear="right")
        fila_rec[k] = fila
        fila += 1
    nota(S, f"A{fila}", "Cantidades del documento de recetas y lotes ISA-88. El envase y la energía se estiman "
                        "directamente por unidad.")
    fila += 2

    # costo variable por unidad, calculado con precios × cantidades
    seccion(S, fila, "Costo variable por unidad llenada (COP)")
    fila += 1
    encabezado(S, fila, ["Componente"] + refs)
    fila += 1
    f_costo0 = fila
    fila_comp = {}
    for nombre, claves in modelo.COMPONENTES.items():
        poner(S, f"A{fila}", nombre)
        for j, ref in enumerate(refs):
            cc = col(2 + j)
            suma = "+".join(f"{cc}{fila_rec[k]}*{R['ins_' + k]}" for k in claves)
            poner(S, f"{cc}{fila}", f"=ROUND(({suma})/$B${fila_ref[ref]},0)", N0, alinear="right")
        fila_comp[nombre] = fila
        fila += 1
    for k, nombre in (("envase_und", "Envase"), ("energia_und", "Energía, agua, limpieza CIP y codificado")):
        poner(S, f"A{fila}", nombre)
        for j, ref in enumerate(refs):
            cc = col(2 + j)
            poner(S, f"{cc}{fila}", f"={cc}{fila_rec[k]}", N0, alinear="right")
        fila += 1
    poner(S, f"A{fila}", "Costo variable total", negrita=True, relleno=RELLENO_TOTAL)
    for j, ref in enumerate(refs):
        cc = col(2 + j)
        poner(S, f"{cc}{fila}", f"=SUM({cc}{f_costo0}:{cc}{fila - 1})", N0, True, RELLENO_TOTAL, alinear="right")
        poner(S, f"D{fila_ref[ref]}", f"={cc}{fila}", N0, alinear="right")
        poner(S, f"E{fila_ref[ref]}", f"={cc}{fila_comp['Leche cruda']}", N0, alinear="right")
    R["cv_total_fila"] = fila
    fila += 1
    nota(S, f"A{fila}", "Cada componente: cantidad por lote × precio del insumo ÷ unidades por lote, redondeado al peso.")
    fila += 1

    bloque("Personal de la planta")
    entrada("salario", "Salario mensual del operario", per["salario_operario"], "COP/mes", N0, "personal.salario_operario")
    entrada("prestacional", "Factor prestacional", per["factor_prestacional"], "veces", F2, "personal.factor_prestacional")
    entrada("horas_mes", "Horas ordinarias al mes", per["horas_mes"], "h", N0, "personal.horas_mes")
    entrada("operario_anual", "Costo anual de un operario (2,8 M/mes × 12)", per["operario_anual"], "M COP/año", MM, "personal.operario_anual")
    entrada("dom_oper", "Operarios del turno del domingo", per["domingo"]["operarios"], "personas", N0, "personal.domingo.operarios")
    entrada("dom_horas", "Horas del turno del domingo", per["domingo"]["horas"], "h", N1, "personal.domingo.horas")
    entrada("dom_factor", "Recargo de la hora extra dominical", per["domingo"]["factor_hora_extra_dominical"], "veces", F2, "personal.domingo.factor_hora_extra_dominical")
    entrada("horas_extra", "Horas extra por incubaciones largas y disponibilidad", per["horas_extra_y_disponibilidad"], "M COP/año", MM, "personal.horas_extra_y_disponibilidad")

    bloque("Equipo de Cremia")
    entrada("semanas", "Duración del proyecto", eq["semanas_proyecto"], "semanas", N0, "equipo_cremia.semanas_proyecto")
    entrada("horas_semana", "Horas por persona en una semana sin festivos", eq["horas_semana"], "h", N0, "equipo_cremia.horas_semana")
    entrada("festivos", "Días festivos dentro del proyecto", sum(eq["festivos_por_semana"].values()), "días", N0, "Festivos de 2027 que caen dentro de las 26 semanas", clave_yaml=False)
    entrada("nomina", "Nómina mensual del equipo", eq["nomina_mensual"], "M COP/mes", MM2, "equipo_cremia.nomina_mensual")
    entrada("aiu_min", "Factor mínimo facturado/nómina (AIU)", eq["factor_aiu_minimo"], "veces", F2, "equipo_cremia.factor_aiu_minimo")
    entrada("costo_hora_sw", "Costo interno promedio de la hora de software", p["software"]["costo_hora_promedio_interno"], "COP/h", N0, "software.costo_hora_promedio_interno")

    bloque("Inversión")
    entrada("montaje_pct", "Montaje sobre equipos físicos (sin la nube ni la licencia)", c["montaje_pct"], "%", P0, "capex.montaje_pct")
    entrada("cont_pct", "Contingencia sobre equipos, ingeniería y montaje", c["contingencia_pct"], "%", P0, "capex.contingencia_pct")
    entrada("dias_parada", "Días de parada para el montaje", c["dias_parada"], "días", N0, "capex.dias_parada")

    bloque("Operación")
    entrada("mant_pct", "Mantenimiento preventivo sobre equipos de proceso, instrumentación y envasado", o["mantenimiento_pct"], "%/año", P1, "operacion.mantenimiento_pct")
    entrada("nube", "Plan de servicio Cremia: nube Huawei", o["plan_servicio_cremia"]["nube_huawei"], "M COP/año", MM, "operacion.plan_servicio_cremia.nube_huawei")
    entrada("soporte", "Plan de servicio Cremia: soporte y evolución", o["plan_servicio_cremia"]["soporte_y_evolucion"], "M COP/año", MM, "operacion.plan_servicio_cremia.soporte_y_evolucion")
    entrada("lic_usd", "Mantenimiento anual de Studio 5000 (TechConnect)", o["licencia_studio5000_anual_usd"], "USD/año", N0, "operacion.licencia_studio5000_anual_usd")
    entrada("conectividad", "Conectividad doble (fibra y 4G)", o["conectividad"], "M COP/año", MM, "operacion.conectividad")
    entrada("lab_n", "Análisis microbiológicos externos al año", o["laboratorio_externo"]["analisis"], "análisis", N0, "operacion.laboratorio_externo.analisis")
    entrada("lab_cop", "Costo de cada análisis", o["laboratorio_externo"]["costo_cop"], "COP", N0, "operacion.laboratorio_externo.costo_cop")

    bloque("Finanzas")
    entrada("tasa", "Tasa de descuento", fz["tasa_descuento"], "% E.A.", P1, "finanzas.tasa_descuento")
    entrada("renta", "Impuesto de renta", fz["impuesto_renta"], "%", P0, "finanzas.impuesto_renta")
    entrada("vida_eq", "Vida útil de equipos", fz["vida_equipos"], "años", N0, "finanzas.vida_equipos")
    entrada("vida_sw", "Vida útil de software, hardware de borde y licencia", fz["vida_software"], "años", N0, "finanzas.vida_software")
    entrada("horizonte", "Horizonte de evaluación", fz["horizonte"], "años", N0, "finanzas.horizonte")
    entrada("cartas", "Volumen de vasos que deben cubrir las cartas de intención", fz["cartas_intencion_vasos"], "%", P0, "finanzas.cartas_intencion_vasos")
    ct = fz["capital_trabajo"]
    entrada("cartera", "Días de cartera", ct["cartera_dias"], "días", N0, "finanzas.capital_trabajo.cartera_dias")
    entrada("inventario", "Días de inventario", ct["inventario_dias"], "días", N0, "finanzas.capital_trabajo.inventario_dias")
    entrada("proveedores", "Días de proveedores", ct["proveedores_dias"], "días", N0, "finanzas.capital_trabajo.proveedores_dias")
    entrada("base_dias", "Base de días del año comercial", ct["base_dias"], "días", N0, "finanzas.capital_trabajo.base_dias")
    cr = fz["credito"]
    entrada("cred_pct", "Crédito: porción de la inversión financiada", cr["porcentaje"], "%", P0, "finanzas.credito.porcentaje")
    entrada("cred_tasa", "Crédito: tasa", cr["tasa"], "% E.A.", P0, "finanzas.credito.tasa")
    entrada("cred_anos", "Crédito: plazo", cr["anos"], "años", N0, "finanzas.credito.anos")
    entrada("cred_gracia", "Crédito: años de gracia (solo intereses)", cr["gracia_anos"], "años", N0, "finanzas.credito.gracia_anos")
    fila += 1
    seccion(S, fila, "Rampa de ventas: qué parte del margen adicional se logra cada año")
    fila += 1
    encabezado(S, fila, ["Año", "1", "2", "3", "4", "5"])
    fila += 1
    poner(S, f"A{fila}", "Rampa")
    R["rampa"] = {}
    for t, v in enumerate(fz["rampa"], start=1):
        poner(S, f"{col(1 + t)}{fila}", v, P0, alinear="right")
        R["rampa"][t] = s(f"{col(1 + t)}{fila}")
    nota(S, f"A{fila + 1}", "Los primeros años no se vende todo: los distribuidores van tomando los vasos poco a poco.")
    S.freeze_panes = "A4"

    # ======================================================================= Ingeniería
    titulo(ING, "Ingeniería de Cremia: horas y valor",
           "Cuántas horas pone cada integrante en cada paquete de la EDT y cuánto vale. Valor = horas × tarifa. Millones de COP.")
    i_ = hoja("Ingeniería")
    integrantes = list(eq["integrantes"].items())
    paquetes = modelo.paquetes(p)
    encabezado(ING, 4, ["Código", "Integrante", "Rol", "Costo interno (COP/h)", "Tarifa (COP/h)", "Horas",
                        "Capacidad (h)", "Ocupación", "Tarifa / costo", "Valor (M COP)"])
    f0 = 5
    p0 = f0 + len(integrantes) + 6  # fila del encabezado de paquetes
    pf0, pf1 = p0 + 1, p0 + len(paquetes)
    pers_cols = {k: col(7 + j) for j, (k, _) in enumerate(integrantes)}  # G..L en la tabla de paquetes
    for j, (k, d) in enumerate(integrantes):
        fr = f0 + j
        poner(ING, f"A{fr}", k, alinear="center")
        poner(ING, f"B{fr}", d["nombre"])
        poner(ING, f"C{fr}", d["rol"])
        poner(ING, f"D{fr}", d["costo_hora"], N0)
        poner(ING, f"E{fr}", d["tarifa"], N0)
        pc = pers_cols[k]
        poner(ING, f"F{fr}", f"=SUM({pc}{pf0}:{pc}{pf1})", N0)
        poner(ING, f"G{fr}", f"={R['horas_semana']}*({R['semanas']}*5-{R['festivos']})/5", N1)
        poner(ING, f"H{fr}", f"=F{fr}/G{fr}", P0)
        poner(ING, f"I{fr}", f"=E{fr}/D{fr}", F2)
        poner(ING, f"J{fr}", f"=F{fr}*E{fr}/1000000", MM2)
    ft = f0 + len(integrantes)
    poner(ING, f"A{ft}", "Total", negrita=True, relleno=RELLENO_TOTAL)
    for cc in "BCDEI":
        poner(ING, f"{cc}{ft}", None, relleno=RELLENO_TOTAL)
    poner(ING, f"F{ft}", f"=SUM(F{f0}:F{ft - 1})", N0, True, RELLENO_TOTAL)
    poner(ING, f"G{ft}", f"=SUM(G{f0}:G{ft - 1})", N1, True, RELLENO_TOTAL)
    poner(ING, f"H{ft}", f"=F{ft}/G{ft}", P0, True, RELLENO_TOTAL)
    poner(ING, f"E{ft}", f"=J{ft}*1000000/F{ft}", N0, True, RELLENO_TOTAL)
    comentar(ING, f"E{ft}", "Tarifa promedio, ponderada por las horas de cada uno.")
    poner(ING, f"J{ft}", f"=SUM(J{f0}:J{ft - 1})", MM2, True, RELLENO_TOTAL)
    R["ing_horas"], R["ing_valor"], R["ing_tarifa"] = i_(f"F{ft}"), i_(f"J{ft}"), i_(f"E{ft}")
    R["ing_capacidad"], R["ing_ocupacion"] = i_(f"G{ft}"), i_(f"H{ft}")
    R["ing_filas"] = (f0, ft - 1)
    nota(ING, f"A{ft + 1}", "Capacidad: horas por semana × días hábiles del proyecto (26 semanas menos 7 festivos) / 5.")

    seccion(ING, p0 - 2, "Paquetes de trabajo")
    poner(ING, f"F{p0 - 1}", "Tarifa (COP/h)", negrita=True, alinear="right")
    for j, (k, _) in enumerate(integrantes):
        poner(ING, f"{pers_cols[k]}{p0 - 1}", f"=E{f0 + j}", N0)
    encabezado(ING, p0, ["Paquete", "Nombre", "Semanas", "Cuenta", "Contrato", "Software"]
               + [k for k, _ in integrantes] + ["Horas", "Valor (M COP)"])
    contrato_de = {}
    for n, (nombre, cdat) in enumerate(p["contratos"].items(), start=1):
        for cod in paquetes:
            if any(cod == x or cod.startswith(x + ".") for x in cdat["paquetes"]):
                contrato_de[cod] = n
    sw = p["paquetes_software"]
    ultima = col(6 + len(integrantes))
    for i, (cod, pq) in enumerate(paquetes.items()):
        fr = pf0 + i
        poner(ING, f"A{fr}", cod, alinear="center")
        poner(ING, f"B{fr}", pq["nombre"])
        poner(ING, f"C{fr}", str(pq["semanas"]), alinear="center")
        poner(ING, f"D{fr}", modelo.cuenta_de(cod), alinear="center")
        poner(ING, f"E{fr}", contrato_de[cod], alinear="center")
        es_sw = any(cod == x or cod.startswith(x + ".") for x in sw)
        poner(ING, f"F{fr}", "Sí" if es_sw else "No", alinear="center")
        for k, _ in integrantes:
            h = pq["h"].get(k)
            poner(ING, f"{pers_cols[k]}{fr}", h if h else None, N0)
        poner(ING, f"M{fr}", f"=SUM(G{fr}:{ultima}{fr})", N0)
        poner(ING, f"N{fr}", f"=SUMPRODUCT(G{fr}:{ultima}{fr},$G${p0 - 1}:${ultima}${p0 - 1})/1000000", MM2)
    ftp = pf1 + 1
    poner(ING, f"A{ftp}", "Total", negrita=True, relleno=RELLENO_TOTAL)
    for cc in "BCDEF":
        poner(ING, f"{cc}{ftp}", None, relleno=RELLENO_TOTAL)
    for cc in [pers_cols[k] for k, _ in integrantes] + ["M"]:
        poner(ING, f"{cc}{ftp}", f"=SUM({cc}{pf0}:{cc}{pf1})", N0, True, RELLENO_TOTAL)
    poner(ING, f"N{ftp}", f"=SUM(N{pf0}:N{pf1})", MM2, True, RELLENO_TOTAL)

    # cuentas, contratos y software
    fc0 = ftp + 3
    seccion(ING, fc0 - 1, "Resumen por cuenta de la EDT")
    encabezado(ING, fc0, ["Cuenta", "Entregable", "Paquetes", "Horas", "Valor (M COP)"])
    cuentas = [k for k in p["edt"] if k.count(".") == 1]
    rng = lambda cc: f"${cc}${pf0}:${cc}${pf1}"
    for i, cu in enumerate(cuentas):
        fr = fc0 + 1 + i
        poner(ING, f"A{fr}", cu, alinear="center")
        poner(ING, f"B{fr}", p["edt"][cu]["nombre"])
        poner(ING, f"C{fr}", f"=COUNTIF({rng('D')},A{fr})", N0)
        poner(ING, f"D{fr}", f"=SUMIF({rng('D')},A{fr},{rng('M')})", N0)
        poner(ING, f"E{fr}", f"=SUMIF({rng('D')},A{fr},{rng('N')})", MM2)
    fct = fc0 + 1 + len(cuentas)
    poner(ING, f"A{fct}", "Total", negrita=True, relleno=RELLENO_TOTAL)
    poner(ING, f"B{fct}", None, relleno=RELLENO_TOTAL)
    for cc, fm in (("C", N0), ("D", N0), ("E", MM2)):
        poner(ING, f"{cc}{fct}", f"=SUM({cc}{fc0 + 1}:{cc}{fct - 1})", fm, True, RELLENO_TOTAL)

    fk0 = fct + 3
    seccion(ING, fk0 - 1, "Contratos y desarrollo de software")
    encabezado(ING, fk0, ["N.º", "Contrato", "Semanas", "Horas", "Valor (M COP)"])
    for n, (nombre, cdat) in enumerate(p["contratos"].items(), start=1):
        fr = fk0 + n
        poner(ING, f"A{fr}", n, alinear="center", color=NEGRO)
        poner(ING, f"B{fr}", nombre.split(". ", 1)[1])
        poner(ING, f"C{fr}", cdat["semanas"], alinear="center")
        poner(ING, f"D{fr}", f"=SUMIF({rng('E')},A{fr},{rng('M')})", N0)
        poner(ING, f"E{fr}", f"=SUMIF({rng('E')},A{fr},{rng('N')})", MM2)
    fr = fk0 + len(p["contratos"]) + 1
    poner(ING, f"A{fr}", None)
    poner(ING, f"B{fr}", "Software propio (paquetes 1.5.3 a 1.5.5 y cuenta 1.6); se deprecia en 5 años")
    poner(ING, f"C{fr}", None)
    poner(ING, f"D{fr}", f'=SUMIF({rng("F")},"Sí",{rng("M")})', N0)
    poner(ING, f"E{fr}", f'=SUMIF({rng("F")},"Sí",{rng("N")})', MM2)
    R["sw_horas"], R["sw_valor"] = i_(f"D{fr}"), i_(f"E{fr}")
    fr += 1
    poner(ING, f"B{fr}", "Lo que le cuesta a Cremia desarrollar ese software")
    poner(ING, f"E{fr}", f"=D{fr - 1}*{R['costo_hora_sw']}/1000000", MM2)

    fn = fr + 3
    seccion(ING, fn - 1, "Nómina y factor de facturación")
    encabezado(ING, fn, ["", "Concepto", "", "", "Valor"])
    poner(ING, f"B{fn + 1}", "Nómina del equipo durante el proyecto (M COP)")
    poner(ING, f"E{fn + 1}", f"={R['nomina']}*{R['semanas']}/52*12", MM2)
    poner(ING, f"B{fn + 2}", "Cuántas veces la nómina se factura")
    poner(ING, f"E{fn + 2}", f"=J{ft}/E{fn + 1}", F2)
    poner(ING, f"B{fn + 3}", "Mínimo que nos pusimos (AIU)")
    poner(ING, f"E{fn + 3}", f"={R['aiu_min']}", F2)
    poner(ING, f"B{fn + 4}", "Administración, imprevistos y utilidad (M COP)")
    poner(ING, f"E{fn + 4}", f"=J{ft}-E{fn + 1}", MM2)
    R["factor_nomina"] = i_(f"E{fn + 2}")
    anchos(ING, [9, 46, 24, 12, 12, 10, 9, 9, 9, 9, 9, 9, 9, 12])
    for cc in "GH":
        ING.column_dimensions[cc].width = 11
    ING.freeze_panes = "C5"

    # ======================================================================= Producción
    titulo(PRO, "Producción, ventas y margen",
           "Un año a plena producción. Unidades y millones de COP.")
    pr_ = hoja("Producción")
    anchos(PRO, [44, 16, 16, 16, 16, 16, 16])
    seccion(PRO, 4, "Hoy: un lote al día, solo bolsa de 200 ml")
    encabezado(PRO, 5, ["Concepto", "Por día", "Al año"])
    filas_act = [
        ("Bolsas llenadas", f"={R['bolsas_lote']}*{R['lotes_act']}", "=B6*" + R["dias"], N0),
        ("No conformes", f"=ROUND(B6*{R['nc_act']},0)", "=B7*" + R["dias"], N0),
        ("Bolsas conformes", "=B6-B7", "=B8*" + R["dias"], N0),
    ]
    for i, (et, a, b, fm) in enumerate(filas_act):
        poner(PRO, f"A{6 + i}", et)
        poner(PRO, f"B{6 + i}", a, fm)
        poner(PRO, f"C{6 + i}", b, fm)
    poner(PRO, "A9", "Ventas (M COP)")
    poner(PRO, "C9", f"=C8*{R['precio_act']}/1000000", MM)
    poner(PRO, "A10", "Costo variable (M COP)")
    poner(PRO, "C10", f"=C6*{R['cv_act']}/1000000", MM)
    poner(PRO, "A11", "Margen de contribución (M COP)", negrita=True, relleno=RELLENO_TOTAL)
    poner(PRO, "C11", "=C9-C10", MM, True, RELLENO_TOTAL)
    for cc in "B":
        for fr in (9, 10, 11):
            poner(PRO, f"{cc}{fr}", None, relleno=RELLENO_TOTAL if fr == 11 else None)
    R.update(act_llenadas=pr_("C6"), act_conformes=pr_("C8"), act_ventas=pr_("C9"), act_cv=pr_("C10"),
             act_margen=pr_("C11"), act_conf_dia=pr_("B8"))

    seccion(PRO, 13, "Con la propuesta: dos lotes al día, en un ciclo de 10 lotes")
    encabezado(PRO, 14, ["Referencia", "Lotes al año", "Unidades llenadas", "Unidades conformes",
                         "Ventas (M COP)", "Costo variable (M COP)", "Margen (M COP)"])
    R["pro"] = {}
    for i, (ref, rr) in enumerate(R["refs"].items()):
        fr = 15 + i
        poner(PRO, f"A{fr}", ref, negrita=True)
        poner(PRO, f"B{fr}", f"={rr['ciclo']}*{R['lotes_pro']}*{R['dias']}/SUM({R['ciclo_rango']})", N0)
        poner(PRO, f"C{fr}", f"={rr['unid']}*B{fr}", N0)
        poner(PRO, f"D{fr}", "=" + redondeo(f"C{fr}*(1-{R['nc_pro']})"), N0)
        poner(PRO, f"E{fr}", f"=D{fr}*{rr['precio']}/1000000", MM)
        poner(PRO, f"F{fr}", f"=C{fr}*{rr['cv']}/1000000", MM)
        poner(PRO, f"G{fr}", f"=E{fr}-F{fr}", MM)
        R["pro"][ref] = {"llenadas": pr_(f"C{fr}")}
    poner(PRO, "A18", "Total", negrita=True, relleno=RELLENO_TOTAL)
    for cc, fm in zip("BCDEFG", [N0, N0, N0, MM, MM, MM]):
        poner(PRO, f"{cc}18", f"=SUM({cc}15:{cc}17)", fm, True, RELLENO_TOTAL)
    R.update(pro_conformes=pr_("D18"), pro_ventas=pr_("E18"), pro_cv=pr_("F18"), pro_margen=pr_("G18"))

    seccion(PRO, 20, "Lo que agrega la propuesta")
    encabezado(PRO, 21, ["Concepto", "Actual", "Propuesta", "Diferencia"])
    comp = [("Unidades conformes al año", "C8", "D18", N0), ("Ventas (M COP)", "C9", "E18", MM),
            ("Costo variable (M COP)", "C10", "F18", MM), ("Margen de contribución (M COP)", "C11", "G18", MM)]
    for i, (et, a, b, fm) in enumerate(comp):
        fr = 22 + i
        ult = i == len(comp) - 1
        poner(PRO, f"A{fr}", et, negrita=ult, relleno=RELLENO_TOTAL if ult else None)
        poner(PRO, f"B{fr}", f"={a}", fm, ult, RELLENO_TOTAL if ult else None)
        poner(PRO, f"C{fr}", f"={b}", fm, ult, RELLENO_TOTAL if ult else None)
        poner(PRO, f"D{fr}", f"=C{fr}-B{fr}", fm, ult, RELLENO_TOTAL if ult else None)
    R.update(ventas_adic=pr_("D23"), cv_adic=pr_("D24"), margen_adic=pr_("D25"))

    seccion(PRO, 27, "Productividad de la mano de obra")
    encabezado(PRO, 28, ["Indicador", "Actual", "Propuesta", "Cambio"])
    poner(PRO, "A29", "Unidades conformes por operario al día")
    poner(PRO, "B29", f"=B8/{R['operarios_act']}", N0)
    poner(PRO, "C29", f"=D18/{R['dias']}/{R['operarios_pro']}", N0)
    poner(PRO, "D29", "=C29/B29-1", P0)
    poner(PRO, "A30", "Mano de obra por unidad conforme (COP)")
    poner(PRO, "B30", f"={R['operarios_act']}*{R['operario_anual']}*1000000/C8", N0)
    poner(PRO, "C30", "=({op}*{oa}+'Operación'!$B$7+{he})*1000000/D18".format(
        op=R["operarios_pro"], oa=R["operario_anual"], he=R["horas_extra"]), N0)
    poner(PRO, "D30", "=C30/B30-1", P0)
    nota(PRO, "A31", "En la propuesta, la mano de obra incluye los 5 operarios, el turno del domingo y las horas extra (hoja Operación).")
    PRO.freeze_panes = "A4"

    # ======================================================================= Operación
    titulo(OPE, "Costos de operación que se suman cada año", "Millones de COP por año.")
    op_ = hoja("Operación")
    anchos(OPE, [70, 18, 60])
    seccion(OPE, 4, "Cálculos de apoyo")
    poner(OPE, "A5", "Hora ordinaria del operario (COP)")
    poner(OPE, "B5", f"={R['salario']}/{R['horas_mes']}", N0)
    poner(OPE, "A6", "Mantenimiento anual de Studio 5000 en COP (M COP)")
    poner(OPE, "B6", f"={R['lic_usd']}*{R['trm']}/1000000", MM)
    poner(OPE, "A7", "Turno del domingo (M COP)")
    poner(OPE, "B7", f"={R['dom_oper']}*{R['dom_horas']}*{R['domingos']}*B5*{R['dom_factor']}*{R['prestacional']}/1000000", MM)
    comentar(OPE, "B7", "Operarios × horas × domingos × valor de la hora × recargo dominical × factor prestacional.")
    encabezado(OPE, 9, ["Partida", "M COP por año", "Cómo se calcula"])
    partidas = [
        ("Mantenimiento preventivo de equipos de proceso, instrumentación y envasado",
         f"={R['mant_pct']}*'Inversión'!$C$32", "3 % de los equipos que reciben mantenimiento (hoja Inversión)"),
        ("Plan de servicio Cremia: nube Huawei", f"={R['nube']}", "Supuesto"),
        ("Plan de servicio Cremia: soporte y evolución del software y del control", f"={R['soporte']}", "Supuesto"),
        ("Mantenimiento anual de la licencia de Studio 5000 de la planta", "=B6", "USD × tasa de cambio"),
        ("Conectividad doble (fibra y 4G)", f"={R['conectividad']}", "Supuesto"),
        ("Operario adicional para el segundo lote", f"={R['operario_anual']}", "Costo anual de un operario"),
        ("Turno del domingo (horas extra dominicales)", "=B7", "Ver cálculo de apoyo arriba"),
        ("Horas extra por incubaciones largas y disponibilidad nocturna", f"={R['horas_extra']}", "Supuesto"),
        ("Laboratorio externo: microbiología por muestreo", f"={R['lab_n']}*{R['lab_cop']}/1000000", "Análisis al año × costo"),
    ]
    for i, (et, fm, como) in enumerate(partidas):
        fr = 10 + i
        poner(OPE, f"A{fr}", et)
        poner(OPE, f"B{fr}", fm, MM)
        poner(OPE, f"C{fr}", como)
        OPE[f"C{fr}"].font = F_NOTA
    ftot = 10 + len(partidas)
    poner(OPE, f"A{ftot}", "Total de costos de operación", negrita=True, relleno=RELLENO_TOTAL)
    poner(OPE, f"B{ftot}", f"=SUM(B10:B{ftot - 1})", MM, True, RELLENO_TOTAL)
    poner(OPE, f"C{ftot}", None, relleno=RELLENO_TOTAL)
    R["opex"] = op_(f"B{ftot}")
    poner(OPE, f"A{ftot + 2}", "Beneficio operativo anual a plena producción (antes de impuestos)", negrita=True)
    poner(OPE, f"B{ftot + 2}", f"={R['margen_adic']}-B{ftot}", MM, True)
    R["opex_partidas"] = (10, ftot - 1)

    # ======================================================================= Inversión
    titulo(INV, "Inversión (CAPEX)",
           "Los 20 rubros de equipos y software, más ingeniería, montaje y contingencia. Millones de COP, sin IVA.")
    iv = hoja("Inversión")
    anchos(INV, [6, 70, 12, 12, 17, 12, 14, 12])
    encabezado(INV, 4, ["N.º", "Rubro", "Valor (M COP)", "Valor en USD", "Grupo", "¿Lleva montaje?",
                        "¿Lleva mantenimiento?", "¿Software? (5 años)", "Fracción de la línea de vasos"])
    INV.row_dimensions[4].height = 42
    INV.column_dimensions["I"].width = 12
    nombres_grupo = {"proceso": "Proceso", "instrumentacion": "Instrumentación", "envasado": "Envasado",
                     "control": "Control y software"}
    rub = p["capex"]["rubros"]
    rf0 = 5
    for i, (k, d) in enumerate(rub.items()):
        fr = rf0 + i
        poner(INV, f"A{fr}", k, alinear="center", color=NEGRO)
        poner(INV, f"B{fr}", d["nombre"])
        if "valor_usd" in d:
            poner(INV, f"D{fr}", d["valor_usd"], N0)
            poner(INV, f"C{fr}", f"=D{fr}*{R['trm']}/1000000", MM)
            comentar(INV, f"D{fr}", "La edición Professional cuesta entre USD 5.000 y 7.000 "
                                    "(https://www.plc.company/studio-5000-cost). Tomamos el valor alto.")
        else:
            poner(INV, f"C{fr}", d["valor"], MM)
            poner(INV, f"D{fr}", None)
        poner(INV, f"E{fr}", nombres_grupo[d["grupo"]], alinear="center")
        poner(INV, f"F{fr}", "No" if (d.get("nube") or d.get("licencia")) else "Sí", alinear="center")
        poner(INV, f"G{fr}", "No" if k in c["rubros_sin_mantenimiento"] else "Sí", alinear="center")
        poner(INV, f"H{fr}", "Sí" if d.get("software") else "No", alinear="center")
        poner(INV, f"I{fr}", d.get("vasos", 0.0), P0, alinear="right")
    rf1 = rf0 + len(rub) - 1
    assert rf1 == 24
    rr = lambda cc: f"${cc}${rf0}:${cc}${rf1}"
    resumen_inv = [
        ("Subtotal de equipos y software", f"=SUM({rr('C')})", "equipos"),
        ("Ingeniería de Cremia (hoja Ingeniería)", f"={R['ing_valor']}", "ingenieria"),
        ("Montaje (8 % de los equipos físicos, sin la nube ni la licencia)",
         f"={R['montaje_pct']}*SUMIF({rr('F')},\"Sí\",{rr('C')})", "montaje"),
        ("Subtotal", "=C26+C27+C28", "subtotal"),
        ("Contingencia (8 %)", f"={R['cont_pct']}*C29", "contingencia"),
        ("Inversión total", "=C29+C30", "capex"),
    ]
    for i, (et, fm, clave) in enumerate(resumen_inv):
        fr = 26 + i
        tot = clave == "capex"
        poner(INV, f"B{fr}", et, negrita=tot, relleno=RELLENO_TOTAL if tot else None)
        poner(INV, f"C{fr}", fm, MM, tot, RELLENO_TOTAL if tot else None)
        R[clave] = iv(f"C{fr}")
    poner(INV, "B32", "Base de mantenimiento (equipos que reciben mantenimiento preventivo)")
    poner(INV, "C32", f"=SUMIF({rr('G')},\"Sí\",{rr('C')})", MM)
    poner(INV, "B33", f"Margen no percibido por los días de parada")
    poner(INV, "C33", f"={R['act_margen']}/{R['dias']}*{R['dias_parada']}", MM)
    poner(INV, "B34", "Desembolso del año 0 (inversión más parada)", negrita=True, relleno=RELLENO_TOTAL)
    poner(INV, "C34", "=C31+C33", MM, True, RELLENO_TOTAL)
    R["parada"], R["desembolso"] = iv("C33"), iv("C34")

    seccion(INV, 36, "Cómo se reparte la inversión")
    encabezado(INV, 37, ["", "Componente", "M COP", "Porcentaje"])
    comps = [("Proceso", None), ("Instrumentación", None), ("Envasado", None), ("Control y software", None),
             ("Ingeniería de Cremia", "=C27"), ("Montaje", "=C28"), ("Contingencia", "=C30")]
    for i, (et, fm) in enumerate(comps):
        fr = 38 + i
        poner(INV, f"B{fr}", et)
        poner(INV, f"C{fr}", fm or f"=SUMIF({rr('E')},B{fr},{rr('C')})", MM)
        poner(INV, f"D{fr}", f"=C{fr}/$C$45", P1)
    poner(INV, "B45", "Total", negrita=True, relleno=RELLENO_TOTAL)
    poner(INV, "C45", "=SUM(C38:C44)", MM, True, RELLENO_TOTAL)
    poner(INV, "D45", "=C45/C31", P1, True, RELLENO_TOTAL)
    comentar(INV, "D45", "Control: tiene que dar 100 %.")

    seccion(INV, 47, "Fases y clases de depreciación")
    encabezado(INV, 48, ["", "Concepto", "M COP", "Vida útil"])
    poner(INV, "B49", "Línea de vasos (con montaje y contingencia)")
    poner(INV, "C49", f"=SUMPRODUCT({rr('C')},{rr('I')})*(1+{R['montaje_pct']})*(1+{R['cont_pct']})", MM)
    poner(INV, "B50", "Preparación y bolsas (resto de la inversión)")
    poner(INV, "C50", "=C31-C49", MM)
    poner(INV, "B51", "Clase software: software, hardware de borde y licencia del PLC")
    poner(INV, "C51", f"=(SUMIF({rr('H')},\"Sí\",{rr('C')})+{R['sw_valor']})*(1+{R['cont_pct']})", MM)
    poner(INV, "D51", f"={R['vida_sw']}", '0 "años"')
    poner(INV, "B52", "Clase equipos: todo lo demás")
    poner(INV, "C52", "=C31-C51", MM)
    poner(INV, "D52", f"={R['vida_eq']}", '0 "años"')
    for fr in (49, 50):
        poner(INV, f"D{fr}", None)
    R["clase_sw"], R["clase_eq"], R["vasos_capex"] = iv("C51"), iv("C52"), iv("C49")
    INV.freeze_panes = "C5"

    # ======================================================================= Cotizaciones
    titulo(COT, "Cotizaciones de referencia y costos de importación (20 rubros)",
           "Origen, moneda, Incoterm, flete y nacionalización en millones de COP, sin IVA. "
           "Las cotizaciones formales se piden en el paquete 1.4.1.")
    anchos(COT, [8, 42, 30, 26, 15, 10, 20, 15, 14, 17, 16, 14, 46])
    encabezado(COT, 4, ["N.º", "Rubro", "Proveedor / marca de referencia", "Origen", "Alcance", "Moneda", "Incoterm",
                        "Precio base FOB / Ex-Works (M COP)", "Flete y seguro (M COP)",
                        "Arancel, nacionalización y transporte a Guasca (M COP)",
                        "Total puesto en planta (M COP)", "Diferencia con Inversión", "Observaciones"])
    COT.row_dimensions[4].height = 42
    for i, (k, d) in enumerate(rub.items()):
        fr = rf0 + i
        prov, orig, alc, mon, inco, fob, flete, nac, obs = COTIZACIONES_META[int(k)]
        poner(COT, f"A{fr}", k, alinear="center", color=NEGRO)
        poner(COT, f"B{fr}", d["nombre"])
        poner(COT, f"C{fr}", prov)
        poner(COT, f"D{fr}", orig)
        poner(COT, f"E{fr}", alc, alinear="center")
        poner(COT, f"F{fr}", mon, alinear="center")
        poner(COT, f"G{fr}", inco, alinear="center")
        poner(COT, f"H{fr}", f"='Inversión'!C{fr}" if fob is None else fob, MM)
        poner(COT, f"I{fr}", flete, MM)
        poner(COT, f"J{fr}", nac, MM)
        poner(COT, f"K{fr}", f"=H{fr}+I{fr}+J{fr}", MM, negrita=True)
        poner(COT, f"L{fr}", f"=K{fr}-'Inversión'!C{fr}", MM2)
        poner(COT, f"M{fr}", obs)
    tot_cot = rf1 + 1
    assert tot_cot == 25
    poner(COT, f"A{tot_cot}", "Total", negrita=True, relleno=RELLENO_TOTAL)
    poner(COT, f"B{tot_cot}", "Equipos, hardware, nube y licencia (los 20 rubros de la inversión)",
          negrita=True, relleno=RELLENO_TOTAL)
    for cc in "CDEFGM":
        poner(COT, f"{cc}{tot_cot}", None, relleno=RELLENO_TOTAL)
    for cc, fm in (("H", MM), ("I", MM), ("J", MM), ("K", MM), ("L", MM2)):
        poner(COT, f"{cc}{tot_cot}", f"=SUM({cc}{rf0}:{cc}{rf1})", fm, True, RELLENO_TOTAL)
    comentar(COT, f"L{tot_cot}", "Control: tiene que dar cero. Lo puesto en planta cuadra con la hoja Inversión.")

    info_cot = tot_cot + 2
    fila_robot = [
        ("A", "R-501", None, "center"),
        ("B", "Celda robotizada de encanastado y paletizado R-501 (etapa posterior, NO suma a la inversión)", None, None),
        ("C", "ABB Robotics (IRB 460) + integrador local", None, None),
        ("D", "Suecia / China (FOB), integración en Bogotá", None, None),
        ("E", "Importado (etapa 2)", None, "center"),
        ("F", "USD", None, "center"),
        ("G", "FOB Puerto origen", None, "center"),
        ("H", 148.0, MM, None),
        ("I", 10.0, MM, None),
        ("J", 22.0, MM, None),
        ("K", f"=H{info_cot}+I{info_cot}+J{info_cot}", MM, None),
        ("L", None, None, None),
        ("M", "Solo informativo, no entra en la inversión inicial (unos 180,0 M en equipos; 210,0 M con montaje y "
              "contingencia). Se deja reservado el nodo #20 de EtherNet/IP.", None, None),
    ]
    for cc, v, fm, al in fila_robot:
        poner(COT, f"{cc}{info_cot}", v, fm, cc == "K", RELLENO_SECCION, al)
    nota(COT, f"A{info_cot + 2}", "Los rubros importados ya incluyen flete internacional, seguro, arancel, "
                                  "nacionalización y transporte hasta Guasca (Cundinamarca).")
    COT.freeze_panes = "C5"

    # ======================================================================= Flujo de caja
    titulo(FLU, "Flujo de caja del proyecto",
           "Solo lo que cambia frente a hoy (flujo incremental). Millones de COP de 2026.")
    fl = hoja("Flujo de caja")
    anchos(FLU, [52, 13, 13, 13, 13, 13, 13])
    encabezado(FLU, 4, ["Concepto", "Año 0", "Año 1", "Año 2", "Año 3", "Año 4", "Año 5"])
    A = "CDEFG"  # años 1..5
    poner(FLU, "A5", "Rampa de ventas")
    poner(FLU, "B5", None)
    for t, cc in enumerate(A, start=1):
        poner(FLU, f"{cc}5", f"={R['rampa'][t]}", P0)
    poner(FLU, "A6", "Margen de contribución adicional")
    poner(FLU, "A7", "Costos de operación")
    poner(FLU, "A8", "Resultado operativo (EBITDA)", negrita=True)
    poner(FLU, "A9", "Depreciación (no es salida de caja)")
    poner(FLU, "A10", "Impuesto de renta")
    poner(FLU, "A11", "Capital de trabajo requerido")
    poner(FLU, "A12", "Variación del capital de trabajo")
    poner(FLU, "A13", "Recuperación del capital de trabajo y valor residual")
    poner(FLU, "A14", "Inversión y margen perdido por la parada")
    poner(FLU, "A15", "Flujo antes de impuestos", negrita=True, relleno=RELLENO_TOTAL)
    poner(FLU, "A16", "Flujo después de impuestos", negrita=True, relleno=RELLENO_TOTAL)
    poner(FLU, "A17", "Flujo después de impuestos acumulado")
    for fr in range(6, 14):
        poner(FLU, f"B{fr}", None)
    poner(FLU, "B11", 0, MM, color=NEGRO)
    poner(FLU, "B14", f"=-{R['desembolso']}", MM)
    for t, cc in enumerate(A, start=1):
        prev = "B" if t == 1 else A[t - 2]
        poner(FLU, f"{cc}6", f"={cc}5*{R['margen_adic']}", MM)
        poner(FLU, f"{cc}7", f"=-{R['opex']}", MM)
        poner(FLU, f"{cc}8", f"={cc}6+{cc}7", MM, True)
        poner(FLU, f"{cc}9", "=$B$22", MM)
        poner(FLU, f"{cc}10", f"=-MAX(0,{R['renta']}*({cc}8-{cc}9))", MM)
        poner(FLU, f"{cc}11", f"={cc}5*$B$23", MM)
        poner(FLU, f"{cc}12", f"=-({cc}11-{prev}11)", MM)
        poner(FLU, f"{cc}13", f"=IF({t}={R['horizonte']},{cc}11+$B$24,0)", MM)
        poner(FLU, f"{cc}14", None)
        poner(FLU, f"{cc}15", f"={cc}8+{cc}12+{cc}13", MM, True, RELLENO_TOTAL)
        poner(FLU, f"{cc}16", f"={cc}8+{cc}10+{cc}12+{cc}13", MM, True, RELLENO_TOTAL)
        poner(FLU, f"{cc}17", f"={prev}17+{cc}16", MM)
    poner(FLU, "B15", "=B14", MM, True, RELLENO_TOTAL)
    poner(FLU, "B16", "=B14", MM, True, RELLENO_TOTAL)
    poner(FLU, "B17", "=B16", MM)
    nota(FLU, "A18", "Entre paréntesis, la plata que sale. El impuesto se calcula sobre el EBITDA menos la depreciación.")

    seccion(FLU, 20, "De dónde salen algunas filas")
    encabezado(FLU, 21, ["Concepto", "M COP"])
    poner(FLU, "A22", "Depreciación anual (equipos a 10 años + software a 5 años)")
    poner(FLU, "B22", f"={R['clase_eq']}/{R['vida_eq']}+{R['clase_sw']}/{R['vida_sw']}", MM)
    poner(FLU, "A23", "Capital de trabajo a plena producción")
    poner(FLU, "B23", f"={R['ventas_adic']}*{R['cartera']}/{R['base_dias']}"
                      f"+{R['cv_adic']}*({R['inventario']}-{R['proveedores']})/{R['base_dias']}", MM)
    poner(FLU, "A24", "Valor residual en libros de los equipos en el año 5")
    poner(FLU, "B24", f"={R['clase_eq']}*(1-{R['horizonte']}/{R['vida_eq']})", MM)

    seccion(FLU, 26, "Indicadores")
    encabezado(FLU, 27, ["Indicador", "Después de impuestos", "Antes de impuestos"])
    poner(FLU, "A28", "Valor presente neto (VPN) al 15 %", negrita=True)
    poner(FLU, "B28", f"=B16+NPV({R['tasa']},C16:G16)", MM, True, RELLENO_CLAVE)
    poner(FLU, "C28", f"=B15+NPV({R['tasa']},C15:G15)", MM)
    poner(FLU, "A29", "Tasa interna de retorno (TIR)", negrita=True)
    poner(FLU, "B29", '=IFERROR(IRR(B16:G16),"negativa")', P1, True, RELLENO_CLAVE)
    poner(FLU, "C29", '=IFERROR(IRR(B15:G15),"negativa")', P1)
    poner(FLU, "A30", "Tiempo para recuperar la inversión", negrita=True)
    poner(FLU, "B30", recuperacion("B16:G16", "B17:G17"), ANOS, True, RELLENO_CLAVE)
    # acumulado antes de impuestos en una fila auxiliar
    poner(FLU, "A34", "Acumulado antes de impuestos (solo para calcular la recuperación)")
    FLU["A34"].font = F_NOTA
    poner(FLU, "B34", "=B15", MM)
    for t, cc in enumerate(A, start=1):
        prev = "B" if t == 1 else A[t - 2]
        poner(FLU, f"{cc}34", f"={prev}34+{cc}15", MM)
    poner(FLU, "C30", recuperacion("B15:G15", "B34:G34"), ANOS)
    poner(FLU, "A31", "Relación beneficio/costo")
    poner(FLU, "B31", "=(B28-B16)/-B16", F2)
    poner(FLU, "C31", "—", alinear="center")
    poner(FLU, "A32", "Ventas mínimas para que el VPN no sea negativo (% del plan)")
    poner(FLU, "B32", round(r["eq_vol"], 4), P1)
    comentar(FLU, "B32", "Este valor no es fórmula: sale del modelo en Python. Para comprobarlo aquí: Datos > Análisis de hipótesis > "
                         "Buscar objetivo; poner en 0 el VPN de la columna «Escenario propio» (hoja Sensibilidad) "
                         "cambiando su factor de volumen.")
    poner(FLU, "C32", "—", alinear="center")
    poner(FLU, "A33", "Vasos mínimos, con las bolsas al 100 % (% del plan)")
    poner(FLU, "B33", round(r["eq_vasos"], 4), P1)
    comentar(FLU, "B33", "Igual que el volumen de equilibrio, pero cambiando el factor de vasos "
                         "de la columna «Escenario propio».")
    poner(FLU, "C33", "—", alinear="center")
    R.update(vpn=fl("B28"), tir=fl("B29"), rec=fl("B30"), bc=fl("B31"), eq_vol=fl("B32"), eq_vasos=fl("B33"),
             vpn_antes=fl("C28"), tir_antes=fl("C29"), dep=fl("B22"), ct_pleno=fl("B23"), residual=fl("B24"))
    FLU.freeze_panes = "B5"

    # ======================================================================= Sensibilidad
    construir_sensibilidad(SEN, R, r)

    # ======================================================================= Financiación
    titulo(FIN, "Financiación: crédito y pagos por hitos", "Millones de COP.")
    fi = hoja("Financiación")
    anchos(FIN, [34, 14, 14, 14, 14, 16, 16, 16])
    seccion(FIN, 4, "Crédito bancario")
    poner(FIN, "A5", "Monto del crédito")
    poner(FIN, "B5", f"={R['cred_pct']}*{R['capex']}", MM)
    poner(FIN, "A6", "Cuota anual después de la gracia")
    poner(FIN, "B6", f"=B5*{R['cred_tasa']}/(1-(1+{R['cred_tasa']})^-({R['cred_anos']}-{R['cred_gracia']}))", MM)
    encabezado(FIN, 8, ["Año", "Intereses", "Abono a capital", "Cuota", "Saldo",
                        "Flujo del proyecto después de impuestos", "Ahorro tributario de intereses",
                        "Flujo después de la deuda"])
    FIN.row_dimensions[8].height = 42
    poner(FIN, "A9", 0, '0', color=NEGRO, alinear="center")
    for cc in "BCD":
        poner(FIN, f"{cc}9", None)
    poner(FIN, "E9", "=B5", MM)
    for cc in "FGH":
        poner(FIN, f"{cc}9", None)
    for t in range(1, 6):
        fr = 9 + t
        cf = "CDEFG"[t - 1]
        poner(FIN, f"A{fr}", t, '0', color=NEGRO, alinear="center")
        poner(FIN, f"B{fr}", f"=E{fr - 1}*{R['cred_tasa']}", MM)
        poner(FIN, f"D{fr}", f"=IF(A{fr}<={R['cred_gracia']},B{fr},$B$6)", MM)
        poner(FIN, f"C{fr}", f"=D{fr}-B{fr}", MM)
        poner(FIN, f"E{fr}", f"=MAX(E{fr - 1}-C{fr},0)", MM)
        poner(FIN, f"F{fr}", f"='Flujo de caja'!{cf}16-IF(A{fr}={R['cred_anos']},'Flujo de caja'!{cf}13,0)", MM)
        poner(FIN, f"G{fr}", f"={R['renta']}*B{fr}", MM)
        poner(FIN, f"H{fr}", f"=F{fr}+G{fr}-D{fr}", MM, True)
    nota(FIN, "A15", "El flujo del proyecto excluye la recuperación del capital de trabajo y el valor residual del año 5.")

    seccion(FIN, 17, "Pagos por hitos del contrato")
    encabezado(FIN, 18, ["Hito", "Semana", "Porcentaje", "Valor (M COP)"])
    hitos = p["finanzas"]["pagos_hitos"]
    for i, (nombre, sem, pc) in enumerate(hitos):
        fr = 19 + i
        poner(FIN, f"A{fr}", nombre)
        poner(FIN, f"B{fr}", sem, N0, alinear="center")
        poner(FIN, f"C{fr}", pc, P0)
        poner(FIN, f"D{fr}", f"=C{fr}*{R['capex']}", MM)
    ft = 19 + len(hitos)
    poner(FIN, f"A{ft}", "Total", negrita=True, relleno=RELLENO_TOTAL)
    poner(FIN, f"B{ft}", None, relleno=RELLENO_TOTAL)
    poner(FIN, f"C{ft}", f"=SUM(C19:C{ft - 1})", P0, True, RELLENO_TOTAL)
    poner(FIN, f"D{ft}", f"=SUM(D19:D{ft - 1})", MM, True, RELLENO_TOTAL)
    R["credito_filas"] = (10, 14)

    # ======================================================================= Resumen
    construir_resumen(res, R, wb)
    for ws in wb.worksheets:
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
    wb.calculation.fullCalcOnLoad = True
    return wb


def redondeo(x: str) -> str:
    """Redondeo al entero con empates al par, igual que round() de Python en modelo.py.

    ROUND de Excel lleva los empates (x,5) hacia arriba; con 923.700 bolsas de YB-200 y 1,5 % de no
    conformes el resultado es 909.844,5 y Excel daría una unidad más que el modelo."""
    return f"IF(MOD({x},1)=0.5,2*ROUND(({x})/2,0),ROUND({x},0))"


def recuperacion(flujos: str, acumulados: str) -> str:
    """Años hasta recuperar la inversión, como modelo.recuperacion(), con IF anidados."""
    f0, f1 = flujos.split(":")
    a0, _ = acumulados.split(":")
    fila_f, fila_a = f0[1:], a0[1:]
    cols = "BCDEFG"
    expr = '"más de 5 años"'
    for t in range(5, 0, -1):
        expr = (f"IF({cols[t]}{fila_a}>=0,{t - 1}+(-{cols[t - 1]}{fila_a})/{cols[t]}{fila_f},{expr})")
    return "=" + expr


ESCENARIOS = [
    # (nombre corto, nombre largo, vol, vasos, precio, leche, capex, horas sw, residual)
    ("Base", "Base", 1, 1, 1, 1, 1, 1, 1),
    ("Volumen 90 %", "Volumen vendido al 90 %", 0.9, 1, 1, 1, 1, 1, 1),
    ("Volumen 80 %", "Volumen vendido al 80 %", 0.8, 1, 1, 1, 1, 1, 1),
    ("Vasos 90 %", "Vasos vendidos al umbral de las cartas de intención (bolsas al 100 %)", 1, "cartas", 1, 1, 1, 1, 1),
    ("Vasos 80 %", "Vasos vendidos al 80 % (bolsas al 100 %)", 1, 0.8, 1, 1, 1, 1, 1),
    ("Precio −5 %", "Precio de venta −5 %", 1, 1, 0.95, 1, 1, 1, 1),
    ("Precio +5 %", "Precio de venta +5 %", 1, 1, 1.05, 1, 1, 1, 1),
    ("Leche +10 %", "Leche cruda +10 %", 1, 1, 1, 1.10, 1, 1, 1),
    ("Leche −10 %", "Leche cruda −10 %", 1, 1, 1, 0.90, 1, 1, 1),
    ("Inversión +10 %", "Inversión +10 %", 1, 1, 1, 1, 1.10, 1, 1),
    ("Inversión −10 %", "Inversión −10 %", 1, 1, 1, 1, 0.90, 1, 1),
    ("Software +30 %", "Horas de software +30 %", 1, 1, 1, 1, 1, 1.30, 1),
    ("Sin residual", "Sin valor residual", 1, 1, 1, 1, 1, 1, 0),
    ("Escenario propio", "Escenario propio: cambie los factores amarillos", 1, 1, 1, 1, 1, 1, 1),
]


def construir_sensibilidad(ws, R, r):
    titulo(ws, "¿Qué pasa con el VPN si algo sale distinto?",
           "Cada columna vuelve a calcular todo el proyecto con los factores de las filas 5 a 11. Millones de COP.")
    n = len(ESCENARIOS)
    cols = [col(2 + i) for i in range(n)]
    anchos(ws, [46] + [12] * n)
    encabezado(ws, 4, ["Factor"] + [e[0] for e in ESCENARIOS])
    ws.row_dimensions[4].height = 30
    etiquetas = ["Volumen vendido (todas las referencias)", "Volumen de vasos (YV-150 y YV-300)", "Precio de venta",
                 "Costo de la leche cruda", "Inversión", "Horas de desarrollo de software",
                 "¿Con valor residual? (1 = sí, 0 = no)"]
    for i, et in enumerate(etiquetas):
        poner(ws, f"A{5 + i}", et)
    for j, e in enumerate(ESCENARIOS):
        cc = cols[j]
        libre = e[0] == "Escenario propio"
        for i, v in enumerate(e[2:]):
            fr = 5 + i
            if v == "cartas":
                poner(ws, f"{cc}{fr}", f"={R['cartas']}", P0)
            else:
                poner(ws, f"{cc}{fr}", v, '0' if i == 6 else P0, relleno=RELLENO_CLAVE if libre else None)
            if v != 1 and not libre:
                ws[f"{cc}{fr}"].fill = PatternFill("solid", fgColor="FCE4D6")
    seccion(ws, 13, "Cálculo")
    filas = {}
    fr = 14

    def fila(clave, etiqueta, plantilla, fmt=MM, negrita=False, relleno=None):
        nonlocal fr
        poner(ws, f"A{fr}", etiqueta, negrita=negrita, relleno=relleno)
        for j, cc in enumerate(cols):
            v = {"vol": f"{cc}$5", "vasos": f"{cc}$6", "precio": f"{cc}$7", "leche": f"{cc}$8", "capex_f": f"{cc}$9",
                 "hsw": f"{cc}$10", "resid": f"{cc}$11", **{k: f"{cc}{x}" for k, x in filas.items()}}
            poner(ws, f"{cc}{fr}", "=" + plantilla.format(**v, **R["_plano"]), fmt, negrita, relleno)
        filas[clave] = fr
        fr += 1

    # referencias planas para format()
    plano = {k: v for k, v in R.items() if isinstance(v, str)}
    for ref, d in R["refs"].items():
        t = ref.replace("-", "")
        for k, v in d.items():
            plano[f"{t}_{k}"] = v
        plano[f"{t}_llen"] = R["pro"][ref]["llenadas"]
    for t, v in R["rampa"].items():
        plano[f"r{t}"] = v
    R["_plano"] = plano

    fila("m_act", "Margen actual", "{act_conformes}*{precio_act}*{precio}/1000000"
                                   "-{act_llenadas}*({cv_act}+{leche_act}*({leche}-1))/1000000")
    fila("v_act", "Ventas actuales", "{act_conformes}*{precio_act}*{precio}/1000000")
    for ref in R["refs"]:
        t = ref.replace("-", "")
        fv = "{vol}" + ("" if ref == "YB-200" else "*{vasos}")
        fila(f"l_{t}", f"{ref}: unidades llenadas", "{" + t + "_llen}*" + fv, N0)
        fila(f"c_{t}", f"{ref}: unidades conformes", redondeo("{l_" + t + "}*(1-{nc_pro})"), N0)
        fila(f"v_{t}", f"{ref}: ventas", "{c_" + t + "}*{" + t + "_precio}*{precio}/1000000")
        fila(f"k_{t}", f"{ref}: costo variable", "{l_" + t + "}*({" + t + "_cv}+{" + t + "_leche}*({leche}-1))/1000000")
    fila("ventas_adic_s", "Ventas adicionales", "{v_YB200}+{v_YV150}+{v_YV300}-{v_act}")
    fila("cv_adic_s", "Costo variable adicional",
         "{k_YB200}+{k_YV150}+{k_YV300}-{act_llenadas}*({cv_act}+{leche_act}*({leche}-1))/1000000")
    fila("m_adic", "Margen de contribución adicional", "{ventas_adic_s}-{cv_adic_s}", negrita=True)
    fila("capex_s", "Inversión total",
         "({equipos}+{ingenieria}+({hsw}-1)*{sw_valor}+{montaje})*(1+{cont_pct})*{capex_f}")
    fila("csw", "Clase software", "('Inversión'!$C$51/(1+{cont_pct})-{sw_valor}+{sw_valor}*{hsw})*(1+{cont_pct})*{capex_f}")
    fila("dep_s", "Depreciación anual", "({capex_s}-{csw})/{vida_eq}+{csw}/{vida_sw}")
    fila("res_s", "Valor residual", "({capex_s}-{csw})*(1-{horizonte}/{vida_eq})*{resid}")
    fila("ct_s", "Capital de trabajo pleno",
         "{ventas_adic_s}*{cartera}/{base_dias}+{cv_adic_s}*({inventario}-{proveedores})/{base_dias}")
    fila("f0", "Flujo año 0", "-({capex_s}+{m_act}/{dias}*{dias_parada})", negrita=True)
    for t in range(1, 6):
        prev = "0" if t == 1 else "{r" + str(t - 1) + "}"
        eb = "({r" + str(t) + "}*{m_adic}-{opex})"
        final = "+{r5}*{ct_s}+{res_s}" if t == 5 else ""
        fila(f"f{t}", f"Flujo año {t}",
             f"{eb}-MAX(0,{{renta}}*({eb}-{{dep_s}}))-({{r{t}}}-{prev})*{{ct_s}}{final}", negrita=True)
    for t in range(0, 6):
        prev = "" if t == 0 else "{a" + str(t - 1) + "}+"
        fila(f"a{t}", f"Acumulado año {t}", prev + "{f" + str(t) + "}")
    fr += 1
    seccion(ws, fr, "Resultados")
    fr += 1
    fila("vpn_s", "VPN al 15 %", "{f0}+NPV({tasa},{f1}:{f5})", negrita=True, relleno=RELLENO_TOTAL)
    fila("dvpn", "Cambio frente a la base", "{vpn_s}-$B$" + str(fr - 1))
    poner(ws, f"A{fr}", "TIR", negrita=True)
    for cc in cols:
        poner(ws, f"{cc}{fr}", f'=IFERROR(IRR({cc}{filas["f0"]}:{cc}{filas["f5"]}),"negativa")', P1, True)
    filas["tir_s"] = fr
    fr += 1
    poner(ws, f"A{fr}", "Recuperación", negrita=True)
    for cc in cols:
        f = [f"{cc}{filas[f'f{t}']}" for t in range(6)]
        a = [f"{cc}{filas[f'a{t}']}" for t in range(6)]
        expr = '"más de 5 años"'
        for t in range(5, 0, -1):
            expr = f"IF({a[t]}>=0,{t - 1}+(-{a[t - 1]})/{f[t]},{expr})"
        poner(ws, f"{cc}{fr}", "=" + expr, ANOS, True)
    filas["rec_s"] = fr
    R["sens_filas"] = filas
    R["sens_cols"] = cols
    nota(ws, f"A{fr + 2}", "En naranja, el factor que cambia en cada escenario. En la última columna puede poner sus "
                           "propios factores (celdas amarillas) y ver qué pasa.")
    nota(ws, f"A{fr + 3}", "El escenario «Vasos 90 %» usa el mínimo de las cartas de intención de la hoja Supuestos.")
    ws.freeze_panes = "B5"

    # gráfico de barras horizontales del VPN por escenario (sin el escenario libre)
    ch = BarChart()
    ch.type = "bar"
    ch.title = "VPN después de impuestos por escenario (M COP)"
    datos = Reference(ws, min_col=2, max_col=1 + n - 1, min_row=filas["vpn_s"], max_row=filas["vpn_s"])
    cats = Reference(ws, min_col=2, max_col=1 + n - 1, min_row=4, max_row=4)
    ch.add_data(datos, from_rows=True, titles_from_data=False)
    ch.set_categories(cats)
    ch.legend = None
    ch.y_axis.numFmt = "#,##0"
    ch.x_axis.scaling.orientation = "maxMin"
    ch.height, ch.width = 10, 18
    ch.series[0].graphicalProperties.solidFill = "1F3864"
    ch.dataLabels = DataLabelList()
    ch.dataLabels.showVal = True
    ch.dataLabels.numFmt = "#,##0"
    grafico_ejes(ch)
    R["graf_sens"] = ch


def construir_resumen(ws, R, wb):
    titulo(ws, "Presupuesto: transformación digital de la línea de yogur de La Hacienda",
           "Cremia Automations · Elaboró: Cristian Stiven Hoyos Peralta, líder financiero y comercial · "
           "Diciembre de 2026 · Millones de COP de 2026, sin IVA")
    anchos(ws, [58, 16, 30, 30])
    seccion(ws, 4, "Lo más importante")
    encabezado(ws, 5, ["Indicador", "Valor"])
    kpis = [
        ("Inversión total", f"={R['capex']}", MM),
        ("Lo que sale de caja en el año 0 (inversión más días de parada)", f"={R['desembolso']}", MM),
        ("Horas de ingeniería", f"={R['ing_horas']}", N0),
        ("Valor de la ingeniería", f"={R['ing_valor']}", MM),
        ("Margen adicional al año, a plena producción", f"={R['margen_adic']}", MM),
        ("Costos de operación que se suman al año", f"={R['opex']}", MM),
        ("VPN después de impuestos (tasa del 15 %)", f"={R['vpn']}", MM),
        ("TIR después de impuestos", f"={R['tir']}", P1),
        ("Tiempo para recuperar la inversión", f"={R['rec']}", ANOS),
        ("Relación beneficio/costo", f"={R['bc']}", F2),
        ("Ventas mínimas para que el VPN no sea negativo (% del plan)", f"={R['eq_vol']}", P1),
        ("Vasos mínimos, con las bolsas al 100 % (% del plan)", f"={R['eq_vasos']}", P1),
    ]
    for i, (et, fm, f) in enumerate(kpis):
        clave = et.startswith(("Inversión total", "VPN", "TIR"))
        poner(ws, f"A{6 + i}", et, negrita=clave)
        poner(ws, f"B{6 + i}", fm, f, clave, RELLENO_TOTAL if clave else None)
    R["res_kpi"] = {k: 6 + i for i, (k, _, _) in enumerate(kpis)}

    seccion(ws, 19, "Qué hay en cada hoja")
    guia = [
        ("Supuestos", "Los datos de entrada: precios, costos, personal, tasas y crédito."),
        ("Inversión", "En qué se gasta la inversión: equipos, software, ingeniería, montaje y contingencia."),
        ("Cotizaciones", "Origen, moneda, condición de entrega (FOB/DDP), transporte e importación de los 20 rubros."),
        ("Ingeniería", "Las horas de cada integrante por paquete, las tarifas y los dos contratos."),
        ("Producción", "Cuánto se produce y se vende hoy y con la propuesta."),
        ("Operación", "Lo que cuesta cada año mantener la propuesta andando."),
        ("Flujo de caja", "Los 5 años del proyecto y sus indicadores: VPN, TIR y recuperación."),
        ("Sensibilidad", "13 escenarios (menos ventas, leche más cara...) y una columna para probar los suyos."),
        ("Financiación", "El crédito del 70 % y los pagos por hitos del contrato."),
    ]
    encabezado(ws, 20, ["Hoja", "Qué contiene", "", ""])
    ws.merge_cells("B20:D20")
    for i, (h, t) in enumerate(guia):
        c = poner(ws, f"A{21 + i}", h, negrita=True)
        c.hyperlink = f"#'{h}'!A1"
        c.font = Font(name=FUENTE, size=10, bold=True, color="0563C1", underline="single")
        poner(ws, f"B{21 + i}", t)
        ws.merge_cells(f"B{21 + i}:D{21 + i}")
    f = 21 + len(guia) + 1
    seccion(ws, f, "Colores")
    conv = [("Azul", "Datos de entrada: se pueden cambiar para probar escenarios.", AZUL, None),
            ("Negro", "Fórmulas: mejor no tocarlas.", NEGRO, None),
            ("Fondo amarillo", "Los resultados que más importan.", NEGRO, RELLENO_CLAVE)]
    for i, (a, b, colr, rel) in enumerate(conv):
        poner(ws, f"A{f + 1 + i}", a, color=colr, relleno=rel)
        poner(ws, f"B{f + 1 + i}", b)
        ws.merge_cells(f"B{f + 1 + i}:D{f + 1 + i}")
    f += len(conv) + 2
    nota(ws, f"A{f}", "Las cifras oficiales de la propuesta están en herramientas/parametros.yaml del repositorio. "
                      "Si cambia algo aquí, sirve para explorar,")
    nota(ws, f"A{f + 1}", "pero no cambia los documentos. Los valores entre paréntesis son negativos.")

    # gráfico 1: flujo de caja anual y acumulado
    FLU = wb["Flujo de caja"]
    ch = BarChart()
    ch.type = "col"
    ch.title = "Flujo de caja después de impuestos (M COP)"
    for fila_ in (16, 17):
        ch.add_data(Reference(FLU, min_col=1, max_col=7, min_row=fila_, max_row=fila_), from_rows=True,
                    titles_from_data=True)
    ch.set_categories(Reference(FLU, min_col=2, max_col=7, min_row=4, max_row=4))
    ch.series[0].graphicalProperties.solidFill = "1F3864"
    ch.series[1].graphicalProperties.solidFill = "9DC3E6"
    ch.y_axis.numFmt = "#,##0"
    ch.legend.position = "b"
    ch.height, ch.width = 8, 16
    grafico_ejes(ch)
    ws.add_chart(ch, "F4")

    # gráfico 2: composición de la inversión
    INV = wb["Inversión"]
    ch2 = BarChart()
    ch2.type = "bar"
    ch2.title = "¿En qué se va la inversión? (M COP)"
    ch2.add_data(Reference(INV, min_col=3, min_row=38, max_row=44), titles_from_data=False)
    ch2.set_categories(Reference(INV, min_col=2, min_row=38, max_row=44))
    ch2.legend = None
    ch2.x_axis.scaling.orientation = "maxMin"
    ch2.y_axis.numFmt = "#,##0"
    ch2.series[0].graphicalProperties.solidFill = "2E75B6"
    ch2.dataLabels = DataLabelList()
    ch2.dataLabels.showVal = True
    ch2.dataLabels.numFmt = "#,##0"
    ch2.height, ch2.width = 8, 16
    grafico_ejes(ch2)
    ws.add_chart(ch2, "F21")

    # gráfico 3: sensibilidad
    ch3 = R["graf_sens"]
    ws.add_chart(ch3, "F38")
    wb["Sensibilidad"].add_chart(_copiar_sens(wb["Sensibilidad"], R), f"A{R['sens_filas']['rec_s'] + 5}")


def _copiar_sens(ws, R):
    n = len(ESCENARIOS)
    ch = BarChart()
    ch.type = "bar"
    ch.title = "VPN después de impuestos por escenario (M COP)"
    fila_vpn = R["sens_filas"]["vpn_s"]
    ch.add_data(Reference(ws, min_col=2, max_col=n, min_row=fila_vpn, max_row=fila_vpn), from_rows=True,
                titles_from_data=False)
    ch.set_categories(Reference(ws, min_col=2, max_col=n, min_row=4, max_row=4))
    ch.legend = None
    ch.x_axis.scaling.orientation = "maxMin"
    ch.y_axis.numFmt = "#,##0"
    ch.series[0].graphicalProperties.solidFill = "1F3864"
    ch.dataLabels = DataLabelList()
    ch.dataLabels.showVal = True
    ch.dataLabels.numFmt = "#,##0"
    ch.height, ch.width = 10, 18
    grafico_ejes(ch)
    return ch


# --------------------------------------------------------------------------- verificación
def verificar(ruta: Path = SALIDA) -> int:
    """Compara los valores recalculados del libro con los de modelo.py."""
    r = modelo.resultados()
    b = r["base"]
    wb = load_workbook(ruta, data_only=True)
    v = lambda h, c: wb[h][c].value
    if v("Flujo de caja", "B28") is None:
        print("El libro no tiene valores calculados: ábralo y guárdelo en Excel antes de verificar.")
        return 1
    esperado = {
        ("Inversión", "C31"): b["cap"]["total"],
        ("Inversión", "C26"): b["cap"]["equipos"],
        ("Cotizaciones", "K25"): b["cap"]["equipos"],
        ("Cotizaciones", "L25"): 0.0,
        ("Inversión", "C27"): b["cap"]["ingenieria"],
        ("Inversión", "C28"): b["cap"]["montaje"],
        ("Inversión", "C30"): b["cap"]["contingencia"],
        ("Inversión", "C32"): b["cap"]["base_mantenimiento"],
        ("Inversión", "C33"): b["parada"],
        ("Inversión", "C49"): b["cap"]["vasos"],
        ("Inversión", "C51"): b["cap"]["clase_software"],
        ("Inversión", "D45"): 1.0,
        ("Producción", "C11"): b["prod"]["actual"]["margen"],
        ("Producción", "D18"): b["prod"]["propuesta"]["conformes_ano"],
        ("Producción", "G18"): b["prod"]["propuesta"]["margen"],
        ("Producción", "D25"): b["prod"]["margen_adicional"],
        ("Operación", "B7"): b["op"]["domingo"],
        ("Flujo de caja", "B22"): b["dep"],
        ("Flujo de caja", "B23"): b["ct_pleno"],
        ("Flujo de caja", "B24"): b["residual"],
        ("Flujo de caja", "B28"): b["vpn"],
        ("Flujo de caja", "C28"): b["vpn_antes"],
        ("Flujo de caja", "B29"): b["tir"],
        ("Flujo de caja", "C29"): b["tir_antes"],
        ("Flujo de caja", "B30"): b["rec"],
        ("Flujo de caja", "C30"): b["rec_antes"],
        ("Flujo de caja", "B31"): b["bc"],
    }
    for i, x in enumerate(b["prod"]["propuesta"]["refs"].values()):
        esperado[("Producción", f"D{15 + i}")] = x["conformes_ano"]
    ing = b["cap"]["ing"]
    for i, (k, x) in enumerate(ing["personas"].items()):
        esperado[("Ingeniería", f"F{5 + i}")] = x["horas"]
    esperado[("Ingeniería", "F11")] = ing["horas"]
    esperado[("Ingeniería", "J11")] = ing["valor"]
    for t in range(6):
        esperado[("Flujo de caja", f"{'BCDEFG'[t]}16")] = b["despues"][t]
        esperado[("Flujo de caja", f"{'BCDEFG'[t]}15")] = b["antes"][t]
    for i, n in enumerate(b["op"]["partidas"].values()):
        esperado[("Operación", f"B{10 + i}")] = n
    for i, c in enumerate(r["credito"]):
        for cc, k in zip("BCDEFGH", ["interes", "abono", "cuota", "saldo", "flujo_proyecto", "escudo", "despues_deuda"]):
            esperado[("Financiación", f"{cc}{10 + i}")] = c[k]
    # costo variable por unidad calculado con precios y recetas
    sup = wb["Supuestos"]
    p = modelo.cargar()
    for fila_ in range(1, sup.max_row + 1):
        if sup[f"A{fila_}"].value == "Costo variable total":
            for j, d in enumerate(p["propuesta"]["referencias"].values()):
                esperado[("Supuestos", f"{col(2 + j)}{fila_}")] = d["costo_variable"]
        if sup[f"A{fila_}"].value == "Costo de la leche por bolsa":
            esperado[("Supuestos", f"B{fila_}")] = p["propuesta"]["leche_cop_bolsa_actual"]
    # sensibilidad: los 13 escenarios del modelo, en el mismo orden
    hs = wb["Sensibilidad"]
    fila_vpn = fila_tir = None
    for fila_ in range(1, hs.max_row + 1):
        if hs[f"A{fila_}"].value == "VPN al 15 %":
            fila_vpn = fila_
        if hs[f"A{fila_}"].value == "TIR":
            fila_tir = fila_
    for j, s in enumerate(r["sens"].values()):
        esperado[("Sensibilidad", f"{col(2 + j)}{fila_vpn}")] = s["vpn"]
        esperado[("Sensibilidad", f"{col(2 + j)}{fila_tir}")] = s["tir"]
    errores = 0
    for (h, c), e in esperado.items():
        x = v(h, c)
        if e is None:
            ok = isinstance(x, str)
        else:
            ok = isinstance(x, (int, float)) and abs(x - e) <= 1e-6
        if not ok:
            errores += 1
            print(f"DIFERENCIA {h}!{c}: libro {x!r}, modelo {e!r}")
    print(f"{len(esperado)} celdas comparadas con modelo.py; {errores} diferencias.")
    return 1 if errores else 0


def main():
    if "--verificar" in sys.argv:
        sys.exit(verificar())
    p = modelo.cargar()
    r = modelo.resultados(p)
    wb = construir(p, r)
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    wb.save(SALIDA)
    print(f"Escrito {SALIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
