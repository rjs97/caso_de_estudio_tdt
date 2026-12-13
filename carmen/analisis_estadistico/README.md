# Análisis estadístico de los resultado con R

## Requisitos
- R >= 4.1
- Paquetes `tidyverse` y `openxlsx`

## Uso
Abrir el proyecto de RStudio, colocar el CSV del paso 4 en la carpeta
del proyecto y ejecutar el script con Source (Ctrl+Shift+S).

Antes de ejecutar, revisar la sección `CONFIGURACIÓN`. Puede ser necesario cambiar 3 cosas:
1. Ruta al archivo CSV (variable `ARCHIVO_CSV`). El CSV debe ser el resultado del paso 4, con una fila por cada documento y tantas columnas como rasgos.
2. Nombres de las columnas del CSV. Por defecto se usan los siguientes:
```
# Nombres de las columnas del CSV de datos (adaptar si el CSV usa otros)
COL_DOCUMENTO    <- "documento"   # nombre del texto; en los humanos es la clave de emparejamiento
COL_ORIGEN       <- "origen"      # autor del texto: ORIGEN_HUMANO o uno de ORIGEN_LLM
COL_REF          <- "id_ref"      # solo en textos de LLM: nombre del texto humano de origen
COL_PRIMER_RASGO <- "TTR"                         # primera columna de rasgos
COL_ULTIMO_RASGO <- "proporcion_otra_puntuacion"  # última columna de rasgos
# (los rasgos deben ser columnas consecutivas)
```
3. Archivo `nombres_rasgos.csv`. Se utiliza para que en el mapa de calor y el excel aparezcan los nombres de los rasgos bien escritos (con tildes y sin _). Este archivo contiene un diccionario entre los nombres de las columnas del CSV y el nombre "bonito" para mostrar en los resultados. Cambiar si es necesario.