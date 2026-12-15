# Pipeline de Extracción Lingüística con `spaCy` (Fase 1 — Vía alternativa en abierto)

Pipeline modular en Python para extraer los **30 rasgos lingüísticos** del caso de estudio sobre [`data/caso_de_estudio_2.vert`](data/caso_de_estudio_2.vert) utilizando exclusivamente **`spaCy` (`es_core_news_lg`)**, y generar la matriz del **Anexo II** ([`outputs/anexo_II_rasgos_por_documento.xlsx`](outputs/anexo_II_rasgos_por_documento.xlsx) y [`.csv`](outputs/anexo_II_rasgos_por_documento.csv)) con controles automáticos de integridad.

Para la fundamentación teórica, comparativa de *tagsets* (Universal Dependencies vs. EAGLES/FreeLing) y definición formal de los 30 rasgos, véase [`METODOLOGIA_Y_JUSTIFICACION.md`](METODOLOGIA_Y_JUSTIFICACION.md).

---

## 1. Estructura del Proyecto

```text
spacy_local/
├── config/
│   └── config.yaml                         # Parámetros configurables del estudio
├── data/
│   └── caso_de_estudio_2.vert              # Corpus vertical exportado de Sketch Engine (140 docs)
├── src/
│   ├── __init__.py
│   ├── parse_vert.py                       # Lectura de <doc> y reconstrucción limpia del texto
│   ├── extract_spacy_features.py           # Cálculo de los 30 rasgos con spaCy (lc + dependencias SVO)
│   ├── export_anexo.py                     # Exportación formateada del Anexo II (.xlsx y .csv)
│   └── verify_pipeline.py                  # Controles automáticos de calidad e integridad
├── outputs/
│   ├── anexo_II_rasgos_por_documento.xlsx  # Matriz documento × 30 rasgos (Anexo II)
│   ├── anexo_II_rasgos_por_documento.csv   # Misma matriz en CSV (separador ';', UTF-8 BOM)
│   └── logs/
│       └── ejecucion_extraccion.log        # Log de auditoría y controles de calidad
├── main.py                                 # Orquestador CLI + verificación
├── requirements.txt
├── README.md
└── METODOLOGIA_Y_JUSTIFICACION.md          # Justificación lingüística, técnica y controles
```

---

## 2. Instalación (si se despliega en otro equipo)

```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe -m spacy download es_core_news_lg
```

---

## 3. Configuración (`config/config.yaml`)

* `input_vert`: ruta relativa al archivo `.vert` (`data/caso_de_estudio_2.vert`).
* `spacy_model`: modelo de `spaCy` (`es_core_news_lg`).
* `lowercase_tokens`: `true` para normalizar formas únicas, hápax y dís legómena a minúsculas (`lc`).
* `negative_class`, `llm_classes`, `aggregate_class_name`: etiquetas de `tipo_version` (`humano` frente a los 4 LLMs).
* `outputs_dir`: carpeta de salida (`outputs`).

---

## 4. Ejecución

Desde la raíz de `spacy_local`:

```powershell
.\.venv\Scripts\python.exe main.py
```

---

## 5. Controles automáticos de calidad (`src/verify_pipeline.py`)

En cada ejecución el pipeline valida automáticamente tres niveles antes de dar por válida la matriz:

1. **Integridad del parseo**: confirma los 140 `<doc>` esperados (28 por cada clase: `humano` y los 4 LLMs) sin confundir etiquetas envolventes `<docx>`.
2. **Consistencia matemática**: verifica ausencia de `NaN`/`inf`, proporciones acotadas en `[0, 1]` y coherencia entre la suma de subcategorías de puntuación y el total ortográfico.
3. **Validación de artefactos**: reabre el `.xlsx` generado con `openpyxl` para verificar dimensiones (`141 × 42`) y encabezados exactos.

---

## 6. Salidas generadas y siguiente fase

* [`outputs/anexo_II_rasgos_por_documento.xlsx`](outputs/anexo_II_rasgos_por_documento.xlsx) y [`.csv`](outputs/anexo_II_rasgos_por_documento.csv): tabla por documento (`id`, `tipo_version`, `id_ref`, metadatos de FilmAffinity, denominadores base y los 30 rasgos lingüísticos).
* [`outputs/logs/ejecucion_extraccion.log`](outputs/logs/ejecucion_extraccion.log): trazabilidad completa del parseo y de los 3 controles automáticos de calidad.

El análisis estadístico posterior sobre esta matriz (y su comparación frente a la extracción con la API de Sketch Engine) se encuentra en [**Fase 2 — Análisis estadístico**](../../02_analisis_estadistico/README.md).
