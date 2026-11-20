import os
import sqlite3

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cx = sqlite3.connect(os.path.join(RAIZ, "salidas", "transporte.db"))
salida = os.path.join(RAIZ, "salidas", "exportacion_base_datos.sql")

DIMS = ["dim_tiempo", "dim_geografia", "dim_vehiculo", "dim_mercancia",
        "dim_empresa", "dim_estacion_pesaje"]

def lit(v):
    if v is None:
        return "NULL"
    if isinstance(v, (int, float)):
        return str(v)
    return "'" + str(v).replace("'", "''") + "'"

with open(salida, "w", encoding="utf-8") as fh:
    for archivo in ["01_ddl_staging.sql", "02_ddl_dwh.sql"]:
        fh.write(open(os.path.join(RAIZ, "sql", archivo), encoding="utf-8").read())
        fh.write("\n\n")
    for dim in DIMS:
        cur = cx.execute(f"SELECT * FROM dwh_{dim}")
        cols = [d[0] for d in cur.description]
        fh.write(f"\nINSERT INTO dwh.{dim} ({', '.join(cols)}) VALUES\n")
        filas = cur.fetchall()
        for i, r in enumerate(filas):
            fin = ";" if i == len(filas) - 1 else ","
            fh.write("(" + ", ".join(lit(v) for v in r) + ")" + fin + "\n")
        print(f"  dwh.{dim}: {len(filas):,} registros")
    for hecho in ["fact_pesaje", "fact_despacho_carga", "fact_tiempos_logisticos"]:
        n = cx.execute(f"SELECT COUNT(*) FROM dwh_{hecho}").fetchone()[0]
        fh.write(f"\nCOPY dwh.{hecho} FROM '/ruta/{hecho}.csv' "
                 f"DELIMITER ';' CSV HEADER ENCODING 'UTF8';\n")
        print(f"  dwh.{hecho}: {n:,} registros por COPY")
cx.close()
print("exportacion_base_datos.sql generado")
