DROP SCHEMA IF EXISTS dwh CASCADE;
CREATE SCHEMA dwh;

CREATE TABLE dwh.dim_tiempo (
    tiempo_key      INTEGER PRIMARY KEY,
    fecha           DATE        NOT NULL,
    anio            INTEGER     NOT NULL,
    semestre        INTEGER     NOT NULL,
    trimestre       INTEGER     NOT NULL,
    mes             INTEGER     NOT NULL,
    nombre_mes      VARCHAR(20) NOT NULL,
    dia             INTEGER     NOT NULL,
    dia_semana      INTEGER     NOT NULL,
    nombre_dia      VARCHAR(20) NOT NULL,
    es_fin_semana   BOOLEAN     NOT NULL,
    periodo_aaaamm  VARCHAR(7)  NOT NULL
);

CREATE TABLE dwh.dim_geografia (
    geografia_key   INTEGER PRIMARY KEY,
    cod_departamento VARCHAR(10),
    departamento    VARCHAR(150) NOT NULL,
    cod_municipio   VARCHAR(10),
    municipio       VARCHAR(150)
);

CREATE TABLE dwh.dim_vehiculo (
    vehiculo_key                INTEGER PRIMARY KEY,
    configuracion               VARCHAR(50) NOT NULL,
    descripcion                 VARCHAR(200),
    peso_maximo_min_observado   NUMERIC(12,2),
    peso_maximo_max_observado   NUMERIC(12,2)
);

CREATE TABLE dwh.dim_mercancia (
    mercancia_key   INTEGER PRIMARY KEY,
    cod_producto    VARCHAR(50),
    producto        VARCHAR(300) NOT NULL,
    naturaleza_carga VARCHAR(100)
);

CREATE TABLE dwh.dim_empresa (
    empresa_key     INTEGER PRIMARY KEY,
    nit             VARCHAR(40),
    razon_social    VARCHAR(300) NOT NULL,
    ciudad          VARCHAR(200),
    territorial     VARCHAR(150)
);

CREATE TABLE dwh.dim_estacion_pesaje (
    estacion_key    INTEGER PRIMARY KEY,
    cod_estacion    VARCHAR(50),
    nombre_estacion VARCHAR(200) NOT NULL
);

CREATE TABLE dwh.fact_pesaje (
    pesaje_id                INTEGER PRIMARY KEY,
    tiempo_key               INTEGER NOT NULL REFERENCES dwh.dim_tiempo(tiempo_key),
    estacion_key             INTEGER NOT NULL REFERENCES dwh.dim_estacion_pesaje(estacion_key),
    vehiculo_key             INTEGER NOT NULL REFERENCES dwh.dim_vehiculo(vehiculo_key),
    peso_bruto_kg            NUMERIC(12,2),
    peso_maximo_permitido_kg NUMERIC(12,2),
    exceso_kg                NUMERIC(12,2),
    pct_exceso               NUMERIC(8,4),
    flag_sobrepeso           BOOLEAN,
    src_sistema              VARCHAR(50)
);

CREATE TABLE dwh.fact_despacho_carga (
    despacho_id         INTEGER PRIMARY KEY,
    tiempo_key          INTEGER NOT NULL REFERENCES dwh.dim_tiempo(tiempo_key),
    geo_origen_key      INTEGER NOT NULL REFERENCES dwh.dim_geografia(geografia_key),
    geo_destino_key     INTEGER NOT NULL REFERENCES dwh.dim_geografia(geografia_key),
    vehiculo_key        INTEGER NOT NULL REFERENCES dwh.dim_vehiculo(vehiculo_key),
    mercancia_key       INTEGER NOT NULL REFERENCES dwh.dim_mercancia(mercancia_key),
    toneladas           NUMERIC(14,3),
    viajes              INTEGER,
    valor_flete         NUMERIC(16,2),
    distancia_km        NUMERIC(10,2),
    flete_por_ton_km    NUMERIC(14,4),
    src_sistema         VARCHAR(50)
);

CREATE TABLE dwh.fact_tiempos_logisticos (
    viaje_id                INTEGER PRIMARY KEY,
    tiempo_key              INTEGER NOT NULL REFERENCES dwh.dim_tiempo(tiempo_key),
    geo_origen_key          INTEGER NOT NULL REFERENCES dwh.dim_geografia(geografia_key),
    geo_destino_key         INTEGER NOT NULL REFERENCES dwh.dim_geografia(geografia_key),
    vehiculo_key            INTEGER NOT NULL REFERENCES dwh.dim_vehiculo(vehiculo_key),
    mercancia_key           INTEGER NOT NULL REFERENCES dwh.dim_mercancia(mercancia_key),
    horas_espera_cargue     NUMERIC(10,2),
    horas_cargue            NUMERIC(10,2),
    horas_transito          NUMERIC(10,2),
    horas_espera_descargue  NUMERIC(10,2),
    horas_descargue         NUMERIC(10,2),
    horas_totales           NUMERIC(10,2),
    horas_improductivas     NUMERIC(10,2),
    pct_improductivo        NUMERIC(8,4),
    valor_pagado            NUMERIC(16,2),
    src_sistema             VARCHAR(50)
);

CREATE INDEX idx_pesaje_tiempo  ON dwh.fact_pesaje(tiempo_key);
CREATE INDEX idx_pesaje_est     ON dwh.fact_pesaje(estacion_key);
CREATE INDEX idx_pesaje_veh     ON dwh.fact_pesaje(vehiculo_key);
CREATE INDEX idx_desp_tiempo    ON dwh.fact_despacho_carga(tiempo_key);
CREATE INDEX idx_desp_origen    ON dwh.fact_despacho_carga(geo_origen_key);
CREATE INDEX idx_desp_destino   ON dwh.fact_despacho_carga(geo_destino_key);
CREATE INDEX idx_desp_merc      ON dwh.fact_despacho_carga(mercancia_key);
CREATE INDEX idx_tiempos_tiempo ON dwh.fact_tiempos_logisticos(tiempo_key);
CREATE INDEX idx_tiempos_origen ON dwh.fact_tiempos_logisticos(geo_origen_key);
