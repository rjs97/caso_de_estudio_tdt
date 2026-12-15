"""
Fase 2: Parser del archivo Vertical (.vert) de Sketch Engine.

Extrae los metadatos estructurales de cada <doc ...> y reconstruye el texto
limpio de cada documento utilizando únicamente la columna 0 (word) de los tokens,
junto con las etiquetas <g/> (unión sin espacio) y </s> (cierre de oración).
Ignora las columnas morfosintácticas de FreeLing (col[1:]) y las etiquetas
estructurales auxiliares (<docx ...>, </docx>, <archive_file ...>, <cuerpo>,
<resumen>, <introduccion>, <conclusiones>, <s>, etc.).
"""

from __future__ import annotations

import html
import re
from pathlib import Path
from typing import Any


ATTR_RE = re.compile(r'([a-zA-Z0-9_:-]+)="([^"]*)"')
TARGET_ATTRS = (
    "id",
    "tipo_version",
    "id_ref",
    "id_refs",
    "dominio",
    "ambito",
    "subambito",
    "titulo_obra",
    "puntuacion",
)

IGNORED_EXACT_TAGS = {
    "</docx>",
    "</archive_file>",
    "<cuerpo>",
    "</cuerpo>",
    "<resumen>",
    "</resumen>",
    "<introduccion>",
    "</introduccion>",
    "<conclusiones>",
    "</conclusiones>",
    "<s>",
}

IGNORED_PREFIX_TAGS = (
    "<docx ",
    "<archive_file ",
)


def _parse_doc_attributes(tag_line: str) -> dict[str, str]:
    """Extrae los atributos relevantes de la etiqueta de apertura <doc ...>."""
    raw_attrs = dict(ATTR_RE.findall(tag_line))
    return {attr: html.unescape(raw_attrs.get(attr, "")).strip() for attr in TARGET_ATTRS}


def parse_vert_file(vert_path: Path | str) -> list[dict[str, Any]]:
    """
    Lee un archivo .vert y devuelve una lista de diccionarios, uno por <doc>,
    con sus metadatos y el texto limpio reconstruido en la clave 'text'.
    """
    path = Path(vert_path)
    if not path.exists():
        raise FileNotFoundError(f"No se encontró el archivo vertical: {path}")

    documents: list[dict[str, Any]] = []
    current_meta: dict[str, str] | None = None
    tokens_buf: list[str] = []
    glue_next = False

    with path.open("r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.rstrip("\r\n")
            stripped = line.strip()
            if not stripped:
                continue

            # Apertura estricta de <doc ...> (no confundir con <docx ...>)
            if stripped.startswith("<doc ") or stripped == "<doc>":
                current_meta = _parse_doc_attributes(stripped)
                tokens_buf = []
                glue_next = False
                continue

            if stripped == "</doc>":
                if current_meta is not None:
                    doc_record: dict[str, Any] = {
                        **current_meta,
                        "text": "".join(tokens_buf).strip(),
                    }
                    documents.append(doc_record)
                current_meta = None
                tokens_buf = []
                glue_next = False
                continue

            if current_meta is None:
                continue

            if stripped == "<g/>":
                glue_next = True
                continue

            if stripped == "</s>":
                glue_next = False
                continue

            if stripped in IGNORED_EXACT_TAGS or stripped.startswith(IGNORED_PREFIX_TAGS):
                continue

            # Cualquier otra etiqueta XML auxiliar (sin tabuladores) se ignora
            if "\t" not in line and stripped.startswith("<") and stripped.endswith(">"):
                continue

            # Línea de token: tomar únicamente col[0] (word) e ignorar FreeLing col[1:]
            parts = line.split("\t")
            word = html.unescape(parts[0].strip())
            if not word:
                continue

            if not tokens_buf or glue_next:
                tokens_buf.append(word)
            else:
                tokens_buf.append(" " + word)

            glue_next = False

    if current_meta is not None:
        raise ValueError(
            f"El archivo {path} terminó con un bloque <doc id='{current_meta.get('id', '')}'> sin cerrar (</doc>)."
        )

    return documents
