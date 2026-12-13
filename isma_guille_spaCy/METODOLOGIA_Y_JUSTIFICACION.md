# Metodología y Justificación Lingüística y Técnica del Pipeline (Etapa 1: Fases 1–3)

Este documento recoge la justificación lingüística, arquitectónica y metodológica de la **primera etapa del estudio** (extracción automatizada de los 30 rasgos cuantitativos sobre el corpus de **reseñas cinematográficas de FilmAffinity** y sus contrapartidas generadas por LLMs), diseñada para garantizar la **reproducibilidad** y facilitar su incorporación directa a la memoria del caso de estudio.

Este es un documento, como su nombre indica, justificativo y ha de ser reformulado y adaptado para la memoria (sin pasarnos de las páginas previstas). En el readme se explica el pipeline usado para sacar los datos

---

## 1. Justificación del Doble Enfoque Metodológico

El estudio se ha abordado mediante un **doble enfoque automatizado en Python** —evitando el cálculo manual sistemático y reduciendo el posible error humano— con el fin de integrar los conocimientos de programación y PLN del Máster y someter a prueba una **hipótesis metodológica adicional de reproducibilidad y accesibilidad**:

> *¿Es `spaCy` (biblioteca de código abierto y completamente gratuita) igual de efectiva que Sketch Engine (herramienta bajo licencia) para extraer los rasgos morfosintácticos discriminativos de autoría robótica frente a humana, y comparten ambos enfoques resultados consistentes?*

De este modo, el equipo trabaja con dos vías paralelas:
1. **Enfoque 1 (Sketch Engine + API + Python):** Explota el etiquetador **FreeLing (esquema EAGLES)** integrado en Sketch Engine mediante su API y procesa las frecuencias en Python. **PARTE DE CARMEN Y RADHIKA. REVISAR SI FALTASE ALGO**
2. **Enfoque 2 (este pipeline — `spaCy` `es_core_news_lg` en local):** Procesa el mismo corpus en Python empleando exclusivamente la librería abierta `spaCy` (`https://spacy.io/`). En lugar de iterar sobre decenas de archivos XML sueltos, parte del corpus ya consolidado en un único archivo vertical (`data/caso_de_estudio_2.vert`), lo que mantiene textos y metadatos perfectamente alineados en una sola fuente reproducible.

---

## 2. Comparativa Técnica y de Rendimiento: `spaCy` (`es_core_news_lg`) vs. FreeLing (Sketch Engine)

### 2.1. Diferencia arquitectónica: Red neuronal vs. sistema híbrido clásico
* **`spaCy` (`es_core_news_lg` v3.8) — Arquitectura basada en redes neuronales:**
  Utiliza una red neuronal convolucional (**CNN**) implementada sobre `Thinc`, combinada con vectores de palabras estáticos de **300 dimensiones** (*word vectors*), un módulo **Morphologizer** y un **parser sintáctico de dependencias** basado en transiciones. Todos los componentes han sido entrenados conjuntamente de forma supervisada sobre el corpus **UD Spanish AnCora** bajo el estándar **Universal Dependencies (UD)**.
* **FreeLing (en Sketch Engine) — Arquitectura híbrida clásica no neuronal:**
  Combina diccionarios morfológicos de amplia cobertura con modelos probabilísticos clásicos (**HMM** —Modelos Ocultos de Márkov— y *relaxation labeling* que integran probabilidades estadísticas y restricciones lingüísticas escritas a mano) usando el etiquetario posicional **EAGLES**.

### 2.2. Métricas oficiales verificadas
| Dimensión / Métrica | **FreeLing** (en Sketch Engine) | **`spaCy` (`es_core_news_lg` v3.8)** |
| :--- | :--- | :--- |
| **Referencia / Fuente** | Carreras, Padró et al.; Padró & Stanilovsky (2012), TALP-UPC | Documentación oficial `spacy.io` (v3.8 sobre UD Spanish AnCora) |
| **Arquitectura** | Híbrida clásica no neuronal (diccionario + HMM / reglas) | Red neuronal CNN (`Thinc`) + *word vectors* 300d + parser neural |
| **Esquema (*tagset*)** | **EAGLES** (etiquetas posicionales granulares) | **Universal Dependencies (UPOS)** |
| **Precisión PoS (`POS_ACC`)** | **97–98 % (~98 %)** en español | **98 % (`0.98`)** |
| **Morfología (`MORPH_ACC`)** | Integrada en los códigos EAGLES | **98 % (`0.98`)** |
| **Segmentación de oraciones (`SENTS_F`)** | Basada en reglas y listas de abreviaturas | **99 % (`0.99`)** |
| **Dependencias sintácticas (`DEP_UAS` / `DEP_LAS`)** | **No disponible en Sketch Engine** *(su parser externo EsTxala es basado en reglas gramaticales)* | **Integrado de serie:** `DEP_UAS = 0.90` (**90 %**) / `DEP_LAS = 0.87` (**87 %**) |

