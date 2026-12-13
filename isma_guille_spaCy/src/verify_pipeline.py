"""
Controles de calidad automáticos (Etapa 1: Fases 2 y 3 + verificación Excel).
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np
import openpyxl
import pandas as pd

from src.extract_spacy_features import FEATURE_NAMES


PUNCT_SUBTYPE_FEATURES = [
    "Proporción de comas",
    "Proporción de comillas",
    "Proporción de dos puntos",
    "Proporción de puntos suspensivos o 'etc.'",
    "Proporción de paréntesis de apertura",
    "Proporción de paréntesis de cierre",
    "Proporción de puntos",
    "Proporción de punto y comas",
    "Proporción de otra puntuación",
]


def verify_parsed_docs(docs: list[dict[str, Any]], config: dict[str, Any], logger: logging.Logger) -> None:
    """Control 1: Conteo de <doc>, presencia de los 5 tipo_version y textos no vacíos."""
    if not docs:
        raise AssertionError("No se extrajo ningún documento <doc> del archivo .vert.")

    expected_classes = {config["negative_class"], *config["llm_classes"]}
    found_classes = {d.get("tipo_version", "") for d in docs}
    missing = expected_classes - found_classes
    if missing:
        raise AssertionError(f"Faltan valores de tipo_version en el corpus: {sorted(missing)}")

    empty_docs = [d.get("id", "<sin id>") for d in docs if not str(d.get("text", "")).strip()]
    if empty_docs:
        raise AssertionError(f"Se encontraron documentos con texto vacío: {empty_docs}")

    counts = pd.Series([d["tipo_version"] for d in docs]).value_counts().to_dict()
    logger.info("[CONTROL 1 OK] Total <doc>=%d | Distribución tipo_version=%s", len(docs), counts)


def verify_features_df(df: pd.DataFrame, docs_count: int, logger: logging.Logger) -> None:
    """Control 2: Ausencia de NaN/inf, rangos [0, 1] y coherencia de puntuación (#21 vs #22-#30)."""
    if len(df) != docs_count:
        raise AssertionError(f"Filas en Anexo II ({len(df)}) != documentos parseados ({docs_count}).")

    feat_matrix = df[FEATURE_NAMES]
    if feat_matrix.isna().any().any():
        bad_cols = feat_matrix.columns[feat_matrix.isna().any()].tolist()
        raise AssertionError(f"Se detectaron NaN en los rasgos: {bad_cols}")

    if np.isinf(feat_matrix.to_numpy(dtype=float)).any():
        raise AssertionError("Se detectaron valores infinitos en los rasgos.")

    for col in FEATURE_NAMES:
        col_min = float(df[col].min())
        col_max = float(df[col].max())
        if col_min < -1e-9 or col_max > 1.0 + 1e-9:
            raise AssertionError(f"Rasgo '{col}' fuera de rango [0, 1]: min={col_min}, max={col_max}")

    total_punct = df["Proporción de símbolos ortográficos"].to_numpy(dtype=float)
    subtypes_sum = df[PUNCT_SUBTYPE_FEATURES].sum(axis=1).to_numpy(dtype=float)
    etc_adj = (df["etc_non_punct_count"] / df["total_tokens"].replace(0, 1)).to_numpy(dtype=float)
    max_diff = float(np.max(np.abs((subtypes_sum - etc_adj) - total_punct)))
    if max_diff > 1e-9:
        raise AssertionError(
            f"Incoherencia entre #21 y suma de subtipos de puntuación (#22-#30): max_diff={max_diff}"
        )

    logger.info(
        "[CONTROL 2 OK] %d filas × 30 rasgos sin NaN/inf, rangos en [0, 1], coherencia puntuación max_diff=%.2e",
        len(df),
        max_diff,
    )


def verify_anexo_excel(anexo_ii_xlsx: Path, df: pd.DataFrame, logger: logging.Logger) -> None:
    """Control 3: Reapertura con openpyxl comprobando dimensiones y encabezados exactos."""
    if not anexo_ii_xlsx.exists():
        raise AssertionError(f"No existe el archivo Excel generado: {anexo_ii_xlsx}")

    wb = openpyxl.load_workbook(anexo_ii_xlsx, read_only=True)
    ws = wb.active
    rows = ws.max_row
    cols = ws.max_column
    excel_headers = [ws.cell(row=1, column=c).value for c in range(1, cols + 1)]
    wb.close()

    expected_headers = [c for c in df.columns if c != "etc_non_punct_count"]
    expected_rows = len(df) + 1
    expected_cols = len(expected_headers)
    if rows != expected_rows or cols != expected_cols:
        raise AssertionError(
            f"{anexo_ii_xlsx.name} tiene dimensiones ({rows}×{cols}); esperadas ({expected_rows}×{expected_cols})."
        )

    if excel_headers != expected_headers or "etc_non_punct_count" in excel_headers:
        raise AssertionError("Los encabezados de la fila 1 en el Excel no coinciden con los esperados.")

    logger.info(
        "[CONTROL 3 OK] Excel '%s' reabierto con openpyxl (%d filas × %d columnas, encabezados exactos).",
        anexo_ii_xlsx.name,
        rows,
        cols,
    )
