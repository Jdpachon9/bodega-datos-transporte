import json
import os
import sqlite3

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cx = sqlite3.connect(os.path.join(RAIZ, "salidas", "transporte.db"))
q = lambda s, d=0: (cx.execute(s).fetchone() or [d])[0]
qa = lambda s: cx.execute(s).fetchall()

def n(v, dec=0):
    if v is None:
        return "0"
    return f"{v:,.{dec}f}".replace(",", "\u00a0").replace(".", ",")

FUENTES = [
    ("1. Pesaje", "staging_stg_pesaje", "SELECT COUNT(*) FROM dwh_fact_pesaje", "fact_pesaje"),
    ("2. Carga", "staging_stg_carga",
     "SELECT COUNT(*) FROM dwh_fact_despacho_carga WHERE src_sistema='F2_CARGA'",
     "fact_despacho_carga"),
    ("3. Despachos", "staging_stg_despachos",
     "SELECT COUNT(*) FROM dwh_fact_despacho_carga WHERE src_sistema='F3_DESPACHOS'",
     "fact_despacho_carga"),
    ("4. Tiempos", "staging_stg_tiempos",
     "SELECT COUNT(*) FROM dwh_fact_tiempos_logisticos", "fact_tiempos_logisticos"),
    ("5. Empresas", "staging_stg_empresas",
     "SELECT COUNT(*) FROM dwh_dim_empresa WHERE empresa_key>0", "dim_empresa"),
]
volumen, te, tc = [], 0, 0
for et, stg, sql, dest in FUENTES:
    e = q(f"SELECT COUNT(*) FROM {stg}")
    c = q(sql)
    volumen.append([et, n(e), n(c), n(e - c), dest])
    te += e
    tc += c
volumen.append(["Total", n(te), n(tc), n(te - tc), ""])

dq = [[r[0], r[1].capitalize(), n(r[2]), n(100.0 * r[2] / te, 3) + " %"]
      for r in qa("SELECT regla, severidad, filas_afectadas FROM staging_dq_log "
                  "WHERE severidad<>'INFO' AND filas_afectadas>0 ORDER BY filas_afectadas DESC")]

concil = [[r[0].replace("F2_CARGA", "Fuente 2. Carga").replace("F3_DESPACHOS", "Fuente 3. Despachos"),
           n(r[1]), n(r[2], 1), f"{str(r[3])[:4]}-{str(r[3])[4:6]}",
           f"{str(r[4])[:4]}-{str(r[4])[4:6]}"]
          for r in qa("SELECT src_sistema, COUNT(*), SUM(toneladas), MIN(tiempo_key), "
                      "MAX(tiempo_key) FROM dwh_fact_despacho_carga GROUP BY 1 ORDER BY 1")]
concil.append(["Total consolidado", n(q("SELECT COUNT(*) FROM dwh_fact_despacho_carga")),
               n(q("SELECT SUM(toneladas) FROM dwh_fact_despacho_carga"), 1), "", ""])

dims = [[d, n(q(f"SELECT COUNT(*) FROM dwh_{d}"))] for d in
        ["dim_tiempo", "dim_geografia", "dim_vehiculo", "dim_mercancia",
         "dim_empresa", "dim_estacion_pesaje"]]

integridad = [
    ["Hechos de pesaje sin correspondencia en la dimension de tiempo",
     n(q("SELECT COUNT(*) FROM dwh_fact_pesaje f LEFT JOIN dwh_dim_tiempo d "
         "ON f.tiempo_key=d.tiempo_key WHERE d.tiempo_key IS NULL"))],
    ["Hechos de despacho sin correspondencia en la dimension geografica",
     n(q("SELECT COUNT(*) FROM dwh_fact_despacho_carga f LEFT JOIN dwh_dim_geografia d "
         "ON f.geo_origen_key=d.geografia_key WHERE d.geografia_key IS NULL"))],
    ["Hechos de tiempos sin correspondencia en la dimension de vehiculo",
     n(q("SELECT COUNT(*) FROM dwh_fact_tiempos_logisticos f LEFT JOIN dwh_dim_vehiculo d "
         "ON f.vehiculo_key=d.vehiculo_key WHERE d.vehiculo_key IS NULL"))],
    ["Hechos de despacho asignados al miembro geografico no definido",
     n(q("SELECT COUNT(*) FROM dwh_fact_despacho_carga WHERE geo_origen_key=-1"))],
]

top_dpto = [[r[0], n(r[1], 1), n(r[2]), n(r[3], 2) + " %"] for r in qa(
    """SELECT g.departamento, SUM(f.toneladas), SUM(f.viajes),
              100.0*SUM(f.toneladas)/(SELECT SUM(toneladas) FROM dwh_fact_despacho_carga)
       FROM dwh_fact_despacho_carga f JOIN dwh_dim_geografia g
         ON g.geografia_key=f.geo_origen_key
       GROUP BY 1 ORDER BY 2 DESC LIMIT 10""")]

corredores = [[r[0], n(r[1]), n(r[2], 2), n(r[3], 2), n(r[4], 2) + " %"] for r in qa(
    """SELECT go.departamento||' - '||gd.departamento, COUNT(*), AVG(f.horas_transito),
              AVG(f.horas_improductivas), 100.0*AVG(f.pct_improductivo)
       FROM dwh_fact_tiempos_logisticos f
       JOIN dwh_dim_geografia go ON go.geografia_key=f.geo_origen_key
       JOIN dwh_dim_geografia gd ON gd.geografia_key=f.geo_destino_key
       GROUP BY 1 HAVING COUNT(*)>=500 ORDER BY 5 DESC LIMIT 10""")]

