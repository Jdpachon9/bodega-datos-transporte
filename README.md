# Bodega de datos del transporte de carga en Colombia

El transporte de carga por carretera tiene datos públicos, pero repartidos en cinco fuentes que no coinciden en estructura, fechas ni códigos. Las junté en un solo modelo para poder cruzarlas: de dónde sale la carga, dónde hay sobrepeso, cuánto se espera en un viaje y cómo cambia el flete con la distancia.

Herramientas: Python, SQL (PostgreSQL y SQLite), Power Query, Excel y matplotlib.

## Los datos

| Fuente | Registros depurados | Periodo |
|---|---:|---|
| Pesajes en estaciones | 10.907.786 | enero de 2023 a octubre de 2024 |
| Despachos, agregado anual | 1.048.001 | 2015 |
| Despachos, agregado mensual | 90.464 | abril de 2020 |
| Tiempos logísticos por viaje | 830.469 | 2021 |
| Empresas habilitadas | 4.671 | catálogo |

Entraron 12.904.982 registros y quedaron 12.881.391. Lo rechazado (0,18 %) está en la [bitácora de calidad](salidas/csv_depurados/bitacora_calidad.csv).

## Lo que encontré

Cinco departamentos originan el 59,4 % de las 92,2 millones de toneladas despachadas; el Valle del Cauca va primero, con 16,9 millones, por Buenaventura.

Solo el 1,08 % de los pesajes tiene sobrepeso, pero se concentra en pocas estaciones. Una reporta sobrepeso en el 100 % de sus pesajes, y eso parece más un error de registro que algo real.

En un viaje promedio, esperar para cargar y descargar es el 3,9 % del tiempo. En Arauca-Casanare es el 26,25 %.

En viajes de más de 900 km, mover una tonelada un kilómetro cuesta el 29 % de lo que cuesta en viajes de menos de 200 km.

![Carga por departamento de origen](salidas/visualizaciones/visual_1_toneladas_por_departamento.png)

![Tránsito frente a espera por corredor](salidas/visualizaciones/visual_3_composicion_ciclo_viaje.png)

Hay más gráficos en [`salidas/visualizaciones`](salidas/visualizaciones) y un [prototipo de tablero en Excel](salidas/Prototipo_Dashboard_Transporte.xlsx).

## El modelo

Tres tablas de hechos y seis dimensiones ([definición en SQL](sql/02_ddl_dwh.sql)). La de empresas todavía no se relaciona con los hechos.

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

Un par de decisiones: los municipios se cruzan por código y no por nombre, porque vienen escritos de muchas formas. Y los datos entran primero como texto, para que una fecha rara no tumbe la carga.

## Cosas que no cuadran

- Cada fuente cubre un periodo distinto, así que no se puede comparar un mismo mes entre ellas.
- Hay unos 860 pesajes con fechas imposibles después de octubre de 2024. La validación de fechas debería sacarlos.
- En 774 filas de los despachos mensuales las columnas vienen corridas y el flete se pierde.
- Algunos fletes son absurdos, por eso el indicador se calcula ponderado.
- Varios meses de 2023 tienen muy pocos pesajes y el sobrepeso se dispara (31 % en abril).

## Para reproducirlo

Descarga las fuentes como dice [`data/README.md`](data/README.md) y corre:

```bash
pip install -r requirements.txt
python etl/run_pipeline.py
python etl/ejecutar_queries.py
python etl/generar_visualizaciones.py
```

Las tablas completas pesan más de 1 GB, así que aquí va una muestra de 1.000 filas de cada una.

[LinkedIn](https://www.linkedin.com/in/juan-david-pachon-moya-00554417b/)
