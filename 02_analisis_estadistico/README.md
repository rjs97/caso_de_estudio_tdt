# Fase 2 — Análisis estadístico y comparativa (R)

Script reproducible en R ([`analisis_estadistico.R`](analisis_estadistico.R)) para evaluar qué rasgos lingüísticos distinguen de forma estadísticamente significativa los textos generados por cada LLM frente a las reseñas humanas emparejadas, tanto para los datos extraídos con la **API de Sketch Engine** como con **`spaCy`**.

## Resultados disponibles (ya generados)

Los resultados completos se encuentran en [`resultados/`](resultados/) y pueden consultarse directamente sin necesidad de ejecutar el script:

| Método | Libro Excel (tablas, criterio doble, leyenda) | Datos largos (CSV) | Mapa de calor |
| :--- | :--- | :--- | :--- |
| **API Sketch Engine** | [`resultados/api_resultados_paso5.xlsx`](resultados/api_resultados_paso5.xlsx) | [`resultados/api_resultados_completos.csv`](resultados/api_resultados_completos.csv) | [`resultados/api_mapa_calor.png`](resultados/api_mapa_calor.png) |
| **`spaCy` (`es_core_news_lg`)** | [`resultados/spacy_resultados_paso5.xlsx`](resultados/spacy_resultados_paso5.xlsx) | [`resultados/spacy_resultados_completos.csv`](resultados/spacy_resultados_completos.csv) | [`resultados/spacy_mapa_calor.png`](resultados/spacy_mapa_calor.png) |
| **Comparativa conjunta** | — | — | [`resultados/mapa_calor_comparativo_API_vs_spaCy.png`](resultados/mapa_calor_comparativo_API_vs_spaCy.png) |

## Diseño estadístico implementado (`analisis_estadistico.R`)

- **Diseño pareado**: cada reseña humana se empareja con sus 4 contrapartidas (`claude-sonnet-5-5`, `DeepSeek-V4.1`, `gemini-4-Hydrogen`, `gpt-6`) mediante `id_ref` (28 pares por modelo; 120 contrastes individuales + 30 contrastes agrupados IA vs. humano).
- **Selección automática de prueba**: test de normalidad de Shapiro-Wilk sobre las diferencias pareadas (`p > 0,05` → *t* de Student pareada; `p ≤ 0,05` → Wilcoxon de rangos con signo).
- **Tamaño del efecto y corrección múltiple**: *d* de Cohen pareada y ajuste de Holm-Bonferroni por familias de 30 pruebas.
- **Control y criterio doble**: comprobación de diferencias de longitud (`total_palabras`) y clasificación de un rasgo como discriminativo general si el contraste agrupado es significativo (*p* Holm < 0,05) y al menos 3 de los 4 LLMs coinciden en la misma dirección.

## Requisitos para reproducir la ejecución
- R >= 4.1
- Paquetes `tidyverse` y `openxlsx`

## Uso
Abrir el proyecto en RStudio (o fijar el directorio de trabajo en `02_analisis_estadistico/`), colocar el CSV de extracción en la carpeta y ejecutar [`analisis_estadistico.R`](analisis_estadistico.R) con *Source* (`Ctrl+Shift+S`).

Antes de ejecutar, revisar la sección `1. CONFIGURACIÓN` del script. Puede ser necesario adaptar:
1. Ruta al archivo CSV (variable `ARCHIVO_CSV`), `CARPETA_SALIDA` y etiqueta `METODO` (`"API Sketch Engine"` o `"spaCy"`).
2. Nombres de las columnas del CSV. Por defecto se usan:
```r
# Nombres de las columnas del CSV de datos (adaptar si el CSV usa otros)
COL_DOCUMENTO    <- "documento"   # nombre del texto; en los humanos es la clave de emparejamiento
COL_ORIGEN       <- "origen"      # autor del texto: ORIGEN_HUMANO o uno de ORIGEN_LLM
COL_REF          <- "id_ref"      # solo en textos de LLM: nombre del texto humano de origen
COL_PRIMER_RASGO <- "TTR"                         # primera columna de rasgos
COL_ULTIMO_RASGO <- "proporcion_otra_puntuacion"  # última columna de rasgos
# (los rasgos deben ser columnas consecutivas)
```
3. Diccionario [`nombres_rasgos.csv`](nombres_rasgos.csv), que mapea los nombres técnicos de columna a etiquetas legibles para los gráficos y tablas Excel.
