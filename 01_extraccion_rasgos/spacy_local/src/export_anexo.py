"""
Exportación del Anexo II (matriz documento × 30 rasgos lingüísticos) a Excel (.xlsx) y CSV.
"""

from __future__ import annotations

from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import pandas as pd


HEADER_FILL = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
BODY_FONT = Font(color="111827", size=10)
THIN_BORDER = Border(
    left=Side(style="thin", color="D1D5DB"),
    right=Side(style="thin", color="D1D5DB"),
    top=Side(style="thin", color="D1D5DB"),
    bottom=Side(style="thin", color="D1D5DB"),
)


def _autofit_columns(ws: openpyxl.worksheet.worksheet.Worksheet, min_width: int = 12, max_width: int = 40) -> None:
    for col_idx in range(1, ws.max_column + 1):
        max_len = 0
        col_letter = get_column_letter(col_idx)
        for row_idx in range(1, ws.max_row + 1):
            val = ws.cell(row=row_idx, column=col_idx).value
            if val is not None:
                max_len = max(max_len, len(str(val)))
        ws.column_dimensions[col_letter].width = max(min_width, min(max_len + 4, max_width))


def export_anexo_ii(df_features: pd.DataFrame, outputs_dir: Path) -> tuple[Path, Path]:
    """Exporta la tabla intermedia por documento (Anexo II) a .xlsx y .csv."""
    outputs_dir.mkdir(parents=True, exist_ok=True)
    csv_path = outputs_dir / "anexo_II_rasgos_por_documento.csv"
    xlsx_path = outputs_dir / "anexo_II_rasgos_por_documento.xlsx"

    df_export = df_features.drop(columns=["etc_non_punct_count"], errors="ignore")
    df_export.to_csv(csv_path, index=False, sep=";", encoding="utf-8-sig")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Rasgos_por_documento"
    headers = list(df_export.columns)
    ws.append(headers)

    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws.row_dimensions[1].height = 28

    for row_idx, (_, row) in enumerate(df_export.iterrows(), start=2):
        ws.append([row[h] for h in headers])
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.font = BODY_FONT
            cell.border = THIN_BORDER

    ws.freeze_panes = "A2"
    _autofit_columns(ws)
    wb.save(xlsx_path)
    return xlsx_path, csv_path
