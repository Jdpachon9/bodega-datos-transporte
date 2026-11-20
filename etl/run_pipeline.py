import csv
import os
import re
import sqlite3
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from transformaciones import limpiar_texto, limpiar_texto_upper, a_numero, a_fecha, tiempo_key

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(RAIZ, "data")
SQL = os.path.join(RAIZ, "sql")
SALIDAS = os.path.join(RAIZ, "salidas")
os.makedirs(SALIDAS, exist_ok=True)

DB = os.path.join(SALIDAS, "transporte.db")
LOTE = 25000
ANIO_MIN, ANIO_MAX = 2010, 2026

MESES_ES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio",
            "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
DIAS_ES = ["Lunes", "Martes", "Miercoles", "Jueves", "Viernes", "Sabado", "Domingo"]

DEPARTAMENTOS_OFICIALES = {
    "05": "Antioquia", "08": "Atlántico", "11": "Bogotá D.C.", "13": "Bolívar",
    "15": "Boyacá", "17": "Caldas", "18": "Caquetá", "19": "Cauca", "20": "Cesar",
    "23": "Córdoba", "25": "Cundinamarca", "27": "Chocó", "41": "Huila",
    "44": "La Guajira", "47": "Magdalena", "50": "Meta", "52": "Nariño",
    "54": "Norte de Santander", "63": "Quindío", "66": "Risaralda", "68": "Santander",
    "70": "Sucre", "73": "Tolima", "76": "Valle del Cauca", "81": "Arauca",
    "85": "Casanare", "86": "Putumayo", "88": "Archipiélago de San Andrés",
    "91": "Amazonas", "94": "Guainía", "95": "Guaviare", "97": "Vaupés", "99": "Vichada",
}

_dq = []
_seq = {}

def sk(d):
    _seq[d] = _seq.get(d, 0) + 1
    return _seq[d]

def log_dq(tabla, regla, severidad, filas):
    _dq.append((tabla, regla, severidad, filas))

def cod_divipola(valor):
    c = re.sub(r"\D", "", str(valor or ""))
    if not c:
        return None, None
    c = c.zfill(8)
    return c[:2], c[:5]

def pg_a_sqlite(texto):
    s = re.sub(r"DROP SCHEMA[^;]+;", "", texto, flags=re.I)
    s = re.sub(r"CREATE SCHEMA[^;]+;", "", s, flags=re.I)
    s = s.replace("staging.", "staging_").replace("dwh.", "dwh_")
    s = re.sub(r"NUMERIC\(\d+,\s*\d+\)", "REAL", s)
    s = re.sub(r"\bBOOLEAN\b", "INTEGER", s)
    return s

def t(n):
    return n.replace(".", "_")

def conectar():
    if os.path.exists(DB):
        os.remove(DB)
    cx = sqlite3.connect(DB)
    cx.execute("PRAGMA journal_mode = OFF")
    cx.execute("PRAGMA synchronous = OFF")
    cx.execute("PRAGMA cache_size = -80000")
    return cx

def ejecutar_script(cx, archivo):
    with open(os.path.join(SQL, archivo), encoding="utf-8") as fh:
        cx.executescript(pg_a_sqlite(fh.read()))
    print(f"  {archivo}")

def abrir(nombre, delim=None):
    ruta = os.path.join(DATA, nombre)
    if not os.path.exists(ruta):
        return None
    if delim is None:
        with open(ruta, encoding="utf-8-sig", errors="replace") as fh:
            linea = fh.readline()
        delim = max([",", ";", "\t", "|"], key=linea.count)
    fh = open(ruta, encoding="utf-8-sig", errors="replace", newline="")
    lector = csv.reader(fh, delimiter=delim)
    next(lector, None)
    return lector

def insertar(cur, tabla, ncols, generador, campos=None):
    ph = ",".join(["?"] * ncols)
    destino = f"{tabla} ({','.join(campos)})" if campos else tabla
    sql = f"INSERT INTO {destino} VALUES ({ph})"
    lote, total = [], 0
    for fila in generador:
        lote.append(fila)
        if len(lote) >= LOTE:
            cur.executemany(sql, lote)
            total += len(lote)
            lote = []
    if lote:
        cur.executemany(sql, lote)
        total += len(lote)
    return total

