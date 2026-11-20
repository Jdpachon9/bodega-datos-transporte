let
    RutaArchivo = "C:\Proyecto\data\06_maestra_departamentos.csv",

    Origen = Csv.Document(
        File.Contents(RutaArchivo),
        [Delimiter = ";", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),

    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),

    Tipado = Table.TransformColumnTypes(
        Encabezados,
        {
            {"cod_dane_dpto", type text}, {"departamento", type text},
            {"cod_dane_mpio", type text}, {"municipio", type text},
            {"region", type text}
        }
    ),

    fnLimpiar = (Texto as nullable text) as nullable text =>
        let
            Base = if Texto = null then "" else Text.Trim(Texto),
            SinTildes = List.Accumulate(
                {
                    {"á","a"},{"é","e"},{"í","i"},{"ó","o"},{"ú","u"},{"ü","u"},
                    {"Á","A"},{"É","E"},{"Í","I"},{"Ó","O"},{"Ú","U"},{"Ü","U"},
                    {"ñ","n"},{"Ñ","N"}
                },
                Base,
                (estado, par) => Text.Replace(estado, par{0}, par{1})
            ),
            SinEspeciales = List.Accumulate(
                Text.ToList("!@#$%^&*()[]{}:;""...<>?\/^~"),
                SinTildes,
                (estado, caracter) => Text.Replace(estado, caracter, "")
            ),
            Limpio = Text.Trim(
                Text.Combine(
                    List.Select(Text.Split(SinEspeciales, " "), each _ <> ""),
                    " "
                )
            )
        in
            Limpio,

    Limpiado = Table.TransformColumns(
        Tipado,
        {
            {"departamento", fnLimpiar, type text},
            {"municipio",    fnLimpiar, type text},
            {"region",       fnLimpiar, type text}
        }
    ),

    TablaNormalizacion = #table(
        {"clave", "valor"},
        {
            {"BOGOTA DC",                "Bogota"},
            {"BARRANQUILLA",             "Atlantico"},
            {"BUENAVENTURA",             "Valle del Cauca"},
            {"SAN ANDRES Y PROVIDENCIA", "San Andres"},
            {"CARTAGENA",                "Bolivar"},
            {"SANTA MARTA",              "Magdalena"},
            {"CALI",                     "Valle del Cauca"},
            {"BOGOTA",           "Bogota"},
            {"BOGOTA D C",       "Bogota"},
            {"DISTRITO CAPITAL", "Bogota"},
            {"MEDELLIN",         "Antioquia"},
            {"TURBO",            "Antioquia"},
            {"BUCARAMANGA",      "Santander"},
            {"BARRANCABERMEJA",  "Santander"},
            {"CUCUTA",           "Norte de Santander"},
            {"N DE SANTANDER",   "Norte de Santander"},
            {"IBAGUE",           "Tolima"},
            {"NEIVA",            "Huila"},
            {"PEREIRA",          "Risaralda"},
            {"MANIZALES",        "Caldas"},
            {"ARMENIA",          "Quindio"},
            {"VILLAVICENCIO",    "Meta"},
            {"MONTERIA",         "Cordoba"},
            {"SINCELEJO",        "Sucre"},
            {"VALLEDUPAR",       "Cesar"},
            {"RIOHACHA",         "La Guajira"},
            {"GUAJIRA",          "La Guajira"},
            {"POPAYAN",          "Cauca"},
            {"PASTO",            "Narino"},
            {"TUMACO",           "Narino"},
            {"VALLE",            "Valle del Cauca"}
        }
    ),

    fnNormalizar = (Depto as nullable text) as text =>
        let
            Clave  = Text.Upper(Text.Trim(if Depto = null then "" else Depto)),
            Coincidencia = Table.SelectRows(TablaNormalizacion, each [clave] = Clave),
            Salida = if Clave = "" then "NO DEFINIDO"
                     else if Table.RowCount(Coincidencia) > 0 then Coincidencia{0}[valor]
                     else Depto
        in
            Salida,

    Normalizado = Table.TransformColumns(
        Limpiado, {{"departamento", fnNormalizar, type text}}
    ),

    CodigosFijos = Table.TransformColumns(
        Normalizado,
        {
            {"cod_dane_dpto", each Text.PadStart(Text.From(_), 2, "0"), type text},
            {"cod_dane_mpio", each Text.PadStart(Text.From(_), 5, "0"), type text}
        }
    ),

    SinNulos    = Table.SelectRows(CodigosFijos, each [departamento] <> "NO DEFINIDO"),
    SinDuplicados = Table.Distinct(SinNulos, {"cod_dane_mpio"}),

    ConLlave = Table.AddColumn(
        SinDuplicados,
        "llave_geo",
        each Text.Upper([departamento]) & "|" & Text.Upper([municipio]),
        type text
    ),

    Final = Table.SelectColumns(
        ConLlave,
        {"cod_dane_dpto", "departamento", "cod_dane_mpio", "municipio", "region", "llave_geo"}
    )
in
    Final
