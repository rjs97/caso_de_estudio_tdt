"""
Orquestador CLI — Etapa 1 (Fases 1 a 3):
Parseo del archivo vertical, extracción de los 30 rasgos con spaCy (es_core_news_lg)
y exportación verificada del Anexo II (.xlsx y .csv).
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
import sys

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.export_anexo import export_anexo_ii
from src.extract_spacy_features import extract_all_features
from src.parse_vert import parse_vert_file
from src.verify_pipeline import verify_anexo_excel, verify_features_df, verify_parsed_docs


def setup_logger(log_path: Path) -> logging.Logger:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("spacy_pipeline_etapa1")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S")

    fh = logging.FileHandler(log_path, mode="w", encoding="utf-8")
    fh.setFormatter(fmt)
    logger.addHandler(fh)

    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    logger.addHandler(sh)
    return logger


def load_config(config_path: Path) -> dict:
    with config_path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def run_pipeline(config_path: Path) -> int:
    config = load_config(config_path)
    outputs_dir = (PROJECT_ROOT / config["outputs_dir"]).resolve()
    log_path = outputs_dir / "logs" / "ejecucion_extraccion.log"
    logger = setup_logger(log_path)

    vert_path = (PROJECT_ROOT / config["input_vert"]).resolve()
    spacy_model = config["spacy_model"]
    lowercase_tokens = bool(config.get("lowercase_tokens", True))

    logger.info("=== INICIO ETAPA 1 (modelo spaCy: %s | lowercase_tokens: %s) ===", spacy_model, lowercase_tokens)
    logger.info("Archivo vertical de entrada: %s", vert_path)

    # Fase 2: Parseo del archivo .vert
    docs = parse_vert_file(vert_path)
    verify_parsed_docs(docs, config, logger)

    # Fase 3: Extracción de los 30 rasgos con spaCy y exportación del Anexo II
    df_features = extract_all_features(docs, model_name=spacy_model, lowercase_tokens=lowercase_tokens)
    verify_features_df(df_features, len(docs), logger)

    anexo_ii_xlsx, anexo_ii_csv = export_anexo_ii(df_features, outputs_dir)
    verify_anexo_excel(anexo_ii_xlsx, df_features, logger)

    logger.info("=== ETAPA 1 COMPLETADA CON ÉXITO ===")
    logger.info("Anexo II Excel : %s", anexo_ii_xlsx)
    logger.info("Anexo II CSV   : %s", anexo_ii_csv)
    logger.info("Log auditoría  : %s", log_path)
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ejecuta la Etapa 1 (Fases 1-3) del pipeline con spaCy.")
    parser.add_argument(
        "--config",
        type=Path,
        default=PROJECT_ROOT / "config" / "config.yaml",
        help="Ruta al archivo config.yaml.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    sys.exit(run_pipeline(args.config))