FUENTES = {
    "01_pesaje.csv": ("staging.stg_pesaje", 7),
    "02_carga.csv": ("staging.stg_carga", 23),
    "03_despachos.csv": ("staging.stg_despachos", 23),
    "04_tiempos.csv": ("staging.stg_tiempos", 26),
    "05_empresas.tsv": ("staging.stg_empresas", 7),
}

def corregir_desplazamiento(fila):
    if len(fila) < 23:
        return fila, "NO"
    if str(fila[13]).strip() and not re.fullmatch(r"\d+", str(fila[13]).strip()):
        return (fila[:13] + fila[14:] + [None])[:23], "SI"
    return fila, "NO"

def fase_extraccion(cx):
    print("\nEXTRACCION")
    cur = cx.cursor()
    for archivo, (tabla, ncols) in FUENTES.items():
        lector = abrir(archivo)
        if lector is None:
            print(f"  {archivo:20s} ausente")
            log_dq(tabla, "Archivo fuente ausente", "ADVERTENCIA", 0)
            continue
        es_desp = tabla.endswith("stg_despachos")
        total_cols = ncols + 1 if es_desp else ncols
        c = {"desp": 0, "mal": 0}

        def generar():
            for i, r in enumerate(lector):
                r = list(r)
                if len(r) < ncols - 2:
                    c["mal"] += 1
                    continue
                if es_desp:
                    r, marca = corregir_desplazamiento(r)
                    if marca == "SI":
                        c["desp"] += 1
                    r = list(r) + [marca]
                r = r + [None] * (total_cols - len(r))
                yield [archivo, i + 2] + r[:total_cols]

        n = insertar(cur, t(tabla), total_cols + 2, generar())
        cx.commit()
        print(f"  {archivo:20s} {n:>12,}")
        log_dq(tabla, "Registros extraidos a la capa de aterrizaje", "INFO", n)
        if c["desp"]:
            log_dq(tabla, "Filas con desplazamiento de columnas corregido", "ADVERTENCIA", c["desp"])
        if c["mal"]:
            log_dq(tabla, "Filas malformadas descartadas en la extraccion", "ERROR", c["mal"])

def cargar_dim_tiempo(cx):
    def gen():
        f = date(ANIO_MIN, 1, 1)
        while f <= date(ANIO_MAX, 12, 31):
            yield (tiempo_key(f), f.isoformat(), f.year, 1 if f.month <= 6 else 2,
                   (f.month - 1) // 3 + 1, f.month, MESES_ES[f.month - 1], f.day,
                   f.weekday() + 1, DIAS_ES[f.weekday()], 1 if f.weekday() >= 5 else 0,
                   f.strftime("%Y-%m"))
            f += timedelta(days=1)
    n = insertar(cx.cursor(), t("dwh.dim_tiempo"), 12, gen())
    print(f"  dim_tiempo            {n:>12,}")

