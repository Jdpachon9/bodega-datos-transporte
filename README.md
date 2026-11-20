# Bodega de datos del transporte de carga en Colombia

> **En corto:** reuní cinco fuentes públicas del transporte de carga por carretera, que no coinciden en estructura, periodicidad ni codificación, en un solo modelo dimensional. Con él se responden preguntas que ninguna fuente responde sola: qué departamentos mueven más carga, dónde se incumplen los límites de peso, qué parte de un viaje es espera y cómo cambia el flete con la distancia.

**Herramientas:** Python · SQL (PostgreSQL y SQLite) · Power Query · Excel · matplotlib

## Las cifras

| Fuente | Registros depurados | Periodo |
|---|---:|---|
| Pesajes de vehículos en estaciones | 10.907.786 | enero de 2023 a octubre de 2024 |
| Despachos de carga, agregado anual | 1.048.001 | 2015 |
| Despachos de carga, agregado mensual | 90.464 | abril de 2020 |
| Tiempos logísticos por viaje | 830.469 | 2021 |
| Empresas de transporte habilitadas | 4.671 | catálogo |

De 12.904.982 registros extraídos llegaron al modelo 12.881.391. El 0,18 % se rechazó por reglas de calidad, y cada rechazo quedó en la [bitácora](salidas/csv_depurados/bitacora_calidad.csv). El modelo tiene 3 tablas de hechos y 6 dimensiones.

## Lo que muestran los datos

- **La carga está concentrada.** En los despachos registrados, cinco departamentos originan el 59,4 % de los 92,2 millones de toneladas. El Valle del Cauca encabeza con 16,9 millones, por el puerto de Buenaventura.
- **El sobrepeso es bajo, pero localizado.** El 1,08 % de los 10,9 millones de pesajes supera el límite, con un exceso promedio de 1.195 kg, y se concentra en pocas estaciones.
- **La espera es un problema de corredores concretos.** En el viaje promedio, las esperas de cargue y descargue son el 3,9 % del ciclo. En Arauca-Casanare llegan al 26,25 %, casi siete veces más.
- **El flete tiene economías de escala.** En trayectos de más de 900 km, la tonelada-kilómetro cuesta el 29 % de lo que cuesta en los de menos de 200 km.
- **La calidad de la fuente también es un hallazgo.** Una estación reporta sobrepeso en el 100 % de sus pesajes, un valor poco creíble que apunta a un error de registro. Antes de usar esa cifra conviene reportarlo a quien publica los datos.

![Volumen de carga por departamento de origen](salidas/visualizaciones/visual_1_toneladas_por_departamento.png)

![Tránsito frente a espera por corredor](salidas/visualizaciones/visual_3_composicion_ciclo_viaje.png)

Las otras cuatro visualizaciones están en [`salidas/visualizaciones`](salidas/visualizaciones), y el prototipo de tablero en [`salidas/Prototipo_Dashboard_Transporte.xlsx`](salidas/Prototipo_Dashboard_Transporte.xlsx).

## Cómo está armado

```mermaid
flowchart TD
    F["Cinco fuentes públicas<br/>pesajes, despachos anuales y mensuales,<br/>tiempos logísticos y empresas habilitadas"] --> S["Capa de aterrizaje<br/>todo entra como texto, con archivo y fila de origen"]
    S --> L["Limpieza y reglas de calidad<br/>cada rechazo queda en una bitácora"]
    M["Catálogo de códigos territoriales<br/>función de Power Query"] --> L
    L --> D["Modelo dimensional<br/>3 tablas de hechos y 6 dimensiones"]
    D --> C["Consultas analíticas"]
    D --> V["Visualizaciones y prototipo de tablero en Excel"]
```

### El modelo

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

La sexta dimensión, `dim_empresa`, es el catálogo de empresas habilitadas y por ahora no se relaciona con las tablas de hechos. La definición completa está en [`sql/02_ddl_dwh.sql`](sql/02_ddl_dwh.sql).

