# Pipeline de Extracción Lingüística con `spaCy` — Etapa 1 (Fases 1 a 3)

Pipeline modular en Python para extraer los **30 rasgos lingüísticos** del caso de estudio sobre `data/caso_de_estudio_2.vert` utilizando exclusivamente **`spaCy` (`es_core_news_lg`)**, y generar la matriz del **Anexo II** (`anexo_II_rasgos_por_documento.xlsx` y `.csv`) con controles automáticos de integridad.

> **Estado actual:** Implementadas y verificadas las **Fases 1, 2 y 3** (entorno, parser `.vert`, extracción con `spaCy` en `lc` y exportación del Anexo II).  
> Las **Fases 4 y 5** (motor estadístico y generación de las 5 tablas comparativas con mapa de calor) se añadirán en una segunda iteración sobre esta misma base.

---

## 1. Estructura del Proyecto

```text
segunda_prueba_con_guille/
├── .venv/                                  # Entorno virtual Python aislado
├── config/
│   └── config.yaml                         # Parámetros configurables del estudio
├── data/
│   └── caso_de_estudio_2.vert              # Corpus vertical exportado de Sketch Engine
├── src/
│   ├── __init__.py
│   ├── parse_vert.py                       # Fase 2: Lectura de <doc> y reconstrucción limpia
│   ├── extract_spacy_features.py           # Fase 3: Cálculo de los 30 rasgos con spaCy (lc)
│   ├── export_anexo.py                     # Exportación formateada del Anexo II (.xlsx y .csv)
│   └── verify_pipeline.py                  # Controles automáticos de calidad (Fases 2-3)
├── outputs/
│   ├── anexo_II_rasgos_por_documento.xlsx  # Matriz documento × 30 rasgos (Anexo II)
│   ├── anexo_II_rasgos_por_documento.csv   # Misma matriz en CSV (separador ';', UTF-8 BOM)
│   └── logs/
│       └── ejecucion_extraccion.log        # Log de auditoría y controles de calidad
├── main.py                                 # Orquestador CLI (Fases 2-3 + verificación)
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

*(En este proyecto `.venv` ya incluye las dependencias y el modelo `es_core_news_lg`).*

---

## 3. Configuración (`config/config.yaml`)

* `input_vert`: ruta relativa al archivo `.vert` (`data/caso_de_estudio_2.vert`).
* `spacy_model`: modelo de `spaCy` (`es_core_news_lg`).
* `lowercase_tokens`: `true` para normalizar formas únicas, hápax y dís legómena a minúsculas (`lc`).
* `negative_class`, `llm_classes`, `aggregate_class_name`: etiquetas de `tipo_version` preparadas para las Fases 4–5.
* `outputs_dir`: carpeta de salida (`outputs`).

---

## 4. Ejecución

Desde la raíz de `segunda_prueba_con_guille`:

```powershell
.\.venv\Scripts\python.exe main.py
```

---

## 5. Salidas Actuales (Etapa 1)

* `outputs/anexo_II_rasgos_por_documento.xlsx` y `.csv`: tabla por documento (`id`, `tipo_version`, `id_ref`, metadatos de FilmAffinity, denominadores base y los 30 rasgos lingüísticos).
* `outputs/logs/ejecucion_extraccion.log`: trazabilidad completa del parseo y de los 3 controles automáticos de calidad.

*(Pendiente de ampliar este README cuando se incorporen las Fases 4 y 5).*