def cargar_dim_geografia(cx):
    cur = cx.cursor()
    municipios = {}
    consultas = [
        ("staging.stg_carga", "codmunicipioorigen", "municipioorigen", "departamentoorigen"),
        ("staging.stg_carga", "codmunicipiodestino", "municipiodestino", "departamentodestino"),
        ("staging.stg_despachos", "codmunicipioorigen", "municipioorigen", "departamentoorigen"),
        ("staging.stg_despachos", "codmunicipiodestino", "municipiodestino", "departamentodestino"),
        ("staging.stg_tiempos", "codigo_cargue", "cargue", None),
        ("staging.stg_tiempos", "codigo_descargue", "descargue", None),
    ]
    for tab, ccod, cmun, cdep in consultas:
        sel = f"{ccod}, {cmun}, {cdep}" if cdep else f"{ccod}, {cmun}, ''"
        cur.execute(f"SELECT DISTINCT {sel} FROM {t(tab)}")
        for cod, mun, dep in cur:
            cd, cm = cod_divipola(cod)
            if not cd:
                continue
            dep_l = limpiar_texto(dep).title()
            mun_l = limpiar_texto(mun).upper()
            if dep_l and mun_l.endswith(" " + dep_l.upper()):
                mun_l = mun_l[: -(len(dep_l) + 1)].strip()
            actual = municipios.get(cm)
            if actual is None or (dep_l and not actual[1]):
                municipios[cm] = (cd, dep_l, mun_l.title() or None)

    depto_por_cod = {}
    for cm, (cd, dep, mun) in municipios.items():
        if dep:
            depto_por_cod.setdefault(cd, dep)

    filas = [(-1, None, "NO DEFINIDO", None, None)]
    idx, sin_dep = {}, 0
    for cm, (cd, dep, mun) in sorted(municipios.items()):
        if not dep:
            dep = depto_por_cod.get(cd)
        dep = DEPARTAMENTOS_OFICIALES.get(cd, dep)
        if not dep:
            dep, sin_dep = "NO DEFINIDO", sin_dep + 1
        k = sk("geo")
        filas.append((k, cd, dep, cm, mun))
        idx[cm] = k
    insertar(cx.cursor(), t("dwh.dim_geografia"), 5, filas)
    log_dq("dim_geografia", "Codigos territoriales sin nombre de departamento en las fuentes",
           "ADVERTENCIA", sin_dep)
    print(f"  dim_geografia         {len(filas):>12,}")
    return idx

def geo(idx, cod):
    return idx.get(cod_divipola(cod)[1], -1)

def cargar_dim_vehiculo(cx):
    cur = cx.cursor()
    combos = {}
    cur.execute(f"SELECT categoria_vehiculo, MIN(CAST(peso_maximo_vehicular AS REAL)), "
                f"MAX(CAST(peso_maximo_vehicular AS REAL)) FROM {t('staging.stg_pesaje')} "
                f"GROUP BY categoria_vehiculo")
    for cfg, mn, mx in cur:
        c = limpiar_texto_upper(cfg)
        if c:
            combos[c] = [None, mn, mx]
    for tab, ccfg, cdes in [("staging.stg_carga", "cod_config_vehiculo", "config_vehiculo"),
                            ("staging.stg_despachos", "cod_config_vehiculo", "config_vehiculo"),
                            ("staging.stg_tiempos", "configuracion", None)]:
        sel = f"{ccfg}, {cdes}" if cdes else f"{ccfg}, ''"
        cur.execute(f"SELECT DISTINCT {sel} FROM {t(tab)}")
        for cfg, des in cur:
            c = limpiar_texto_upper(cfg)
            if not c:
                continue
            d = limpiar_texto(des)
            if c not in combos:
                combos[c] = [d or None, None, None]
            elif d and not combos[c][0]:
                combos[c][0] = d
    filas = [(-1, "NO DEFINIDO", None, None, None)]
    idx = {}
    for cfg, (des, mn, mx) in sorted(combos.items()):
        k = sk("veh")
        filas.append((k, cfg, des, mn, mx))
        idx[cfg] = k
    insertar(cx.cursor(), t("dwh.dim_vehiculo"), 5, filas)
    print(f"  dim_vehiculo          {len(filas):>12,}")
    return idx

def cargar_dim_mercancia(cx):
    cur = cx.cursor()
    combos = {}
    for tab, cc, cp, cn in [
            ("staging.stg_carga", "codmercancia", "mercancia", "naturalezacarga"),
            ("staging.stg_despachos", "codmercancia", "mercancia", "naturalezacarga"),
            ("staging.stg_tiempos", "cod_producto", "producto", "naturaleza")]:
        cur.execute(f"SELECT DISTINCT {cc}, {cp}, {cn} FROM {t(tab)}")
        for cod, prod, nat in cur:
            c = re.sub(r"\D", "", str(cod or "")).lstrip("0")
            if not c:
                continue
            p, na = limpiar_texto(prod)[:300], limpiar_texto(nat)
            if c not in combos or (na and not combos[c][1]):
                combos[c] = (p, na)
    filas = [(-1, None, "NO DEFINIDO", None)]
    idx = {}
    for cod, (prod, nat) in sorted(combos.items()):
        k = sk("merc")
        filas.append((k, cod, prod or "NO DEFINIDO", nat or None))
        idx[cod] = k
    insertar(cx.cursor(), t("dwh.dim_mercancia"), 4, filas)
    print(f"  dim_mercancia         {len(filas):>12,}")
    return idx

