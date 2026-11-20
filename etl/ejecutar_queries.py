import csv
import os
import re
import sqlite3

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(RAIZ, "salidas", "transporte.db")
OUT = os.path.join(RAIZ, "salidas", "resultados_consultas")
os.makedirs(OUT, exist_ok=True)

texto = open(os.path.join(RAIZ, "sql", "03_consultas_analiticas.sql"), encoding="utf-8").read()
texto = texto.replace("dwh.", "dwh_")
consultas = [c.strip() for c in texto.split(";") if c.strip()]

NOMBRES = ["01_toneladas_por_departamento", "02_sobrepeso_mensual",
           "03_tiempos_por_corredor", "04_sobrepeso_por_estacion",
           "05_mix_mercancia", "06_flete_por_distancia",
           "07_sobrepeso_por_configuracion", "08_empresas_por_territorial",
           "09_conciliacion_por_fuente"]

cx = sqlite3.connect(DB)
for nombre, sql in zip(NOMBRES, consultas):
    cur = cx.execute(sql)
    cols = [d[0] for d in cur.description]
    filas = cur.fetchall()
    with open(os.path.join(OUT, nombre + ".csv"), "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(cols)
        w.writerows(filas)
    print(f"\n{nombre}  ({len(filas)} filas)")
    print("  " + " | ".join(str(c)[:20] for c in cols))
    for r in filas[:10]:
        print("  " + " | ".join(str(v)[:20] for v in r))
cx.close()
