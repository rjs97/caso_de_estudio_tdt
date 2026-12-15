# Fase 1 — Extracción de rasgos lingüísticos

En esta fase se extraen **30 rasgos lingüísticos** (léxicos, morfosintácticos, sintácticos y ortográficos) para cada uno de los **140 documentos** del corpus de estudio (28 reseñas humanas de FilmAffinity y 112 contrapartidas generadas por 4 LLMs: `claude-sonnet-5-5`, `DeepSeek-V4.1`, `gemini-4-Hydrogen` y `gpt-6`).

Con el fin de **comparar la herramienta comercial usada en la asignatura frente a una alternativa abierta en local**, la extracción se realizó por **dos vías paralelas e independientes**:

| Enfoque | Directorio | Estado | Tecnología / Etiquetador | Descripción |
| :--- | :--- | :--- | :--- | :--- |
| **Vía 1A · API Sketch Engine (final)** | [`sketch_engine_api/`](sketch_engine_api/README.md) | **Versión final utilizada** | API Sketch Engine (`/search/freqml`, FreeLing / EAGLES) | Script optimizado en Python (`rasgos_documentos.py`) que extrae los 30 rasgos por lotes minimizando peticiones a la API y valida los totales contra `/search/corp_info`. |
| **Vía 1B · API Sketch Engine (exploratorio)** | [`sketch_engine_api_exploratorio/`](sketch_engine_api_exploratorio/README.md) | **Histórico / no usado en resultados finales** | API Sketch Engine (`/freqml`, `/attr_vals`, `/corp_info`) | Notebook (`test.ipynb`) y primer prototipo (`medidas.py`) con pausas por *rate limit*; se conserva como constancia del proceso de exploración previo a la solución final por lotes. |
| **Vía 2 · `spaCy` en local** | [`spacy_local/`](spacy_local/README.md) | **Versión final alternativa** | Python + `spaCy` (`es_core_news_lg`, Universal Dependencies) | Pipeline modular que reconstruye los textos desde `data/caso_de_estudio_2.vert`, calcula los 30 rasgos (con análisis sintáctico de dependencias para SVO), aplica 3 controles automáticos de calidad y exporta la matriz del Anexo II (`.xlsx` y `.csv`). |

## Continuación del flujo

Las tablas por documento generadas por ambas vías (`sketch_engine_api/` y `spacy_local/`) alimentan la [**Fase 2 — Análisis estadístico**](../02_analisis_estadistico/README.md), donde se contrastan ambos métodos de extracción.