def merc(idx, cod):
    return idx.get(re.sub(r"\D", "", str(cod or "")).lstrip("0"), -1)

def cargar_dim_empresa(cx):
    cur = cx.cursor()
    try:
        cur.execute(f"SELECT DISTINCT nitempresa, nombre, ciudad, territorial "
                    f"FROM {t('staging.stg_empresas')}")
        registros = cur.fetchall()
    except sqlite3.OperationalError:
        registros = []
    filas, vistos = [(-1, None, "NO DEFINIDO", None, None)], set()
    for nit, nom, ciu, ter in registros:
        n = limpiar_texto(nit)
        if not n or n in vistos:
            continue
        vistos.add(n)
        filas.append((sk("emp"), n, limpiar_texto(nom)[:300] or "NO DEFINIDO",
                      limpiar_texto(ciu) or None, limpiar_texto(ter) or None))
    insertar(cx.cursor(), t("dwh.dim_empresa"), 5, filas)
    print(f"  dim_empresa           {len(filas):>12,}")

def cargar_dim_estacion(cx):
    cur = cx.cursor()
    cur.execute(f"SELECT DISTINCT codigo, estacion FROM {t('staging.stg_pesaje')}")
    vistos = {}
    for cod, nom in cur:
        c = limpiar_texto_upper(cod)
        if c and c not in vistos:
            vistos[c] = limpiar_texto(nom)
    filas = [(-1, None, "NO DEFINIDO")]
    for cod, nom in sorted(vistos.items()):
        filas.append((sk("est"), cod, nom or "NO DEFINIDO"))
    insertar(cx.cursor(), t("dwh.dim_estacion_pesaje"), 3, filas)
    print(f"  dim_estacion_pesaje   {len(filas):>12,}")

def cargar_fact_pesaje(cx):
    cur = cx.cursor()
    total_stg = cur.execute(f"SELECT COUNT(*) FROM {t('staging.stg_pesaje')}").fetchone()[0]
    resto = "substr(p.fecha, instr(p.fecha, '/') + 1)"
    base = f"""
        SELECT p.rowid AS rid,
               upper(trim(p.codigo)) AS cod_est,
               upper(trim(p.categoria_vehiculo)) AS cfg,
               CAST(p.peso_registrado_en_bascula AS REAL) AS peso,
               NULLIF(CAST(p.peso_maximo_vehicular AS REAL), 0) AS pmax,
               CAST(substr(p.fecha, 1, instr(p.fecha, '/') - 1) AS INTEGER) AS d,
               CAST(substr({resto}, 1, instr({resto}, '/') - 1) AS INTEGER) AS m,
               CAST(substr({resto}, instr({resto}, '/') + 1) AS INTEGER) AS y
        FROM {t('staging.stg_pesaje')} p
        WHERE instr(p.fecha, '/') > 0
    """
    cur.execute(f"""
        INSERT INTO {t('dwh.fact_pesaje')}
        SELECT b.rid,
               b.y * 10000 + b.m * 100 + b.d,
               COALESCE(e.estacion_key, -1),
               COALESCE(v.vehiculo_key, -1),
               b.peso,
               b.pmax,
               CASE WHEN b.pmax IS NULL THEN NULL
                    ELSE MAX(0.0, ROUND(b.peso - b.pmax, 2)) END,
               CASE WHEN b.pmax IS NULL THEN NULL
                    ELSE ROUND(MAX(0.0, b.peso - b.pmax) / b.pmax, 4) END,
               CASE WHEN b.pmax IS NOT NULL AND b.peso > b.pmax THEN 1 ELSE 0 END,
               'F1_PESAJE'
        FROM ({base}) b
        LEFT JOIN {t('dwh.dim_estacion_pesaje')} e ON e.cod_estacion = b.cod_est
        LEFT JOIN {t('dwh.dim_vehiculo')} v ON v.configuracion = b.cfg
        WHERE b.y BETWEEN {ANIO_MIN} AND {ANIO_MAX}
          AND b.m BETWEEN 1 AND 12
          AND b.d BETWEEN 1 AND 31
          AND b.peso > 0
    """)
    cx.commit()
    n = cur.execute(f"SELECT COUNT(*) FROM {t('dwh.fact_pesaje')}").fetchone()[0]
    sin_max = cur.execute(f"SELECT COUNT(*) FROM {t('dwh.fact_pesaje')} "
                          f"WHERE peso_maximo_permitido_kg IS NULL").fetchone()[0]
    log_dq("fact_pesaje", "Rechazo por fecha invalida, fuera de rango o peso no positivo",
           "ERROR", total_stg - n)
    log_dq("fact_pesaje", "Registros sin peso maximo permitido en la fuente",
           "ADVERTENCIA", sin_max)
    print(f"  fact_pesaje           {n:>12,}   rechazos {total_stg - n:,}")

