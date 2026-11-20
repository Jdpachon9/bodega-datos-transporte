import os
import sqlite3
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.utils import get_column_letter

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cx = sqlite3.connect(os.path.join(RAIZ, "salidas", "transporte.db"))
q = lambda s: cx.execute(s).fetchall()
ENC, FILA, F, N = "D9D9D9", "F2F2F2", "Arial", "000000"
b = Border(*[Side(style="thin", color="BFBFBF")] * 4)
