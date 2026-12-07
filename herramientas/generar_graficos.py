"""Genera los gráficos financieros de la propuesta económica a partir de herramientas/modelo.py.

Escribe en 3-planeacion-y-evaluacion-del-proyecto/imagenes/:
  - inversion_composicion.png: en qué se invierte (cinco grupos de la tabla capex_grupos);
  - flujo_de_caja.png: flujo anual después de impuestos y flujo acumulado;
  - sensibilidad_vpn.png: VPN después de impuestos en cada escenario de sensibilidad.

Como las cifras salen del modelo, los gráficos se regeneran cada vez que cambia parametros.yaml.

Uso:  .venv\\Scripts\\python.exe -X utf8 herramientas\\generar_graficos.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import modelo  # noqa: E402
from modelo import m, pct  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "3-planeacion-y-evaluacion-del-proyecto" / "imagenes"

# Paleta: azul para valores positivos o neutros, naranja para negativos, gris para texto y ejes.
AZUL, AZUL_OSCURO, NARANJA = "#257de0", "#0f4a96", "#f47230"
TINTA, TINTA_2, REJILLA = "#191919", "#666666", "#e5e5e5"

_fuentes = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams.update({
    "font.family": "Arial" if "Arial" in _fuentes else "DejaVu Sans",
    "font.size": 10,
    "axes.edgecolor": TINTA_2,
    "axes.labelcolor": TINTA_2,
    "xtick.color": TINTA_2,
    "ytick.color": TINTA_2,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.titlecolor": TINTA,
    "axes.titlelocation": "left",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
})


def _miles(x, _=None):
    return m(x, 0)


def _guardar(fig, nombre):
    SALIDA.mkdir(parents=True, exist_ok=True)
    ruta = SALIDA / nombre
    fig.savefig(ruta, facecolor="white")
    plt.close(fig)
    return ruta


def _nota(fig, texto):
    fig.text(0.01, -0.02, texto, color=TINTA_2, fontsize=8, ha="left", va="top", wrap=True)


def grafico_inversion(r):
    cap = r["base"]["cap"]
    g = cap["grupos"]
    datos = [
        ("Equipos de proceso", g["proceso"]),
        ("Envasado, inspección y transporte", g["envasado"]),
        ("Instrumentación, control, nodo de borde,\nnube y licencia del PLC", g["instrumentacion"] + g["control"]),
        ("Ingeniería de Cremia", cap["ingenieria"]),
        ("Montaje y contingencia", cap["montaje"] + cap["contingencia"]),
    ]
    datos.sort(key=lambda x: x[1])
    total = cap["total"]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    y = range(len(datos))
    ax.barh(y, [v for _, v in datos], color=AZUL, height=0.6, edgecolor="white", linewidth=2)
    ax.set_yticks(list(y), [n for n, _ in datos])
    for i, (_, v) in enumerate(datos):
        ax.text(v + total * 0.008, i, f"{m(v)}  ({pct(v / total)})", va="center", color=TINTA, fontsize=9)
    ax.set_xlim(0, max(v for _, v in datos) * 1.3)
    ax.xaxis.set_major_formatter(_miles)
    ax.set_xlabel("Millones de COP")
    ax.grid(axis="x", color=REJILLA)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    ax.set_title(f"¿En qué se invierten los COP {m(total)} millones?")
    _nota(fig, "Fuente: herramientas/modelo.py. Valores sin IVA.")
    return _guardar(fig, "inversion_composicion.png")


def grafico_flujo(r):
    b = r["base"]
    f = b["despues"]
    acum, s = [], 0.0
    for x in f:
        s += x
        acum.append(s)
    anos = list(range(len(f)))
    fig, ax = plt.subplots(figsize=(8, 4.2))
    colores = [NARANJA if x < 0 else AZUL for x in f]
    ax.bar(anos, f, color=colores, width=0.55, edgecolor="white", linewidth=2, label="Flujo del año", zorder=2)
    ax.plot(anos, acum, color=TINTA, linewidth=2, marker="o", markersize=6, label="Flujo acumulado", zorder=3)
    ax.axhline(0, color=TINTA_2, linewidth=1, zorder=1)
    for x, v in zip(anos, f):
        if v < 0:  # la inversión: etiqueta dentro de la barra, lejos del eje y de la línea
            ax.text(x, v * 0.5, m(v), ha="center", va="center", color="white", fontsize=9, fontweight="bold")
        else:
            ax.text(x - 0.16, v + 40, m(v), ha="right", va="bottom", color=TINTA, fontsize=9)
    rec = b["rec"]
    ax.axvline(rec, color=TINTA_2, linestyle=":", linewidth=1.2, zorder=1)
    ax.annotate(f"Recuperación:\n{m(rec)} años", xy=(rec, 0), xytext=(rec + 0.3, -700),
                color=TINTA, fontsize=9, arrowprops=dict(arrowstyle="->", color=TINTA_2))
    ax.set_xticks(anos, [f"Año {a}" for a in anos])
    ax.yaxis.set_major_formatter(_miles)
    ax.set_ylabel("Millones de COP")
    ax.grid(axis="y", color=REJILLA, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(axis="x", length=0)
    ax.set_ylim(min(min(f), min(acum)) * 1.18, max(max(f), max(acum)) * 1.15)
    h, l = ax.get_legend_handles_labels()
    ax.legend(h[::-1], l[::-1], loc="upper left", frameon=False)
    ax.set_title("Flujo de caja después de impuestos")
    _nota(fig, f"El año 5 incluye el valor residual de los equipos (COP {m(b['residual'])} millones) y la "
               f"recuperación del capital de trabajo (COP {m(b['ct_pleno'])} millones).\nFuente: herramientas/modelo.py.")
    return _guardar(fig, "flujo_de_caja.png")


CORTOS = {
    "Base": "Base",
    "Volumen vendido al 90 %": "Volumen vendido al 90 %",
    "Volumen vendido al 80 %": "Volumen vendido al 80 %",
    "Vasos vendidos al 80 % (bolsas al 100 %)": "Vasos vendidos al 80 %",
    "Precio de venta −5 %": "Precio de venta −5 %",
    "Precio de venta +5 %": "Precio de venta +5 %",
    "Leche cruda +10 %": "Leche cruda +10 %",
    "Leche cruda −10 %": "Leche cruda −10 %",
    "Inversión +10 %": "Inversión +10 %",
    "Inversión −10 %": "Inversión −10 %",
    "Horas de software +30 %": "Horas de software +30 %",
    "Sin valor residual": "Sin valor residual",
}


def grafico_sensibilidad(r):
    datos = []
    for nombre, s in r["sens"].items():
        corto = CORTOS.get(nombre) or f"Vasos al {pct(r['umbral_cartas'], 0)} (umbral de las cartas)"
        datos.append((corto, s["vpn"]))
    datos.append(("Solo preparación y bolsas", r["solo_bolsas"]["vpn"]))
    datos.sort(key=lambda x: x[1])
    base = r["base"]["vpn"]
    fig, ax = plt.subplots(figsize=(8, 5.4))
    y = list(range(len(datos)))
    colores = [AZUL_OSCURO if n == "Base" else (NARANJA if v < 0 else AZUL) for n, v in datos]
    ax.barh(y, [v for _, v in datos], color=colores, height=0.62, edgecolor="white", linewidth=2, zorder=2)
    ax.set_yticks(y, [n for n, _ in datos])
    for lbl, (n, _) in zip(ax.get_yticklabels(), datos):
        if n == "Base":
            lbl.set_fontweight("bold")
            lbl.set_color(TINTA)
    ancho = max(abs(v) for _, v in datos)
    for i, (_, v) in enumerate(datos):
        ax.text(v + (ancho * 0.015 if v >= 0 else -ancho * 0.015), i, m(v), va="center",
                ha="left" if v >= 0 else "right", color=TINTA, fontsize=9)
    ax.axvline(0, color=TINTA, linewidth=1, zorder=3)
    ax.set_xlim(-ancho * 1.25, ancho * 1.25)
    ax.xaxis.set_major_formatter(_miles)
    ax.set_xlabel("VPN al 15 %, millones de COP (a la derecha de 0 el proyecto crea valor)")
    ax.grid(axis="x", color=REJILLA, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    ax.set_title("VPN después de impuestos en cada escenario")
    _nota(fig, "Barras naranjas: el proyecto destruye valor (VPN negativo). Barra oscura: escenario base.\n"
               "Fuente: herramientas/modelo.py.")
    return _guardar(fig, "sensibilidad_vpn.png")


def main():
    r = modelo.resultados()
    for g in (grafico_inversion, grafico_flujo, grafico_sensibilidad):
        print("Escrito", g(r).relative_to(RAIZ))


if __name__ == "__main__":
    main()