### 2.3. Matiz clave para la defensa metodológica
En etiquetado puramente categorial (PoS), **FreeLing y `spaCy` están prácticamente empatados (~98 %)**. La ventaja decisiva de `spaCy` en este pipeline no reside en desacreditar a FreeLing, sino en tres pilares técnicos y científicos:
1. **Análisis sintáctico de dependencias integrado (`UAS 0.90 / LAS 0.87`):** Sketch Engine no ofrece dependencias sintácticas (`nsubj`, `obj`), imprescindibles para calcular el rasgo #20 (estructura canónica SVO).
2. **Homogeneidad interna de los 30 rasgos:** Utilizar un único analizador neuronal garantiza que el denominador `total_oraciones` (rasgo #19 y #20) y el resto de categorías morfosintácticas provengan exactamente de la misma tokenización y segmentación, evitando mezclar dos motores distintos.
3. **Reproducibilidad abierta:** Cualquier investigador puede replicar íntegramente la extracción sin depender de cuentas o licencias comerciales.

---

## 3. Tabla de Equivalencia de Etiquetas (*Tagsets*): Universal Dependencies (UPOS) vs. EAGLES

| Categoría lingüística | `spaCy` (**Universal Dependencies — UPOS**) | FreeLing (**EAGLES**) |
| :--- | :--- | :--- |
| **Adjetivo** | `ADJ` | `A.*` (`AQ` calificativo, `AO` ordinal) |
| **Adverbio** | `ADV` | `R.*` (`RG` general, `RN` negativo) |
| **Conjunción** | `CCONJ` (coordinante), `SCONJ` (subordinante) | `C.*` (`CC` coordinante, `CS` subordinante) |
| **Sustantivo** | `NOUN` (común), `PROPN` (propio) | `N.*` (`NC` común, `NP` propio) |
| **Preposición / Adposición** | `ADP` | `S.*` (`SP`) |
| **Pronombre** | `PRON` | `P.*` (`PP`, `PR`, `PD`, `PI`, `PX`, `PT`) |
| **Verbo** | `VERB` (principal), `AUX` (auxiliar) | `V.*` (`VM`, `VA`, `VS`) |
| **Determinante** | `DET` | `D.*` (`DA`, `DI`, `DD`, `DP`, etc.) |
| **Numeral** | `NUM` | `Z` |
| **Interjección** | `INTJ` | `I` |
| **Puntuación** | `PUNCT` (`t.is_punct`) | `F.*` (`Fc` coma, `Fe` comillas, `Fd` `:`, `Fs` `...`, `Fpa`/`Fpt` `( )`, `Fp` `.`, `Fx` `;`, `Fg`/`Fz`/etc.) |

---

## 4. Reconstrucción del Texto y Definición de los 30 Rasgos Lingüísticos

### 4.1. Lectura limpia de `data/caso_de_estudio_2.vert`
* Se extraen exclusivamente los metadatos estructurales de cada bloque `<doc id="..." tipo_version="..." id_ref="..." ...>` ... `</doc>` (distinguiendo estrictamente `<doc ...>` de la etiqueta envolvente `<docx ...>`).
* El texto se reconstruye usando únicamente la columna `0` (`word`), respetando la marca de pegado sin espacio `<g/>` y los cierres de oración `</s>`, e ignorando las columnas de FreeLing (`col[1:]`) y las etiquetas auxiliares (`<docx>`, `<cuerpo>`, `<resumen>`, etc.).

### 4.2. Mayúsculas originales para el análisis y normalización posterior a minúsculas (`lc`)
* **Análisis sobre el texto original:** `spaCy` (`es_core_news_lg`) procesa la reseña conservando las mayúsculas originales para no degradar el reconocimiento de nombres propios (`PROPN`, muy frecuentes en reseñas de cine con títulos de películas, directores y actores), la segmentación de oraciones ni las dependencias SVO.
* **Conteo en minúsculas (`lc`):** Una vez anotado el documento, las formas léxicas se normalizan a **`token.text.lower()` (`lc`, sin lematizar)** en el cálculo de `vocabulario_unico`, categorías únicas, hápax legómena y dís legómena, unificando variantes tipográficas de inicio de oración (p. ej., *Película* y *película*).

### 4.3. Denominadores base por documento (`sp_doc = nlp(texto)`)
* **`total_tokens`**: tokens con `not t.is_space`.
* **`total_palabras`**: tokens con `not t.is_space and not t.is_punct`.
* **`total_oraciones`**: `len(list(sp_doc.sents))`.
* **`vocabulario_unico`**: número de formas distintas `t.text.lower()` dentro de `total_palabras`.

### 4.4. Tabla completa de los 30 parámetros

#### Bloque A — Rasgos léxicos y morfosintácticos (1–19)
| # | Rasgo | Fórmula (Numerador / Denominador) | Regla exacta en `spaCy` (UD) |
| :-: | :--- | :--- | :--- |
| 1 | **Ratio Tipo de Token (TTR)** | `vocabulario_unico / total_palabras` | `len(set(t.text.lower())) / total_palabras` |
| 2 | **Densidad Léxica (LD)** | `palabras_lexicas_unicas / total_palabras` | `t.text.lower()` únicos con `t.pos_ in {"NOUN", "PROPN", "VERB", "AUX", "ADJ", "ADV"}` |
| 3 | **Proporción de adjetivos** | `total_adjetivos / total_palabras` | `t.pos_ == "ADJ"` |
| 4 | **Proporción de adjetivos únicos** | `adjetivos_unicos / total_palabras` | `t.text.lower()` únicos con `t.pos_ == "ADJ"` |
| 5 | **Proporción de adverbios** | `total_adverbios / total_palabras` | `t.pos_ == "ADV"` |
| 6 | **Proporción de adverbios únicos** | `adverbios_unicos / total_palabras` | `t.text.lower()` únicos con `t.pos_ == "ADV"` |
| 7 | **Proporción de conjunciones** | `total_conjunciones / total_palabras` | `t.pos_ in {"CCONJ", "SCONJ"}` |
| 8 | **Proporción de conjunciones únicas** | `conjunciones_unicas / total_palabras` | `t.text.lower()` únicos con `t.pos_ in {"CCONJ", "SCONJ"}` |
| 9 | **Proporción de sustantivos** | `total_sustantivos / total_palabras` | `t.pos_ in {"NOUN", "PROPN"}` |
| 10 | **Proporción de sustantivos únicos** | `sustantivos_unicos / total_palabras` | `t.text.lower()` únicos con `t.pos_ in {"NOUN", "PROPN"}` |
| 11 | **Proporción de preposiciones** | `total_preposiciones / total_palabras` | `t.pos_ == "ADP"` |
| 12 | **Proporción de preposiciones únicas** | `preposiciones_unicas / total_palabras` | `t.text.lower()` únicos con `t.pos_ == "ADP"` |
| 13 | **Proporción de pronombres** | `total_pronombres / total_palabras` | `t.pos_ == "PRON"` |
| 14 | **Proporción de pronombres únicos** | `pronombres_unicos / total_palabras` | `t.text.lower()` únicos con `t.pos_ == "PRON"` |
| 15 | **Proporción de verbos** | `total_verbos / total_palabras` | `t.pos_ in {"VERB", "AUX"}` |
| 16 | **Proporción de verbos únicos** | `verbos_unicos / total_palabras` | `t.text.lower()` únicos con `t.pos_ in {"VERB", "AUX"}` |
| 17 | **Densidad de hápax legómenon** | `palabras_freq_1 / vocabulario_unico` | Formas `t.text.lower()` con frecuencia exacta `1` en el documento |
| 18 | **Densidad de dís legómenon** | `palabras_freq_2 / vocabulario_unico` | Formas `t.text.lower()` con frecuencia exacta `2` en el documento |
| 19 | **Proporción de oraciones** | `total_oraciones / total_palabras` | `len(list(sp_doc.sents)) / total_palabras` |

#### Bloque B — Rasgo sintáctico (20)
| # | Rasgo | Fórmula | Regla exacta en `spaCy` (UD) |
| :-: | :--- | :--- | :--- |
| 20 | **Proporción de oraciones con estructura canónica SVO** | `oraciones_SVO / total_oraciones` | Una oración cuenta como SVO si contiene al menos un verbo (`pos_ in {"VERB", "AUX"}`) con un hijo sujeto (`dep_ in {"nsubj", "nsubj:pass"}`) a su izquierda (`subj.i < verb.i`) y un hijo objeto directo (`dep_ == "obj"`) a su derecha (`verb.i < obj.i`). |

#### Bloque C — Rasgos ortográficos / puntuación (21–30, sobre `total_tokens`)
| # | Rasgo | Fórmula | Regla exacta en `spaCy` |
| :-: | :--- | :--- | :--- |
| 21 | **Proporción de símbolos ortográficos** | `total_puntuacion / total_tokens` | `t.is_punct` |
| 22 | **Proporción de comas** | `total_comas / total_tokens` | `t.text == ","` |
| 23 | **Proporción de comillas** | `total_comillas / total_tokens` | `t.text in {'"', "'", "«", "»", "“", "”", "‘", "’"}` |
| 24 | **Proporción de dos puntos** | `total_dos_puntos / total_tokens` | `t.text == ":"` |
| 25 | **Proporción de puntos suspensivos o `'etc.'`** | `total_ps_etc / total_tokens` | `t.text in {"...", "…"}` o `t.text.lower() in {"etc", "etc."}` |
| 26 | **Proporción de paréntesis de apertura** | `total_paren_ap / total_tokens` | `t.text == "("` |
| 27 | **Proporción de paréntesis de cierre** | `total_paren_ci / total_tokens` | `t.text == ")"` |
| 28 | **Proporción de puntos** | `total_puntos / total_tokens` | `t.text == "."` |
| 29 | **Proporción de punto y comas** | `total_punto_coma / total_tokens` | `t.text == ";"` |
| 30 | **Proporción de otra puntuación** | `total_otra_punt / total_tokens` | `t.is_punct` excluyendo los tokens específicos de #22–#24, #26–#29 y `{"...", "…"}` |

---

## 5. Justificación de los Controles de Calidad Automáticos

Antes de avanzar al análisis estadístico y compartir la matriz del **Anexo II**, el pipeline ejecuta tres controles automáticos bloqueantes (`src/verify_pipeline.py`) para garantizar la integridad empírica y la reproducibilidad del estudio:

1. **Control 1 — Integridad de parsing (`<doc>` y `tipo_version`):** verifica que todos los bloques `<doc>` del vertical se han leído sin confundirse con etiquetas envolventes (`<docx>`), que están presentes todas las clases esperadas (`humano` y los 4 LLMs) y que ningún documento quedó vacío.
2. **Control 2 — Consistencia matemática y rangos:** comprueba que no existen valores `NaN` ni infinitos (protegiendo frente a divisiones por cero), que las 30 proporciones se mantienen estrictamente dentro de `[0, 1]` y que la suma de las 9 subcategorías de puntuación (#22–#30) es coherente con el total ortográfico (#21).
3. **Control 3 — Validación de artefactos Excel:** reabre `outputs/anexo_II_rasgos_por_documento.xlsx` con `openpyxl` tras guardarlo en disco para confirmar que el archivo es legible, tiene exactamente `N + 1` filas y todas las columnas y encabezados esperados.

---

## 6. Pendiente de Fases 4–5: Diseño estadístico y generación de tablas comparativas

*(Sección reservada para documentar en la siguiente iteración el motor estadístico: pruebas de normalidad Shapiro-Wilk, contrastes pareados 1 a 1 humano vs. LLM, contraste independiente humano vs. `TEXTOS_ROBOTICOS`, tamaño del efecto Delta de Cohen, *p*-valor bruto y generación de las 5 tablas con mapa de calor).*