estaciones = [[r[0], r[1], n(r[2]), n(r[3], 2) + " %", n(r[4])] for r in qa(
    """SELECT e.nombre_estacion, v.configuracion, COUNT(*),
              100.0*SUM(p.flag_sobrepeso)/COUNT(*),
              AVG(CASE WHEN p.flag_sobrepeso=1 THEN p.exceso_kg END)
       FROM dwh_fact_pesaje p
       JOIN dwh_dim_estacion_pesaje e ON e.estacion_key=p.estacion_key
       JOIN dwh_dim_vehiculo v ON v.vehiculo_key=p.vehiculo_key
       GROUP BY 1,2 HAVING COUNT(*)>=1000 ORDER BY 4 DESC LIMIT 10""")]

config = [[r[0], n(r[1]), n(r[2]), n(r[3]), n(r[4], 2) + " %"] for r in qa(
    """SELECT v.configuracion, COUNT(*), AVG(p.peso_bruto_kg),
              AVG(p.peso_maximo_permitido_kg), 100.0*SUM(p.flag_sobrepeso)/COUNT(*)
       FROM dwh_fact_pesaje p JOIN dwh_dim_vehiculo v ON v.vehiculo_key=p.vehiculo_key
       GROUP BY 1 HAVING COUNT(*)>=10000 ORDER BY 2 DESC LIMIT 8""")]

flete = [[r[0], n(r[1]), n(r[2]), n(r[3], 1), n(r[4], 2)] for r in qa(
    """SELECT CASE WHEN distancia_km<200 THEN '1. Menos de 200 km'
                   WHEN distancia_km<500 THEN '2. De 200 a 500 km'
                   WHEN distancia_km<900 THEN '3. De 500 a 900 km'
                   ELSE '4. Mas de 900 km' END,
              COUNT(*), AVG(distancia_km), SUM(toneladas),
              SUM(valor_flete)/SUM(toneladas*distancia_km)
       FROM dwh_fact_despacho_carga
       WHERE distancia_km>0 AND toneladas>=1 AND valor_flete>0
       GROUP BY 1 ORDER BY 1""")]

mercancia = [[r[0], r[1][:70], n(r[2], 1), n(r[3])] for r in qa(
    """SELECT m.naturaleza_carga, m.producto, SUM(f.toneladas), COUNT(*)
       FROM dwh_fact_despacho_carga f JOIN dwh_dim_mercancia m
         ON m.mercancia_key=f.mercancia_key
       GROUP BY 1,2 ORDER BY 3 DESC LIMIT 10""")]

territorial = [[r[0] or "No informada", n(r[1])] for r in qa(
    """SELECT territorial, COUNT(*) FROM dwh_dim_empresa WHERE empresa_key>0
       GROUP BY 1 ORDER BY 2 DESC LIMIT 10""")]

kpi = {
    "toneladas": n(q("SELECT SUM(toneladas) FROM dwh_fact_despacho_carga"), 1),
    "despachos": n(q("SELECT COUNT(*) FROM dwh_fact_despacho_carga")),
    "pesajes": n(q("SELECT COUNT(*) FROM dwh_fact_pesaje")),
    "viajes": n(q("SELECT COUNT(*) FROM dwh_fact_tiempos_logisticos")),
    "empresas": n(q("SELECT COUNT(*) FROM dwh_dim_empresa WHERE empresa_key>0")),
    "estaciones": n(q("SELECT COUNT(*) FROM dwh_dim_estacion_pesaje WHERE estacion_key>0")),
    "municipios": n(q("SELECT COUNT(*) FROM dwh_dim_geografia WHERE geografia_key>0")),
    "pct_sobrepeso": n(q("SELECT 100.0*SUM(flag_sobrepeso)/COUNT(*) FROM dwh_fact_pesaje"), 2),
    "exceso_prom": n(q("SELECT AVG(exceso_kg) FROM dwh_fact_pesaje WHERE flag_sobrepeso=1")),
    "horas_ciclo": n(q("SELECT AVG(horas_totales) FROM dwh_fact_tiempos_logisticos"), 1),
    "horas_transito": n(q("SELECT AVG(horas_transito) FROM dwh_fact_tiempos_logisticos"), 1),
    "pct_improductivo": n(100.0 * q("SELECT AVG(pct_improductivo) FROM dwh_fact_tiempos_logisticos"), 1),
    "distancia_media": n(q("SELECT AVG(distancia_km) FROM dwh_fact_despacho_carga WHERE distancia_km>0")),
    "filas_totales": n(te),
    "hechos_totales": n(tc),
}

json.dump({"volumen": volumen, "dq": dq, "conciliacion": concil, "dims": dims,
           "integridad": integridad, "top_dpto": top_dpto, "corredores": corredores,
           "estaciones": estaciones, "config": config, "flete": flete,
           "mercancia": mercancia, "territorial": territorial, "kpi": kpi},
          open(os.path.join(RAIZ, "salidas", "metricas.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
cx.close()
print("metricas listas")
