import csv
import os
import sqlite3

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(RAIZ, "salidas", "transporte.db")
OUT = os.path.join(RAIZ, "salidas", "csv_depurados")
os.makedirs(OUT, exist_ok=True)

CONSULTAS = {
    "pesaje_depurado": """
        SELECT p.pesaje_id, t.fecha, e.cod_estacion, e.nombre_estacion, v.configuracion,
               p.peso_bruto_kg, p.peso_maximo_permitido_kg, p.exceso_kg,
               ROUND(p.pct_exceso*100,2) AS pct_exceso, p.flag_sobrepeso
        FROM dwh_fact_pesaje p
        JOIN dwh_dim_tiempo t ON t.tiempo_key=p.tiempo_key
        JOIN dwh_dim_estacion_pesaje e ON e.estacion_key=p.estacion_key
        JOIN dwh_dim_vehiculo v ON v.vehiculo_key=p.vehiculo_key""",
    "carga_depurado": """
        SELECT f.despacho_id, t.anio, go.departamento AS depto_origen, go.municipio AS mpio_origen,
               gd.departamento AS depto_destino, gd.municipio AS mpio_destino,
               v.configuracion, m.cod_producto, m.producto, m.naturaleza_carga,
               f.toneladas, f.viajes, f.distancia_km, f.valor_flete, f.flete_por_ton_km
        FROM dwh_fact_despacho_carga f
        JOIN dwh_dim_tiempo t ON t.tiempo_key=f.tiempo_key
        JOIN dwh_dim_geografia go ON go.geografia_key=f.geo_origen_key
        JOIN dwh_dim_geografia gd ON gd.geografia_key=f.geo_destino_key
        JOIN dwh_dim_vehiculo v ON v.vehiculo_key=f.vehiculo_key
        JOIN dwh_dim_mercancia m ON m.mercancia_key=f.mercancia_key
        WHERE f.src_sistema='F2_CARGA'""",
    "despachos_depurado": """
        SELECT f.despacho_id, t.periodo_aaaamm, go.departamento AS depto_origen,
               go.municipio AS mpio_origen, gd.departamento AS depto_destino,
               gd.municipio AS mpio_destino, v.configuracion, m.cod_producto, m.producto,
               m.naturaleza_carga, f.toneladas, f.viajes, f.distancia_km,
               f.valor_flete, f.flete_por_ton_km
        FROM dwh_fact_despacho_carga f
        JOIN dwh_dim_tiempo t ON t.tiempo_key=f.tiempo_key
        JOIN dwh_dim_geografia go ON go.geografia_key=f.geo_origen_key
        JOIN dwh_dim_geografia gd ON gd.geografia_key=f.geo_destino_key
        JOIN dwh_dim_vehiculo v ON v.vehiculo_key=f.vehiculo_key
        JOIN dwh_dim_mercancia m ON m.mercancia_key=f.mercancia_key
        WHERE f.src_sistema='F3_DESPACHOS'""",
    "tiempos_depurado": """
        SELECT f.viaje_id, t.fecha, go.departamento AS depto_origen, go.municipio AS mpio_origen,
               gd.departamento AS depto_destino, gd.municipio AS mpio_destino,
               v.configuracion, m.producto, f.horas_espera_cargue, f.horas_cargue,
               f.horas_transito, f.horas_espera_descargue, f.horas_descargue,
               f.horas_totales, f.horas_improductivas,
               ROUND(f.pct_improductivo*100,2) AS pct_improductivo, f.valor_pagado
        FROM dwh_fact_tiempos_logisticos f
        JOIN dwh_dim_tiempo t ON t.tiempo_key=f.tiempo_key
        JOIN dwh_dim_geografia go ON go.geografia_key=f.geo_origen_key
        JOIN dwh_dim_geografia gd ON gd.geografia_key=f.geo_destino_key
        JOIN dwh_dim_vehiculo v ON v.vehiculo_key=f.vehiculo_key
        JOIN dwh_dim_mercancia m ON m.mercancia_key=f.mercancia_key""",
    "mintransporte_depurado": """
        SELECT empresa_key, nit, razon_social, ciudad, territorial
        FROM dwh_dim_empresa WHERE empresa_key > 0 ORDER BY razon_social""",
    "bitacora_calidad": "SELECT * FROM staging_dq_log ORDER BY filas_afectadas DESC",
}

cx = sqlite3.connect(DB)
for nombre, sql in CONSULTAS.items():
    cur = cx.execute(sql)
    n = 0
    with open(os.path.join(OUT, nombre + ".csv"), "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow([d[0] for d in cur.description])
        while True:
            lote = cur.fetchmany(50000)
            if not lote:
                break
            w.writerows(lote)
            n += len(lote)
    print(f"  {nombre + '.csv':32s} {n:>12,}")
cx.close()