### Decisiones de diseño

- **Dimensiones compartidas.** Las tres tablas de hechos usan las mismas dimensiones de geografía, vehículo y mercancía, así que pesos, volumen y tiempos se cruzan por territorio, tipo de vehículo y producto.
- **El territorio sale del código, no del nombre.** Los municipios vienen escritos de muchas formas, y el código elimina esa ambigüedad.
- **La capa de aterrizaje no valida tipos.** Así, una fecha con un formato inesperado no detiene la carga. Las reglas se aplican después, y cada una registra en la bitácora cuántas filas rechazó o corrigió. Al final, el proceso verifica que ningún hecho quede sin su dimensión.
- **Flete ponderado.** El flete por tonelada-kilómetro se calcula como la suma de fletes entre la suma de toneladas por kilómetro, mucho menos sensible a valores extremos que un promedio de cocientes.
- **SQL portable.** El modelo está escrito en SQL para PostgreSQL. El proceso lo traduce y lo construye en SQLite para que cualquiera lo reproduzca sin instalar un servidor, y exporta un script que crea el modelo y carga las dimensiones en PostgreSQL.

## Limitaciones conocidas

- **Cada fuente cubre un periodo distinto** (ver la tabla de cifras). Los cruces sirven por territorio, vehículo y mercancía, pero no para comparar un mismo mes entre fuentes.
- **Fechas imposibles en los pesajes.** Después de octubre de 2024 aparecen unos 860 registros, casi uno por día hasta diciembre de 2026. Son errores de fecha. No cambian los porcentajes porque son el 0,008 % del total, pero la regla de validación de fechas debería descartarlos.
- **Despachos con columnas desplazadas.** En 774 filas de la fuente mensual, la corrección del desplazamiento deja el valor del flete en la columna de distancia y el flete vacío. Como no tienen flete, no entran en el análisis de flete por distancia.
- **Fletes extremos.** Algunos despachos tienen fletes por tonelada-kilómetro imposibles, de miles de millones de pesos. Por eso el indicador se calcula ponderado.
- **Meses con pocos pesajes.** Varios meses de 2023 tienen menos de 7.000 pesajes, y ahí el porcentaje de sobrepeso se dispara (31 % en abril de 2023). Esos meses no son comparables con el resto.

## Cómo reproducirlo

1. Descarga las fuentes en `data/` con los nombres que indica [`data/README.md`](data/README.md).
2. Instala lo necesario para las visualizaciones y el Excel: `pip install -r requirements.txt`. El proceso principal solo usa la biblioteca estándar de Python.
3. Construye la bodega: `python etl/run_pipeline.py`.
4. Genera las salidas:
   - `python etl/ejecutar_queries.py`: resultados de las consultas analíticas.
   - `python etl/exportar_csv_depurados.py`: tablas depuradas en CSV.
   - `python etl/generar_visualizaciones.py`: gráficos.
   - `python etl/generar_prototipo_excel.py`: prototipo de tablero.
   - `python etl/exportar_base_datos.py`: script de carga para PostgreSQL.
   - `python etl/generar_diagrama.py`: diagrama relacional (requiere Graphviz).

## Estructura

```
sql/       capa de aterrizaje, modelo dimensional y consultas analíticas
etl/       proceso en Python y función de Power Query
data/      fuentes originales (no se incluyen por tamaño)
salidas/   resultados, visualizaciones, prototipo en Excel, muestras
           de los datos depurados y script de carga para PostgreSQL
```

## Sobre los datos

Las tablas depuradas completas pesan más de 1 GB, así que el repositorio trae una muestra de 1.000 filas de cada una, tomadas a intervalos regulares para cubrir todo el periodo. La bitácora de calidad y el catálogo de empresas van completos. Todas las fuentes son públicas.

---

Juan David Pachón Moya · [LinkedIn](https://www.linkedin.com/in/juan-david-pachon-moya-00554417b/)
