import os
import re
import sqlite3
import subprocess

from firma import firmar

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(RAIZ, "salidas", "transporte.db")
OUT = os.path.join(RAIZ, "salidas")

cx = sqlite3.connect(DB)
tablas = [r[0] for r in cx.execute(
    "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'dwh_%' ORDER BY name")]

AZUL_H, AZUL_D = "#BFBFBF", "#D9D9D9"
GRIS = "#FFFFFF"

def nodo(tabla):
    es_hecho = "fact" in tabla
    color = AZUL_H if es_hecho else AZUL_D
    cols = cx.execute(f"PRAGMA table_info({tabla})").fetchall()
    fks = {f[3]: (f[2], f[4]) for f in cx.execute(f"PRAGMA foreign_key_list({tabla})").fetchall()}
    filas = [f'<TR><TD BGCOLOR="{color}" COLSPAN="2"><FONT COLOR="black" POINT-SIZE="12">'
             f'<B>{tabla.replace("dwh_","")}</B></FONT></TD></TR>']
    for cid, nombre, tipo, notnull, dflt, pk in cols:
        marca = "PK" if pk else ("FK" if nombre in fks else "")
        bg = "#F2F2F2" if marca else GRIS
        filas.append(
            f'<TR><TD BGCOLOR="{bg}" ALIGN="LEFT" PORT="{nombre}">'
            f'<FONT POINT-SIZE="9">{"<B>" if marca else ""}{nombre}{"</B>" if marca else ""}'
            f'</FONT></TD>'
            f'<TD BGCOLOR="{bg}" ALIGN="LEFT"><FONT POINT-SIZE="8" COLOR="black">'
            f'{tipo} {marca}</FONT></TD></TR>')
    return (f'  "{tabla}" [label=<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0">'
            + "".join(filas) + "</TABLE>>];")

lineas = ['digraph DWH {', '  rankdir=LR;', '  graph [splines=ortho, nodesep=0.55, ranksep=1.5,'
          ' bgcolor="white", fontname="Arial",'
          ' labelloc="t", fontsize=18, fontcolor="black"];',
          '  node [shape=plaintext, fontname="Arial"];',
          '  edge [color="black", arrowhead=crow, arrowtail=none, penwidth=1.2];']

for tabla in tablas:
    lineas.append(nodo(tabla))

for tabla in tablas:
    for f in cx.execute(f"PRAGMA foreign_key_list({tabla})").fetchall():
        destino, col_local, col_dest = f[2], f[3], f[4]
        lineas.append(f'  "{destino}":"{col_dest}" -> "{tabla}":"{col_local}";')

lineas.append("}")
dot = "\n".join(lineas)
ruta_dot = os.path.join(OUT, "diagrama_relacional.dot")
with open(ruta_dot, "w", encoding="utf-8") as fh:
    fh.write(dot)

for fmt in ("png", "svg"):
    subprocess.run(["dot", f"-T{fmt}", ruta_dot, "-o",
                    os.path.join(OUT, f"diagrama_relacional.{fmt}")], check=True)
firmar(os.path.join(OUT, "diagrama_relacional.png"))
print(f"Diagrama generado: {len(tablas)} tablas -> salidas/diagrama_relacional.png|svg")
cx.close()
