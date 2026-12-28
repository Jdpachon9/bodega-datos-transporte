import os
import sqlite3
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

from firma import firmar

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(RAIZ, "salidas", "transporte.db")
OUT = os.path.join(RAIZ, "salidas", "visualizaciones")
os.makedirs(OUT, exist_ok=True)

cx = sqlite3.connect(DB)
q = lambda s: cx.execute(s).fetchall()

GRISES = ["#1A1A1A", "#3D3D3D", "#5C5C5C", "#7A7A7A", "#999999", "#B8B8B8", "#D6D6D6"]
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11, "text.color": "black",
    "axes.labelcolor": "black", "xtick.color": "black", "ytick.color": "black",
    "axes.edgecolor": "black", "axes.titlecolor": "black", "figure.facecolor": "white",
})
mil = FuncFormatter(lambda x, p: f"{x:,.0f}".replace(",", "."))

def guardar(fig, nombre):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, nombre), dpi=165, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    firmar(os.path.join(OUT, nombre))
    print("  " + nombre)

d = q("""SELECT g.departamento, SUM(f.toneladas)/1000000.0
         FROM dwh_fact_despacho_carga f JOIN dwh_dim_geografia g
           ON g.geografia_key=f.geo_origen_key
         GROUP BY 1 ORDER BY 2 DESC LIMIT 12""")
fig, ax = plt.subplots(figsize=(11, 6))
nom = [r[0] for r in d][::-1]
val = [r[1] for r in d][::-1]
ax.barh(nom, val, color=GRISES[1], edgecolor="black", linewidth=0.6, height=0.68)
for i, v in enumerate(val):
    ax.text(v + max(val) * 0.012, i, f"{v:,.1f}".replace(",", "."), va="center", fontsize=10)
ax.set_xlabel("Millones de toneladas")
ax.set_title("Volumen de carga movilizada por departamento de origen", fontweight="bold", pad=14)
ax.set_xlim(0, max(val) * 1.13)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.grid(axis="x", linestyle=":", alpha=0.4)
ax.set_axisbelow(True)
guardar(fig, "visual_1_toneladas_por_departamento.png")

d = q("""SELECT t.periodo_aaaamm, COUNT(*), 100.0*SUM(p.flag_sobrepeso)/COUNT(*)
         FROM dwh_fact_pesaje p JOIN dwh_dim_tiempo t ON t.tiempo_key=p.tiempo_key
         GROUP BY 1 HAVING COUNT(*)>=1000 ORDER BY 1""")
fig, ax = plt.subplots(figsize=(12, 5.6))
per = [r[0] for r in d]
pes = [r[1] for r in d]
sob = [r[2] for r in d]
ax.bar(per, pes, color=GRISES[5], edgecolor="black", linewidth=0.5, label="Pesajes registrados")
ax.set_ylabel("Pesajes registrados")
ax.yaxis.set_major_formatter(mil)
ax.tick_params(axis="x", rotation=90, labelsize=8)
ax2 = ax.twinx()
ax2.plot(per, sob, color="black", linewidth=2, marker="o", markersize=4,
         label="Porcentaje de sobrepeso")
ax2.set_ylabel("Porcentaje de vehículos con sobrepeso")
ax2.tick_params(colors="black")
ax.set_title("Evolución mensual del volumen de pesajes y del incumplimiento de pesos",
             fontweight="bold", pad=14)
h1, l1 = ax.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="upper left", frameon=False, fontsize=10)
for s in ("top",):
    ax.spines[s].set_visible(False)
    ax2.spines[s].set_visible(False)
guardar(fig, "visual_2_evolucion_sobrepeso.png")

d = q("""SELECT go.departamento||' - '||gd.departamento, AVG(f.horas_transito),
                AVG(f.horas_improductivas), 100.0*AVG(f.pct_improductivo)
         FROM dwh_fact_tiempos_logisticos f
         JOIN dwh_dim_geografia go ON go.geografia_key=f.geo_origen_key
         JOIN dwh_dim_geografia gd ON gd.geografia_key=f.geo_destino_key
         GROUP BY 1 HAVING COUNT(*)>=500 ORDER BY 4 DESC LIMIT 12""")
fig, ax = plt.subplots(figsize=(11.5, 6.4))
nom = [r[0] for r in d][::-1]
tra = [r[1] for r in d][::-1]
esp = [r[2] for r in d][::-1]
pct = [r[3] for r in d][::-1]
ax.barh(nom, tra, color=GRISES[2], edgecolor="black", linewidth=0.6, height=0.68,
        label="Horas de tránsito")
ax.barh(nom, esp, left=tra, color=GRISES[5], edgecolor="black", linewidth=0.6, height=0.68,
        label="Horas de espera")
for i, (t_, e_, p_) in enumerate(zip(tra, esp, pct)):
    ax.text(t_ + e_ + 1.2, i, f"{p_:.1f} %".replace(".", ","), va="center", fontsize=9)
