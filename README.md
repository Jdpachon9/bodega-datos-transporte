<p><a href="https://juandavidpachonmoya.com/"><picture><source media="(prefers-color-scheme: dark)" srcset="salidas/marca/jd-linea-claro.svg"><img src="salidas/marca/jd-linea.svg" alt="Juan David Pachón Moya" height="32"></picture></a></p>

# Bodega de datos del transporte de carga en Colombia

El transporte de carga por carretera cuenta con datos públicos, pero distribuidos en cinco fuentes que no coinciden en estructura, fechas ni códigos. Este proyecto las integra en un solo modelo dimensional para responder preguntas que exigen cruzarlas: de dónde sale la carga, dónde se concentra el sobrepeso, cuánto tiempo se pierde en espera y cómo cambia el flete con la distancia.

Herramientas: Python, SQL (PostgreSQL y SQLite), Power Query, Excel y matplotlib.

## Los datos

| Fuente | Registros depurados | Periodo |
|---|---:|---|
| Pesajes en estaciones | 10.907.786 | enero de 2023 a octubre de 2024 |
| Despachos, agregado anual | 1.048.001 | 2015 |
| Despachos, agregado mensual | 90.464 | abril de 2020 |
| Tiempos logísticos por viaje | 830.469 | 2021 |
| Empresas habilitadas | 4.671 | catálogo |

Ingresaron 12.904.982 registros y se conservaron 12.881.391. Los rechazados (0,18 %) están documentados en la [bitácora de calidad](salidas/csv_depurados/bitacora_calidad.csv).

## Hallazgos

Cinco departamentos originan el 59,4 % de los 92,2 millones de toneladas despachadas. El Valle del Cauca encabeza la lista, con 16,9 millones, por el puerto de Buenaventura.

Solo el 1,08 % de los pesajes registra sobrepeso, pero se concentra en pocas estaciones. Una de ellas reporta sobrepeso en el 100 % de sus pesajes, lo que sugiere un error de registro más que un comportamiento real.

En un viaje promedio, la espera para cargar y descargar representa el 3,9 % del tiempo total. En el corredor Arauca-Casanare llega al 26,25 %.

En viajes de más de 900 km, mover una tonelada por kilómetro cuesta el 29 % de lo que cuesta en viajes de menos de 200 km.

![Carga por departamento de origen](salidas/visualizaciones/visual_1_toneladas_por_departamento.png)

![Tránsito frente a espera por corredor](salidas/visualizaciones/visual_3_composicion_ciclo_viaje.png)

Hay más gráficos en [`salidas/visualizaciones`](salidas/visualizaciones) y un [prototipo de tablero en Excel](salidas/Prototipo_Dashboard_Transporte.xlsx).

## El modelo

Tres tablas de hechos y seis dimensiones ([definición en SQL](sql/02_ddl_dwh.sql)). La dimensión de empresas todavía no se relaciona con los hechos.

```mermaid
erDiagram
    dim_tiempo ||--o{ fact_pesaje : "fecha"
    dim_estacion_pesaje ||--o{ fact_pesaje : "estación"
    dim_vehiculo ||--o{ fact_pesaje : "vehículo"
    dim_tiempo ||--o{ fact_despacho_carga : "periodo"
    dim_geografia ||--o{ fact_despacho_carga : "origen y destino"
    dim_vehiculo ||--o{ fact_despacho_carga : "vehículo"
    dim_mercancia ||--o{ fact_despacho_carga : "mercancía"
    dim_tiempo ||--o{ fact_tiempos_logisticos : "fecha"
    dim_geografia ||--o{ fact_tiempos_logisticos : "origen y destino"
    dim_vehiculo ||--o{ fact_tiempos_logisticos : "vehículo"
    dim_mercancia ||--o{ fact_tiempos_logisticos : "mercancía"
```

Dos decisiones de diseño: los municipios se relacionan por código y no por nombre, porque los nombres aparecen escritos de muchas formas; y los datos ingresan primero como texto, para que una fecha mal formada no detenga la carga.

## Limitaciones conocidas

- Cada fuente cubre un periodo distinto, por lo que no es posible comparar un mismo mes entre ellas.
- Hay cerca de 860 pesajes con fechas imposibles, posteriores a octubre de 2024. La validación de fechas debería excluirlos.
- En 774 filas de los despachos mensuales las columnas vienen desplazadas y el valor del flete se pierde.
- Algunos fletes tienen valores atípicos extremos; por eso el indicador se calcula ponderado.
- Varios meses de 2023 tienen muy pocos pesajes y el sobrepeso se dispara (31 % en abril).

## Reproducción

Descargue las fuentes según [`data/README.md`](data/README.md) y ejecute:

```bash
pip install -r requirements.txt
python etl/run_pipeline.py
python etl/ejecutar_queries.py
python etl/generar_visualizaciones.py
```

Las tablas completas superan 1 GB, así que el repositorio incluye una muestra de 1.000 filas de cada una.

[LinkedIn](https://www.linkedin.com/in/juan-david-pachon-moya-00554417b/)
