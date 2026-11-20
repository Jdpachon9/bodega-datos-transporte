SELECT g.departamento,
       ROUND(SUM(f.toneladas), 1)  AS toneladas,
       SUM(f.viajes)               AS viajes,
       ROUND(100.0 * SUM(f.toneladas) / (SELECT SUM(toneladas) FROM dwh.fact_despacho_carga), 2) AS pct_nacional
FROM       dwh.fact_despacho_carga f
JOIN       dwh.dim_geografia g ON g.geografia_key = f.geo_origen_key
GROUP BY   g.departamento
ORDER BY   toneladas DESC;

SELECT t.periodo_aaaamm             AS periodo,
       COUNT(*)                     AS pesajes,
       SUM(p.flag_sobrepeso)        AS con_sobrepeso,
       ROUND(100.0 * SUM(p.flag_sobrepeso) / COUNT(*), 2) AS pct_sobrepeso,
       ROUND(AVG(CASE WHEN p.flag_sobrepeso = 1 THEN p.exceso_kg END), 0) AS exceso_promedio_kg
FROM       dwh.fact_pesaje p
JOIN       dwh.dim_tiempo t ON t.tiempo_key = p.tiempo_key
GROUP BY   t.periodo_aaaamm
ORDER BY   t.periodo_aaaamm;

SELECT go.departamento || ' - ' || gd.departamento AS corredor,
       COUNT(*)                                    AS viajes,
       ROUND(AVG(f.horas_transito), 2)             AS horas_transito,
       ROUND(AVG(f.horas_improductivas), 2)        AS horas_espera,
       ROUND(AVG(f.horas_totales), 2)              AS horas_ciclo,
       ROUND(100.0 * AVG(f.pct_improductivo), 2)   AS pct_improductivo
FROM       dwh.fact_tiempos_logisticos f
JOIN       dwh.dim_geografia go ON go.geografia_key = f.geo_origen_key
JOIN       dwh.dim_geografia gd ON gd.geografia_key = f.geo_destino_key
GROUP BY   corredor
HAVING     COUNT(*) >= 500
ORDER BY   pct_improductivo DESC
LIMIT      20;

SELECT e.nombre_estacion,
       v.configuracion,
       COUNT(*)                                            AS pesajes,
       ROUND(100.0 * SUM(p.flag_sobrepeso) / COUNT(*), 2)  AS pct_sobrepeso,
       ROUND(AVG(CASE WHEN p.flag_sobrepeso = 1 THEN p.exceso_kg END), 0) AS exceso_promedio_kg,
       ROUND(MAX(p.exceso_kg), 0)                          AS exceso_maximo_kg
FROM       dwh.fact_pesaje p
JOIN       dwh.dim_estacion_pesaje e ON e.estacion_key = p.estacion_key
JOIN       dwh.dim_vehiculo v        ON v.vehiculo_key = p.vehiculo_key
GROUP BY   e.nombre_estacion, v.configuracion
HAVING     COUNT(*) >= 1000
ORDER BY   pct_sobrepeso DESC
LIMIT      25;

SELECT m.naturaleza_carga,
       m.producto,
       ROUND(SUM(f.toneladas), 1)  AS toneladas,
       COUNT(*)                    AS registros
FROM       dwh.fact_despacho_carga f
JOIN       dwh.dim_mercancia m ON m.mercancia_key = f.mercancia_key
GROUP BY   m.naturaleza_carga, m.producto
ORDER BY   toneladas DESC
LIMIT      25;

SELECT CASE WHEN f.distancia_km <  200 THEN '1. Menos de 200 km'
            WHEN f.distancia_km <  500 THEN '2. De 200 a 500 km'
            WHEN f.distancia_km <  900 THEN '3. De 500 a 900 km'
            ELSE                            '4. Mas de 900 km' END AS rango_distancia,
       COUNT(*)                                                    AS despachos,
       ROUND(AVG(f.distancia_km), 0)                               AS km_promedio,
       ROUND(SUM(f.toneladas), 1)                                  AS toneladas,
       ROUND(SUM(f.valor_flete) / SUM(f.toneladas * f.distancia_km), 2) AS flete_por_ton_km
FROM       dwh.fact_despacho_carga f
WHERE      f.distancia_km > 0
  AND      f.toneladas >= 1
  AND      f.valor_flete > 0
GROUP BY   rango_distancia
ORDER BY   rango_distancia;

SELECT v.configuracion,
       COUNT(*)                                           AS pesajes,
       ROUND(AVG(p.peso_bruto_kg), 0)                     AS peso_promedio_kg,
       ROUND(AVG(p.peso_maximo_permitido_kg), 0)          AS peso_maximo_promedio_kg,
       ROUND(100.0 * SUM(p.flag_sobrepeso) / COUNT(*), 2) AS pct_sobrepeso
FROM       dwh.fact_pesaje p
JOIN       dwh.dim_vehiculo v ON v.vehiculo_key = p.vehiculo_key
GROUP BY   v.configuracion
HAVING     COUNT(*) >= 1000
ORDER BY   pct_sobrepeso DESC;

SELECT e.territorial,
       COUNT(*) AS empresas
FROM       dwh.dim_empresa e
WHERE      e.empresa_key > 0
GROUP BY   e.territorial
ORDER BY   empresas DESC;

SELECT src_sistema,
       COUNT(*)                 AS registros,
       ROUND(SUM(toneladas), 1) AS toneladas,
       MIN(tiempo_key)          AS desde,
       MAX(tiempo_key)          AS hasta
FROM       dwh.fact_despacho_carga
GROUP BY   src_sistema
ORDER BY   src_sistema;
