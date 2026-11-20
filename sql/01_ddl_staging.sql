DROP SCHEMA IF EXISTS staging CASCADE;
CREATE SCHEMA staging;

CREATE TABLE staging.stg_pesaje (
    src_archivo                 VARCHAR(200),
    src_fila                    INTEGER,
    fecha                       VARCHAR(50),
    placa                       VARCHAR(100),
    categoria_vehiculo          VARCHAR(50),
    peso_registrado_en_bascula  VARCHAR(50),
    peso_maximo_vehicular       VARCHAR(50),
    estacion                    VARCHAR(200),
    codigo                      VARCHAR(50)
);

CREATE TABLE staging.stg_carga (
    src_archivo             VARCHAR(200),
    src_fila                INTEGER,
    anio                    VARCHAR(10),
    cod_config_vehiculo     VARCHAR(50),
    config_vehiculo         VARCHAR(200),
    codoperaciontransporte  VARCHAR(20),
    operaciontransporte     VARCHAR(100),
    codtipocontenedor       VARCHAR(20),
    tipocontenedor          VARCHAR(100),
    codmunicipioorigen      VARCHAR(20),
    municipioorigen         VARCHAR(200),
    departamentoorigen      VARCHAR(150),
    codmunicipiodestino     VARCHAR(20),
    municipiodestino        VARCHAR(200),
    departamentodestino     VARCHAR(150),
    codmercancia            VARCHAR(50),
    mercancia               VARCHAR(300),
    naturalezacarga         VARCHAR(100),
    viajestotales           VARCHAR(50),
    kilogramos              VARCHAR(50),
    galones                 VARCHAR(50),
    viajesliquidos          VARCHAR(50),
    viajesvalorcero         VARCHAR(50),
    kilometros              VARCHAR(50),
    valorespagados          VARCHAR(50)
);

CREATE TABLE staging.stg_despachos (
    src_archivo             VARCHAR(200),
    src_fila                INTEGER,
    periodo                 VARCHAR(20),
    cod_config_vehiculo     VARCHAR(50),
    config_vehiculo         VARCHAR(200),
    codoperaciontransporte  VARCHAR(20),
    operaciontransporte     VARCHAR(100),
    codtipocontenedor       VARCHAR(20),
    tipocontenedor          VARCHAR(100),
    codmunicipioorigen      VARCHAR(20),
    municipioorigen         VARCHAR(200),
    departamentoorigen      VARCHAR(150),
    codmunicipiodestino     VARCHAR(20),
    municipiodestino        VARCHAR(200),
    departamentodestino     VARCHAR(150),
    codmercancia            VARCHAR(50),
    mercancia               VARCHAR(300),
    naturalezacarga         VARCHAR(100),
    viajestotales           VARCHAR(50),
    kilogramos              VARCHAR(50),
    galones                 VARCHAR(50),
    viajesliquidos          VARCHAR(50),
    viajesvalorcero         VARCHAR(50),
    kilometros              VARCHAR(50),
    valorespagados          VARCHAR(50),
    corrigio_desplazamiento VARCHAR(5)
);

CREATE TABLE staging.stg_tiempos (
    src_archivo             VARCHAR(200),
    src_fila                INTEGER,
    periodo                 VARCHAR(20),
    naturaleza              VARCHAR(100),
    cod_producto            VARCHAR(50),
    producto                VARCHAR(300),
    cantidad                VARCHAR(50),
    unid_medida             VARCHAR(50),
    fechasalidacargue       VARCHAR(50),
    hora_salida_cargue      VARCHAR(50),
    fechallegadadescargue   VARCHAR(50),
    hora_llegada_descargue  VARCHAR(50),
    codigo_cargue           VARCHAR(20),
    cargue                  VARCHAR(200),
    codigo_descargue        VARCHAR(20),
    descargue               VARCHAR(200),
    horas_viaje             VARCHAR(50),
    horas_espera_cargue     VARCHAR(50),
    horas_cargue            VARCHAR(50),
    horas_espera_descargue  VARCHAR(50),
    horas_descargue         VARCHAR(50),
    valor_pactado           VARCHAR(50),
    valor_pagado            VARCHAR(50),
    cantidad_remesas_viaje  VARCHAR(50),
    empresa_transporte      VARCHAR(100),
    placa                   VARCHAR(100),
    configuracion           VARCHAR(50),
    conductor               VARCHAR(100)
);

CREATE TABLE staging.stg_empresas (
    src_archivo     VARCHAR(200),
    src_fila        INTEGER,
    nitempresa      VARCHAR(40),
    nombre          VARCHAR(300),
    direccion       VARCHAR(300),
    ciudad          VARCHAR(200),
    telefono        VARCHAR(120),
    emailalertas    VARCHAR(200),
    territorial     VARCHAR(150)
);

CREATE TABLE staging.dq_log (
    dq_id           INTEGER,
    tabla_origen    VARCHAR(100),
    regla           VARCHAR(200),
    severidad       VARCHAR(20),
    filas_afectadas INTEGER
);