def cargar_fact_despacho(cx, idx_geo, idx_veh, idx_merc):
    cur = cx.cursor()
    cur_ins = cx.cursor()
    c = {"rech": 0}
    total = 0
    for tab, ccol, marca in [("staging.stg_carga", "anio", "F2_CARGA"),
                             ("staging.stg_despachos", "periodo", "F3_DESPACHOS")]:
        cur.execute(f"SELECT {ccol}, codmunicipioorigen, codmunicipiodestino, "
                    f"cod_config_vehiculo, codmercancia, viajestotales, kilogramos, "
                    f"kilometros, valorespagados FROM {t(tab)}")

        def gen():
            for r in cur:
                p = re.sub(r"\D", "", str(r[0] or ""))
                if len(p) == 4:
                    f = date(int(p), 1, 1)
                elif len(p) == 6 and 1 <= int(p[4:]) <= 12:
                    f = date(int(p[:4]), int(p[4:]), 1)
                else:
                    f = None
                kg = a_numero(r[6], 2)
                if f is None or kg is None or not (ANIO_MIN <= f.year <= ANIO_MAX):
                    c["rech"] += 1
                    continue
                ton = round(kg / 1000.0, 3)
                viajes = int(a_numero(r[5]) or 0)
                km_total = a_numero(r[7], 2)
                val = a_numero(r[8], 2)
                km = round(km_total / viajes, 2) if km_total and viajes > 0 else None
                ftk = round(val / (ton * km), 2) if val and ton and km and ton * km > 0 else None
                yield (sk("fd"), tiempo_key(f), geo(idx_geo, r[1]), geo(idx_geo, r[2]),
                       idx_veh.get(limpiar_texto_upper(r[3]), -1), merc(idx_merc, r[4]),
                       ton, viajes, val, km, ftk, marca)

        total += insertar(cur_ins, t("dwh.fact_despacho_carga"), 12, gen())
        cx.commit()
    log_dq("fact_despacho_carga", "Rechazo por periodo o kilogramos no convertible",
           "ERROR", c["rech"])
    print(f"  fact_despacho_carga   {total:>12,}   rechazos {c['rech']:,}")

