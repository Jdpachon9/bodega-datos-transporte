"""Agrega la firma de Juan David Pachón Moya en una franja al pie de cada gráfico, sin tapar los datos.

Uso para imágenes ya generadas:  python etl/firma.py salidas/visualizaciones/visual_1_toneladas_por_departamento.png
"""
import os
import sys

from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIRMA = os.path.join(RAIZ, "salidas", "marca", "jd-linea.png")


def firmar(ruta):
    grafico = Image.open(ruta).convert("RGB")
    firma = Image.open(FIRMA).convert("RGBA")
    alto = max(24, round(grafico.width * 0.021))
    firma = firma.resize((round(firma.width * alto / firma.height), alto), Image.LANCZOS)
    margen = round(alto * 0.75)
    lienzo = Image.new("RGB", (grafico.width, grafico.height + alto + 2 * margen), "white")
    lienzo.paste(grafico, (0, 0))
    lienzo.paste(firma, (grafico.width - firma.width - margen, grafico.height + margen), firma)
    lienzo.save(ruta, optimize=True)


if __name__ == "__main__":
    for ruta in sys.argv[1:]:
        firmar(ruta)
        print("Firmado: " + ruta)