ax.set_xlabel("Horas promedio por viaje")
ax.set_title("Composición del ciclo del viaje por corredor: tránsito frente a espera",
             fontweight="bold", pad=14)
ax.legend(frameon=False, loc="lower right", fontsize=10)
ax.set_xlim(0, max(a + b for a, b in zip(tra, esp)) * 1.16)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.grid(axis="x", linestyle=":", alpha=0.4)
ax.set_axisbelow(True)
guardar(fig, "visual_3_composicion_ciclo_viaje.png")

d = q("""SELECT e.nombre_estacion, 100.0*SUM(p.flag_sobrepeso)/COUNT(*), COUNT(*)
         FROM dwh_fact_pesaje p JOIN dwh_dim_estacion_pesaje e
           ON e.estacion_key=p.estacion_key
         GROUP BY 1 HAVING COUNT(*)>=5000 ORDER BY 2 DESC LIMIT 15""")
fig, ax = plt.subplots(figsize=(11, 6.2))
nom = [r[0][:38] for r in d][::-1]
pct = [r[1] for r in d][::-1]
col = [GRISES[0] if v >= 20 else (GRISES[3] if v >= 5 else GRISES[5]) for v in pct]
ax.barh(nom, pct, color=col, edgecolor="black", linewidth=0.6, height=0.68)
for i, v in enumerate(pct):
    ax.text(v + max(pct) * 0.012, i, f"{v:.2f} %".replace(".", ","), va="center", fontsize=9)
ax.set_xlabel("Porcentaje de vehículos con sobrepeso")
ax.set_title("Incidencia de sobrepeso por estación de pesaje", fontweight="bold", pad=14)
ax.set_xlim(0, max(pct) * 1.16)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.grid(axis="x", linestyle=":", alpha=0.4)
ax.set_axisbelow(True)
guardar(fig, "visual_4_sobrepeso_por_estacion.png")

d = q("""SELECT m.naturaleza_carga, SUM(f.toneladas)/1000000.0
         FROM dwh_fact_despacho_carga f JOIN dwh_dim_mercancia m
           ON m.mercancia_key=f.mercancia_key
         WHERE m.naturaleza_carga IS NOT NULL
         GROUP BY 1 ORDER BY 2 DESC LIMIT 7""")
fig, ax = plt.subplots(figsize=(9.5, 6))
nom = [r[0] for r in d]
val = [r[1] for r in d]
tot = sum(val)
wedges, _, autot = ax.pie(
    val, labels=None, autopct=lambda p: f"{p:.1f} %".replace(".", ",") if p >= 3 else "",
    colors=GRISES[:len(val)], startangle=90,
    wedgeprops={"edgecolor": "white", "linewidth": 1.4}, pctdistance=0.75)
for t in autot:
    t.set_color("white")
    t.set_fontsize(10)
    t.set_fontweight("bold")
ax.legend(wedges, [f"{n}  ({v:,.1f} Mt)".replace(",", ".") for n, v in zip(nom, val)],
          loc="center left", bbox_to_anchor=(1.0, 0.5), frameon=False, fontsize=10)
ax.set_title("Composición de la carga movilizada por naturaleza", fontweight="bold", pad=16)
guardar(fig, "visual_5_composicion_carga.png")

d = q("""SELECT CASE WHEN distancia_km<200 THEN 'Menos de 200 km'
                     WHEN distancia_km<500 THEN 'De 200 a 500 km'
                     WHEN distancia_km<900 THEN 'De 500 a 900 km'
                     ELSE 'Mas de 900 km' END,
                AVG(distancia_km), SUM(valor_flete)/SUM(toneladas*distancia_km), COUNT(*)
         FROM dwh_fact_despacho_carga
         WHERE distancia_km>0 AND toneladas>=1 AND valor_flete>0
         GROUP BY 1 ORDER BY 2""")
fig, ax = plt.subplots(figsize=(10.5, 6))
nom = [r[0] for r in d]
km = [r[1] for r in d]
ftk = [r[2] for r in d]
tam = [r[3] for r in d]
esc = [200 + 1600 * (t / max(tam)) for t in tam]
ax.scatter(km, ftk, s=esc, color=GRISES[3], edgecolor="black", linewidth=1.2, zorder=3)
ax.plot(km, ftk, color="black", linewidth=1.2, linestyle="--", zorder=2)
for x, y, n in zip(km, ftk, nom):
    ax.annotate(f"{n}\n{y:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
                (x, y), textcoords="offset points", xytext=(0, 26),
                ha="center", fontsize=9.5)
ax.set_xlabel("Distancia promedio por viaje (kilómetros)")
ax.set_ylabel("Flete por tonelada-kilómetro (pesos)")
ax.set_title("Economía de escala del flete según la distancia recorrida",
             fontweight="bold", pad=16)
ax.set_ylim(0, max(ftk) * 1.35)
ax.set_xlim(0, max(km) * 1.15)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.grid(linestyle=":", alpha=0.4)
ax.set_axisbelow(True)
guardar(fig, "visual_6_flete_por_distancia.png")

cx.close()
