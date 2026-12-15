# Tecnologías del Texto - Caso de estudio

Extracción y análisis estadístico de rasgos lingüísticos de textos de autoría humana y sus contrapartidas robóticas a partir de la [API de Sketch Engine](https://www.sketchengine.eu/apidoc/#/).

## Configuración y ejecución

Requiere Python >= 3.13 (o el entorno definido en `uv.lock` / `.python-version`) y las librerías `requests` y `python-dotenv`.

Añadir los parámetros para la configuración básica de la API en el archivo `config.env` (ignorado por Git):
```
# Nombre del corpus
SKE_CORPNAME=user/USUARIO/NOMBRE_CORPUS

# Se obtiene desde la web de Sketch Engine
# More options (arriba a la derecha) > My Account
SKE_API_KEY=PEGA_AQUI_TU_API_KEY

# URL base de la API
SKE_BASE_URL=https://api.sketchengine.eu
```

Para ejecutar la extracción desde esta carpeta:

```bash
python rasgos_documentos.py [ruta_env]
```

El script genera `resultados/api_rasgos_por_documento.csv` (con una fila por documento y los 30 rasgos calculados) y ejecuta comprobaciones automáticas de coherencia frente a `/search/corp_info`.

## Cálculo de los rasgos lingüísticos

Las consultas CQL se ejecutan a través del endpoint `/search/freqml`. Para las métricas basadas en palabras, el script recupera una sola vez las formas alfabéticas y las agrupa por documento, etiqueta gramatical y forma:

```text
CQL:       q[word="[[:alpha:]].*"]
Atributos: doc.id, tag, lc
```

La respuesta de `/search/freqml` incluye, para cada combinación agrupada, el campo `frq` que indica la frecuencia, es decir, cuántos aciertos de la consulta tienen esos mismos valores de `doc.id`, `tag` y `lc`. `lc` devuelve las formas únicas, donde mayúsculas y minúsculas no se distinguen (Aa == aa).

Para los recuentos totales (por ejemplo, el número de adjetivos) se usa directamente el valor de `frq`. Para los rasgos únicos (por ejemplo, el número de adjetivos únicos) se tiene en cuenta el atributo `lc`.


| Rasgo | Selección / criterio | Cálculo por documento |
|---|---|---|
| `total_tokens` | CQL `[]` | Suma las frecuencias de todos los tokens, incluida la puntuación. |
| `total_palabras` | CQL `[word="[[:alpha:]].*"]` | Suma las frecuencias de los tokens alfabéticos. |
| `vocabulario_unico` | Todas las etiquetas; formas `lc` | Cuenta formas `lc` distintas, deduplicadas entre etiquetas. |
| `densidad_hapax_legomenon` (hápax) | Formas `lc` cuya frecuencia total en el documento es 1 | Número de formas que aparecen una vez / `vocabulario_unico`. |
| `densidad_dis_legomenon` (dís legómenon) | Formas `lc` cuya frecuencia total en el documento es 2 | Número de formas que aparecen dos veces / `vocabulario_unico`. |
| `total_oraciones` | CQL `<s/>` | Cuenta estructuras de oración por documento. |
| `TTR (Ratio Tipo de Token)` | Todas las etiquetas; formas `lc` | `vocabulario_unico / total_palabras`. |
| `LD (Densidad Léxica)` | `tag` empieza por `N`, `V`, `A` o `R`; formas `lc` distintas | Formas léxicas únicas / `total_palabras`. |
| `proporcion_adjetivos` | `tag` empieza por `A` | Suma frecuencias / `total_palabras`. |
| `proporcion_adjetivos_unicos` | `tag` empieza por `A`; formas `lc` distintas | Formas únicas / `total_palabras`. |
| `proporcion_adverbios` | `tag` empieza por `R` | Suma frecuencias / `total_palabras`. |
| `proporcion_adverbios_unicos` | `tag` empieza por `R`; formas `lc` distintas | Formas únicas / `total_palabras`. |
| `proporcion_conjunciones` | `tag` empieza por `C` | Suma frecuencias / `total_palabras`. |
| `proporcion_conjunciones_unicas` | `tag` empieza por `C`; formas `lc` distintas | Formas únicas / `total_palabras`. |
| `proporcion_sustantivos` | `tag` empieza por `N` | Suma frecuencias / `total_palabras`. |
| `proporcion_sustantivos_unicos` | `tag` empieza por `N`; formas `lc` distintas | Formas únicas / `total_palabras`. |
| `proporcion_preposiciones` | `tag` empieza por `S` | Suma frecuencias / `total_palabras`. |
| `proporcion_preposiciones_unicas` | `tag` empieza por `S`; formas `lc` distintas | Formas únicas / `total_palabras`. |
| `proporcion_pronombres` | `tag` empieza por `P` | Suma frecuencias / `total_palabras`. |
| `proporcion_pronombres_unicos` | `tag` empieza por `P`; formas `lc` distintas | Formas únicas / `total_palabras`. |
| `proporcion_verbos` | `tag` empieza por `V` | Suma frecuencias / `total_palabras`. |
| `proporcion_verbos_unicos` | `tag` empieza por `V`; formas `lc` distintas | Formas únicas / `total_palabras`. |
| `proporcion_oraciones` | CQL `<s/>` y consulta de palabras alfabéticas | `total_oraciones / total_palabras` por documento. |
| `proporcion_oraciones_svo_canonicas` | CQL `<s/> containing (...)` (ver consulta después de la tabla) | Oraciones que coinciden con el patrón SVO / `total_oraciones` por documento. |
| `proporcion_simbolos_ortograficos` | CQL `[tag="F.*"]` | Frecuencia total de tokens de puntuación / `total_tokens`. |
| `proporcion_comas` | Token `,` | Frecuencia de comas / `total_tokens`. |
| `proporcion_comillas` | Tokens `"`, `'`, `«`, `»`, `“`, `”`, `‘`, `’`, `„`, `‟`, `‹`, `›` | Frecuencia de comillas / `total_tokens`. |
| `proporcion_dos_puntos` | Token `:` | Frecuencia de dos puntos / `total_tokens`. |
| `proporcion_puntos_suspensivos_etc` | Token `…` o `...`; tres tokens `.` seguidos; o `etc` seguido de `.` | Frecuencia de estas coincidencias / `total_tokens`. |
| `proporcion_parentesis_apertura` | Token `(` | Frecuencia de paréntesis de apertura / `total_tokens`. |
| `proporcion_parentesis_cierre` | Token `)` | Frecuencia de paréntesis de cierre / `total_tokens`. |
| `proporcion_puntos` | Token `.` | Frecuencia de puntos simples / `total_tokens`. |
| `proporcion_punto_y_coma` | Token `;` | Frecuencia de punto y coma / `total_tokens`. |
| `proporcion_otra_puntuacion` | Tokens con `tag` de puntuación (`F`), excluyendo los signos clasificados en las filas anteriores | Frecuencia de otros signos, como guiones, marcas de párrafo, `+` o `*`, / `total_tokens`. |

### Cálculo de oraciones SVO

Para identificar **oraciones SVO canónicas** se ejecuta esta consulta CQL a través del endpoint `/search/freqml`, que devuelve la frecuencia de coincidencias por documento:

```text
q<s/> containing (
  ( [tag="D.*"]? [tag="A.*"]* [tag="N.*"] | [tag="PP.*"] )
  [tag="R.*"]{0,2}
  [tag="V[MAS][ISM].*"]
  [tag="R.*"]{0,2}
  [tag="D.*"]? [tag="A.*"]* [tag="N.*"]
)
```

El patrón busca, dentro de una misma oración, lo siguiente:
- un sujeto nominal (determinante opcional, adjetivos opcionales y sustantivo)
- hasta dos adverbios
- un verbo
- hasta dos adverbios
- un objeto nominal 

### Otra información a tener en cuenta

Los códigos POS siguen el tagset FreeLing/EAGLES: adjetivo `A`, adverbio `R`, conjunción `C`, sustantivo `N`, preposición `S`, pronombre `P` y verbo `V`. `doc.id` identifica el documento. Los metadatos de origen e identificador de referencia se obtienen aparte con CQL `<doc/>` y los atributos `doc.id`, `doc.tipo_version` y `doc.id_ref`.

Los signos se filtran con `tag` de puntuación (`F`) y se agrupan por la forma `word`. El rasgo `proporcion_otra_puntuacion` suma los signos `F` que no pertenecen a las categorías específicas de la tabla. Los puntos suspensivos contemplan el carácter o token `…`/`...`, tres puntos separados y `etc.` (dos tokens: `etc` y `.`). Las comillas incluyen las variantes rectas y tipográficas listadas en la tabla. Las densidades de hápax y dís legómenon se calculan sobre la frecuencia total de cada forma `lc` en el documento, sumando sus frecuencias entre etiquetas gramaticales. Los ratios se guardan entre 0 y 1. Si el denominador es cero (total de tokens, total de palabras o vocabulario único, según el rasgo), el valor queda vacío y se muestra un aviso.

## Análisis estadístico de los resultados

A partir de los resultados obtenidos, es decir, de los valores de cada uno de los 30 rasgos lingüísticos para cada uno de los documentos del corpus, se realiza un análisis estadístico. El objetivo es verificar si la diferencia de valores en cada 
rasgo es estadísticamente significativa en los textos de cada LLM y los humanos.

Se recomienda consultar el [README específico](../../02_analisis_estadistico/README.md) y los resultados finales en [`02_analisis_estadistico/resultados/`](../../02_analisis_estadistico/resultados/).