def cargar_fact_tiempos(cx, idx_geo, idx_veh, idx_merc):
    cur = cx.cursor()
    cur.execute(f"SELECT periodo, fechasalidacargue, codigo_cargue, codigo_descargue, "
                f"configuracion, cod_producto, horas_espera_cargue, horas_cargue, "
                f"horas_viaje, horas_espera_descargue, horas_descargue, valor_pagado "
                f"FROM {t('staging.stg_tiempos')}")
    c = {"rech": 0, "atip": 0}

    def gen():
        for r in cur:
            f = a_fecha(str(r[1] or "").split("T")[0])
            if f is None:
                p = re.sub(r"\D", "", str(r[0] or ""))
                f = date(int(p[:4]), int(p[4:6]), 1) if len(p) >= 6 else None
            h = [a_numero(x, 2) for x in (r[6], r[7], r[8], r[9], r[10])]
            if f is None or any(v is None for v in h) or not (ANIO_MIN <= f.year <= ANIO_MAX):
                c["rech"] += 1
                continue
            tot = round(sum(h), 2)
            if tot > 240 or tot <= 0:
                c["atip"] += 1
                continue
            improd = round(h[0] + h[3], 2)
            yield (sk("ft"), tiempo_key(f), geo(idx_geo, r[2]), geo(idx_geo, r[3]),
                   idx_veh.get(limpiar_texto_upper(r[4]), -1), merc(idx_merc, r[5]),
                   h[0], h[1], h[2], h[3], h[4], tot, improd,
                   round(improd / tot, 4), a_numero(r[11], 2), "F4_TIEMPOS")

    n = insertar(cx.cursor(), t("dwh.fact_tiempos_logisticos"), 16, gen())
    cx.commit()
    log_dq("fact_tiempos_logisticos", "Rechazo por fecha o tiempos no convertibles",
           "ERROR", c["rech"])
    log_dq("fact_tiempos_logisticos",
           "Viajes descartados por duracion nula o superior a 240 horas", "ADVERTENCIA", c["atip"])
    print(f"  fact_tiempos_logisticos {n:>10,}   descartados {c['atip']:,}")

def main():
    cx = conectar()
    print("DDL")
    ejecutar_script(cx, "01_ddl_staging.sql")
    ejecutar_script(cx, "02_ddl_dwh.sql")
    fase_extraccion(cx)
    print("\nDIMENSIONES")
    cargar_dim_tiempo(cx)
    idx_geo = cargar_dim_geografia(cx)
    idx_veh = cargar_dim_vehiculo(cx)
    idx_merc = cargar_dim_mercancia(cx)
    cargar_dim_empresa(cx)
    cargar_dim_estacion(cx)
    cx.commit()
    print("\nHECHOS")
    cargar_fact_pesaje(cx)
    cargar_fact_despacho(cx, idx_geo, idx_veh, idx_merc)
    cargar_fact_tiempos(cx, idx_geo, idx_veh, idx_merc)

    agg = {}
    for tab, regla, sev, n in _dq:
        agg[(tab, regla, sev)] = agg.get((tab, regla, sev), 0) + n
    cx.executemany(f"INSERT INTO {t('staging.dq_log')} VALUES (?,?,?,?,?)",
                   [(i + 1, k[0], k[1], k[2], v) for i, (k, v) in enumerate(agg.items())])
    cx.commit()

    print("\nCALIDAD DE DATOS")
    for (tab, regla, sev), n in sorted(agg.items(), key=lambda x: -x[1]):
        if sev != "INFO":
            print(f"  {sev:12s} {tab.split('.')[-1]:24s} {regla:62s} {n:>10,}")

    print("\nINTEGRIDAD REFERENCIAL")
    for nombre, q in [
        ("fact_pesaje sin dim_tiempo",
         f"SELECT COUNT(*) FROM {t('dwh.fact_pesaje')} f LEFT JOIN {t('dwh.dim_tiempo')} d "
         f"ON f.tiempo_key=d.tiempo_key WHERE d.tiempo_key IS NULL"),
        ("fact_despacho sin dim_geografia",
         f"SELECT COUNT(*) FROM {t('dwh.fact_despacho_carga')} f "
         f"LEFT JOIN {t('dwh.dim_geografia')} d ON f.geo_origen_key=d.geografia_key "
         f"WHERE d.geografia_key IS NULL"),
        ("fact_tiempos sin dim_vehiculo",
         f"SELECT COUNT(*) FROM {t('dwh.fact_tiempos_logisticos')} f "
         f"LEFT JOIN {t('dwh.dim_vehiculo')} d ON f.vehiculo_key=d.vehiculo_key "
         f"WHERE d.vehiculo_key IS NULL"),
        ("despachos con geografia no definida",
         f"SELECT COUNT(*) FROM {t('dwh.fact_despacho_carga')} WHERE geo_origen_key=-1"),
    ]:
        n = cx.execute(q).fetchone()[0]
        print(f"  {'OK ' if n == 0 else 'REV'}  {nombre:44s} {n:>10,}")
    cx.close()

if __name__ == "__main__":
    main()
