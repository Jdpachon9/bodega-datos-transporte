import re
import unicodedata

_ACENTOS_ORIGEN = "áéíóúÁÉÍÓÚñÑ"
_ACENTOS_DESTINO = "aeiouAEIOUnN"
_TABLA_ACENTOS = str.maketrans(_ACENTOS_ORIGEN, _ACENTOS_DESTINO)

_CARACTERES_A_ELIMINAR = "!@#$%^&*()[]{}::\"../<>?\\/^~"
_TABLA_ELIMINAR = str.maketrans("", "", _CARACTERES_A_ELIMINAR)

_EXTRA = {"ü": "u", "Ü": "U", "à": "a", "è": "e", "ì": "i", "ò": "o", "ù": "u",
          "\u2018": "", "\u2019": "", "\u201c": "", "\u201d": "", "\u2013": "-", "\u2014": "-"}

def limpiar_texto(valor, aplicar_extension=True):

    if valor is None:
        return ""
    s = str(valor)
    if s.strip().lower() in ("nan", "null", "none", "n/a", "#n/a", "-", ""):
        return ""
    s = s.translate(_TABLA_ACENTOS)
    if aplicar_extension:
        for k, v in _EXTRA.items():
            s = s.replace(k, v)

        s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    s = s.translate(_TABLA_ELIMINAR)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def limpiar_texto_upper(valor):

    return limpiar_texto(valor).upper()

MAPA_ENUNCIADO = {
    "BOGOTA DC": "Bogota",
    "BARRANQUILLA": "Atlantico",
    "BUENAVENTURA": "Valle del Cauca",
    "SAN ANDRES Y PROVIDENCIA": "San Andres",
    "CARTAGENA": "Bolivar",
    "SANTA MARTA": "Magdalena",
    "CALI": "Valle del Cauca",
}

MAPA_AMPLIADO = {

    "BOGOTA": "Bogota",
    "BOGOTA D C": "Bogota",
    "BOGOTA DC DC": "Bogota",
    "DC": "Bogota",
    "DISTRITO CAPITAL": "Bogota",
    "CUNDINAMARCA BOGOTA": "Bogota",
    "MEDELLIN": "Antioquia",
    "TURBO": "Antioquia",
    "BUCARAMANGA": "Santander",
    "BARRANCABERMEJA": "Santander",
    "CUCUTA": "Norte de Santander",
    "IBAGUE": "Tolima",
    "NEIVA": "Huila",
    "PEREIRA": "Risaralda",
    "MANIZALES": "Caldas",
    "ARMENIA": "Quindio",
    "VILLAVICENCIO": "Meta",
    "MONTERIA": "Cordoba",
    "SINCELEJO": "Sucre",
    "VALLEDUPAR": "Cesar",
    "RIOHACHA": "La Guajira",
    "POPAYAN": "Cauca",
    "PASTO": "Narino",
    "TUMACO": "Narino",

    "VALLE": "Valle del Cauca",
    "VALLE DEL CAUCA": "Valle del Cauca",
    "NARINO": "Narino",
    "GUAJIRA": "La Guajira",
    "LA GUAJIRA": "La Guajira",
    "NORTE DE SANTANDER": "Norte de Santander",
    "N DE SANTANDER": "Norte de Santander",
    "SAN ANDRES": "San Andres",
    "ARCHIPIELAGO DE SAN ANDRES": "San Andres",
    "ARCHIPIELAGO DE SAN ANDRES PROVIDENCIA Y SANTA CATALINA": "San Andres",
    "QUINDIO": "Quindio",
    "ATLANTICO": "Atlantico",
    "BOLIVAR": "Bolivar",
    "MAGDALENA": "Magdalena",
    "CORDOBA": "Cordoba",
    "BOYACA": "Boyaca",
    "CAQUETA": "Caqueta",
    "CHOCO": "Choco",
    "VAUPES": "Vaupes",
    "GUAINIA": "Guainia",
}

_MAPA = {**{k: v for k, v in MAPA_AMPLIADO.items()}, **MAPA_ENUNCIADO}

def normalizar_departamento(valor):

    limpio = limpiar_texto(valor)
    if not limpio:
        return "NO DEFINIDO"
    clave = re.sub(r"\s+", " ", limpio.upper().replace(".", "").replace(",", " ")).strip()
    return _MAPA.get(clave, limpio)

def a_numero(valor, decimales=None):
    if valor is None:
        return None
    s = str(valor).strip()
    if s == "" or s.lower() in ("nan", "null", "none", "n/a", "-"):
        return None
    s = re.sub(r"[^\d,.\-]", "", s)
    if not s or s in ("-", ".", ","):
        return None
    if "," in s and "." in s:

        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        partes = s.split(",")

        s = s.replace(",", "") if len(partes[-1]) == 3 and len(partes) > 1 else s.replace(",", ".")
    try:
        n = float(s)
    except ValueError:
        return None
    return round(n, decimales) if decimales is not None else n

_FORMATOS_FECHA = ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d",
                   "%m/%d/%Y", "%Y%m%d", "%d/%m/%y", "%Y-%m-%d %H:%M:%S"]

def a_fecha(valor):

    from datetime import datetime
    if valor is None:
        return None
    s = str(valor).strip()
    if not s or s.lower() in ("nan", "null", "none"):
        return None
    s = s.split(" ")[0] if len(s) > 10 and ":" not in s[:10] else s
    for f in _FORMATOS_FECHA:
        try:
            return datetime.strptime(s, f).date()
        except ValueError:
            continue
    return None

def tiempo_key(fecha):

    return None if fecha is None else fecha.year * 10000 + fecha.month * 100 + fecha.day
