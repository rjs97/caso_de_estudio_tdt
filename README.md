<<<<<<< Updated upstream
# Caso de estudio para Tecnologías del Texto
Scripts + datos utilizados a lo largo del proyecto
=======
# Caso de estudio — Grupo 4 — Tecnologías del Texto 
>>>>>>> Stashed changes

Repositorio de código, datos y resultados del trabajo en grupo sobre **detección de rasgos lingüísticos diferenciadores entre reseñas humanas de FilmAffinity y textos generados por modelos de lenguaje (LLMs)**.

El corpus completo reúne **140 documentos** (28 reseñas humanas y 112 contrapartidas emparejadas generadas por 4 LLMs: `claude-sonnet-5-5`, `DeepSeek-V4.1`, `gemini-4-Hydrogen` y `gpt-6`) evaluados sobre **30 rasgos lingüísticos** (léxicos, morfosintácticos, sintácticos y ortográficos).

## Miembros del grupo

- Ismael Cross Moreno
- Deedee Macedo Ruiz
- Guillermo Puebla Suárez
- Carmen Fernández González
- Radhika Jaya Subrahmanyan
- Sofiya Omelchenko

## Trabajo técnico y metodológico recogido en este repositorio

> 1. **Doble pipeline independiente de extracción de rasgos:** además de la extracción sobre el corpus de **Sketch Engine** (vía API con etiquetado FreeLing/EAGLES), se implementó desde cero una **segunda vía paralela en código abierto con `spaCy` (`es_core_news_lg`)**, incluyendo reconstrucción limpia del archivo vertical `.vert` y análisis sintáctico de dependencias (`nsubj`, `obj`) para el cálculo de oraciones SVO canónicas.
> 4. **Pipeline estadístico completo y reproducible en R ([`02_analisis_estadistico/`](02_analisis_estadistico/README.md)):** ejecuta **150 contrastes pareados** (30 rasgos × 4 LLMs + contraste agrupado IA vs. humano), selecciona automáticamente *t* de Student pareada o Wilcoxon según normalidad (Shapiro-Wilk), calcula *d* de Cohen pareada, aplica corrección múltiple de Holm, realiza control de longitud textual, evalúa el **criterio doble de rasgo discriminativo** y genera automáticamente las tablas Excel y mapas de calor comparativos (`API` vs. `spaCy`).
> 3. **Controles automáticos de integridad y trazabilidad:**
>    - El extractor vía API contrasta los recuentos por documento frente a los totales globales del corpus.
>    - El pipeline con `spaCy` incorpora **3 controles automáticos bloqueantes** (`verify_pipeline.py`) y un registro de auditoría ([`ejecucion_extraccion.log`](01_extraccion_rasgos/spacy_local/outputs/logs/ejecucion_extraccion.log)).

---

## Flujo general del proyecto

```mermaid
flowchart LR
    A["Corpus Sketch Engine<br/>(FreeLing / EAGLES)"] --> B1["Fase 1A · API Sketch Engine (final)<br/>01_extraccion_rasgos/sketch_engine_api"]
    C["Corpus vertical (.vert)"] --> B2["Fase 1 · Pipeline spaCy local<br/>01_extraccion_rasgos/spacy_local"]
    B1 --> D["Fase 2 · Análisis estadístico (R)<br/>02_analisis_estadistico"]
    B2 --> D
    D --> E["Resultados finales<br/>Excel, CSVs y mapas de calor<br/>(API vs. spaCy)"]
```

---

## Estructura del repositorio

| Fase / Carpeta | Qué contiene | Documentación específica |
| :--- | :--- | :--- |
| **[`01_extraccion_rasgos/`](01_extraccion_rasgos/README.md)** | Visión comparativa de las dos vías de extracción de los 30 rasgos lingüísticos. | [README Fase 1](01_extraccion_rasgos/README.md) |
| ├── [`sketch_engine_api/`](01_extraccion_rasgos/sketch_engine_api/README.md) | **Código final usado con la API de Sketch Engine** (`rasgos_documentos.py` mediante `/search/freqml`). | [README API final](01_extraccion_rasgos/sketch_engine_api/README.md) |
| ├── [`sketch_engine_api_exploratorio/`](01_extraccion_rasgos/sketch_engine_api_exploratorio/README.md) | **Código exploratorio** (`test.ipynb`, `medidas.py`). | [README API exploratorio](01_extraccion_rasgos/sketch_engine_api_exploratorio/README.md) |
| └── [`spacy_local/`](01_extraccion_rasgos/spacy_local/README.md) | **Pipeline modular con `spaCy` (`es_core_news_lg`)** y corpus `.vert`. | [README `spaCy`](01_extraccion_rasgos/spacy_local/README.md) · [Metodología y justificación](01_extraccion_rasgos/spacy_local/METODOLOGIA_Y_JUSTIFICACION.md) |
| **[`02_analisis_estadistico/`](02_analisis_estadistico/README.md)** | **Script en R (`analisis_estadistico.R`)** y **todos los resultados finales** (tablas y gráficos). | [README Fase 2](02_analisis_estadistico/README.md) |

---

## Acceso directo a entregables y resultados principales

- **Comparativa visual API Sketch Engine vs. `spaCy`**: [`mapa_calor_comparativo_API_vs_spaCy.png`](02_analisis_estadistico/resultados/mapa_calor_comparativo_API_vs_spaCy.png)
- **Resultados estadísticos (API Sketch Engine)**: [`api_resultados_paso5.xlsx`](02_analisis_estadistico/resultados/api_resultados_paso5.xlsx) · [`api_mapa_calor.png`](02_analisis_estadistico/resultados/api_mapa_calor.png) · [`api_resultados_completos.csv`](02_analisis_estadistico/resultados/api_resultados_completos.csv)
- **Resultados estadísticos (`spaCy`)**: [`spacy_resultados_paso5.xlsx`](02_analisis_estadistico/resultados/spacy_resultados_paso5.xlsx) · [`spacy_mapa_calor.png`](02_analisis_estadistico/resultados/spacy_mapa_calor.png) · [`spacy_resultados_completos.csv`](02_analisis_estadistico/resultados/spacy_resultados_completos.csv)

---
