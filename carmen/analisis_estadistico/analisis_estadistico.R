# =====================================================================
# PASO 5 · Análisis estadístico pareado: cada LLM frente a los humanos
# Caso de estudio TT (30 rasgos lingüísticos, reseñas humanas vs LLM)
# =====================================================================
# Diseño:
#   - Una comparación por rasgo y LLM (30 rasgos x 4 LLM = 120 pruebas).
#   - Una comparación agrupada humano vs IA por rasgo (30 pruebas más):
#     para cada texto humano se promedia el rasgo de sus 4 contrapartidas
#     (solo textos humanos con los 4 LLM) y se compara con el valor humano.
#   - Datos pareados: cada texto humano con su contrapartida del LLM
#     (misma clave de emparejamiento, por defecto id_ref).
#   - Diferencia por pareja = valor LLM - valor humano.
#   - Se comprueba la normalidad de las diferencias (Shapiro-Wilk):
#       p > alfa  -> t de Student pareada
#       p <= alfa -> Wilcoxon de rangos con signo
#   - Tamaño del efecto: d de Cohen pareada (media de las diferencias /
#     DE de las diferencias).
#   - Corrección de Holm sobre los p-valores (familias de 30 pruebas).
#   - Criterio doble de rasgo discriminativo de la IA en general:
#     contraste agrupado significativo (p Holm < 0,05) Y misma dirección
#     que el agrupado en al menos 3 de los 4 LLM.
# =====================================================================

suppressPackageStartupMessages({
  library(tidyverse)
  library(openxlsx)
})

# ---------------------------------------------------------------------
# 1. CONFIGURACIÓN
# ---------------------------------------------------------------------
ARCHIVO_CSV    <- "api_rasgos_por_documento.csv"
CARPETA_SALIDA <- "resultados_paso5/api"
METODO <- "API Sketch Engine" # "spaCy" o "API Sketch Engine"

# Etiquetas EXACTAS de la columna "origen" del CSV
ORIGEN_HUMANO  <- "humano"
ORIGEN_LLM     <- c("claude-sonnet-5-5", "DeepSeek-V4.1", "gemini-4-Hydrogen", "gpt-6")

# Contraste agrupado humano vs IA: etiqueta con la que aparece en las tablas
ORIGEN_AGRUPADO    <- paste0("IA (media de ", length(ORIGEN_LLM), " LLM)")
ORIGENES_CONTRASTE <- c(ORIGEN_LLM, ORIGEN_AGRUPADO)

# Nombres de las columnas del CSV de datos (adaptar si el CSV usa otros)
COL_DOCUMENTO    <- "documento"   # nombre del texto; en los humanos es la clave de emparejamiento
COL_ORIGEN       <- "origen"      # autor del texto: ORIGEN_HUMANO o uno de ORIGEN_LLM
COL_REF          <- "id_ref"      # solo en textos de LLM: nombre del texto humano de origen
COL_PRIMER_RASGO <- "TTR"                         # primera columna de rasgos
COL_ULTIMO_RASGO <- "proporcion_otra_puntuacion"  # última columna de rasgos
# (los rasgos deben ser columnas consecutivas)

# CSV con los nombres legibles de los rasgos (dos columnas: "columna" y "nombre").
# Debe tener una fila por cada rasgo; ver nombres_rasgos.csv.
ARCHIVO_NOMBRES  <- "nombres_rasgos.csv"

ALFA_NORMALIDAD <- 0.05      # umbral del Shapiro-Wilk
HOLM_POR        <- "llm"     # "llm": familias de 30 pruebas (una por cada LLM y otra
#        para el contraste agrupado)
# "global": una sola familia con las 150 pruebas

# Variables de control: para comprobar si la
# longitud de los textos difiere entre humanos y LLM.
VARIABLES_CONTROL <- c("total_palabras")

# Criterio doble para considerar un rasgo discriminativo de la IA en general:
#   (1) contraste agrupado significativo (p Holm < 0,05), y
#   (2) misma dirección que el contraste agrupado en al menos este número de LLM
UMBRAL_DIRECCION <- 3

dir.create(CARPETA_SALIDA, showWarnings = FALSE)
stopifnot(UMBRAL_DIRECCION <= length(ORIGEN_LLM))

# ---------------------------------------------------------------------
# 2. LECTURA Y COMPROBACIONES
# ---------------------------------------------------------------------
leer_csv <- function(ruta) {
  # Separador: ";" o "," (se detecta en la cabecera). Decimal: siempre "."
  primera_linea <- readLines(ruta, n = 1, warn = FALSE)
  separador <- if (str_count(primera_linea, ";") > str_count(primera_linea, ",")) ";" else ","
  read_delim(ruta, delim = separador, locale = locale(decimal_mark = "."),
             show_col_types = FALSE)
}

datos <- leer_csv(ARCHIVO_CSV)

# Comprobación de que el CSV tiene las columnas configuradas
cols_necesarias <- c(COL_DOCUMENTO, COL_ORIGEN, COL_REF,
                     COL_PRIMER_RASGO, COL_ULTIMO_RASGO, VARIABLES_CONTROL)
cols_faltan <- setdiff(cols_necesarias, names(datos))
if (length(cols_faltan) > 0) {
  stop("El CSV no tiene estas columnas: ", paste(cols_faltan, collapse = ", "),
       "\nColumnas disponibles: ", paste(names(datos), collapse = ", "),
       "\nRevisa los nombres en la sección CONFIGURACIÓN.")
}

# A partir de aquí el script usa siempre los nombres internos
# documento / origen / id_ref
datos <- datos |>
  rename(documento = all_of(COL_DOCUMENTO),
         origen    = all_of(COL_ORIGEN),
         id_ref    = all_of(COL_REF))

# Los rasgos son las columnas consecutivas entre COL_PRIMER_RASGO y COL_ULTIMO_RASGO
pos_ini <- which(names(datos) == COL_PRIMER_RASGO)
pos_fin <- which(names(datos) == COL_ULTIMO_RASGO)
if (pos_ini > pos_fin) {
  stop("COL_PRIMER_RASGO aparece después de COL_ULTIMO_RASGO en el CSV.")
}
RASGOS <- names(datos)[pos_ini:pos_fin]
cat("Rasgos detectados:", length(RASGOS), "(de", COL_PRIMER_RASGO, "a",
    COL_ULTIMO_RASGO, ")\n")

# Nombres legibles para las tablas y las figuras, leídos de ARCHIVO_NOMBRES
# (columna = nombre en el CSV de datos; nombre = nombre que se muestra).
# Los nombres solo afectan a la presentación, no a los cálculos.
if (!file.exists(ARCHIVO_NOMBRES)) {
  stop("No se encuentra el archivo de nombres de rasgos: ", ARCHIVO_NOMBRES)
}
tabla_nombres <- leer_csv(ARCHIVO_NOMBRES)
if (!all(c("columna", "nombre") %in% names(tabla_nombres))) {
  stop(ARCHIVO_NOMBRES, " debe tener dos columnas llamadas 'columna' y 'nombre'.")
}
NOMBRES_RASGOS <- setNames(tabla_nombres$nombre, tabla_nombres$columna)

#sin_nombre <- setdiff(RASGOS, names(NOMBRES_RASGOS))
#if (length(sin_nombre) > 0) {
#  stop("Faltan nombres legibles en ", ARCHIVO_NOMBRES, " para: ",
#       paste(sin_nombre, collapse = ", "))
#}

# Devuelve el nombre legible de una columna (o el mismo texto si no hay equivalencia)
nombre_bonito <- function(x) {
  unname(ifelse(x %in% names(NOMBRES_RASGOS), NOMBRES_RASGOS[x], x))
}

no_numericas <- setdiff(c(RASGOS, VARIABLES_CONTROL),
                        names(select(datos, where(is.numeric))))
if (length(no_numericas) > 0) {
  stop("Columnas no numéricas (revisa separador decimal): ",
       paste(no_numericas, collapse = ", "))
}

faltan <- setdiff(c(ORIGEN_HUMANO, ORIGEN_LLM), unique(datos$origen))
if (length(faltan) > 0) {
  stop("Etiquetas no encontradas en 'origen': ", paste(faltan, collapse = ", "),
       "\nValores existentes: ", paste(unique(datos$origen), collapse = ", "))
}

# ---------------------------------------------------------------------
# 3. EMPAREJAMIENTO
# ---------------------------------------------------------------------
datos <- datos |>
  filter(origen %in% c(ORIGEN_HUMANO, ORIGEN_LLM)) |>
  mutate(clave = case_when(
    # Textos humanos: su propia clave es su nombre de documento.
    origen == ORIGEN_HUMANO ~ documento,
    # Textos LLM: id_ref contiene el nombre del texto humano correspondiente.
    TRUE                    ~ id_ref
  ))

if (anyNA(datos$clave)) {
  stop("Hay documentos sin clave de emparejamiento: ",
       paste(head(datos$documento[is.na(datos$clave)], 5), collapse = ", "),
       "\n(¿algún texto de un LLM tiene vacío el campo ", COL_REF, "?)")
}

duplicados <- datos |> count(clave, origen) |> filter(n > 1)
if (nrow(duplicados) > 0) {
  print(duplicados)
  stop("Hay claves repetidas dentro de un mismo origen: no se puede emparejar.")
}

claves_hum <- datos$clave[datos$origen == ORIGEN_HUMANO]
resumen_pares <- map_dfr(ORIGEN_LLM, function(m) {
  claves_m <- datos$clave[datos$origen == m]
  tibble(modelo        = m,
         n_humanos     = length(claves_hum),
         n_llm         = length(claves_m),
         n_pares       = length(intersect(claves_hum, claves_m)),
         humanos_sin_par = length(setdiff(claves_hum, claves_m)),
         llm_sin_par     = length(setdiff(claves_m, claves_hum)))
})

# Contraste agrupado: solo se usan los textos humanos que tienen contrapartida
# en los 4 LLM, para que cada media agrupada salga siempre de los mismos 4
# modelos y cada LLM pese lo mismo.
claves_completas <- Reduce(intersect,
                           c(list(claves_hum),
                             map(ORIGEN_LLM, ~ datos$clave[datos$origen == .x])))
if (length(claves_completas) < 3) {
  stop("Hay menos de 3 textos humanos con contrapartida en los ", length(ORIGEN_LLM), " LLM: ",
       "no se puede hacer el contraste agrupado.")
}
resumen_pares <- bind_rows(
  resumen_pares,
  tibble(modelo          = ORIGEN_AGRUPADO,
         n_humanos       = length(claves_hum),
         n_llm           = NA_integer_,
         n_pares         = length(claves_completas),
         humanos_sin_par = length(claves_hum) - length(claves_completas),
         llm_sin_par     = NA_integer_)
)

cat("\n--- Resumen del emparejamiento ---\n")
print(resumen_pares)
cat("(Los textos sin pareja se excluyen automáticamente de esa comparación.)\n")

largo <- datos |>
  select(clave, origen, all_of(c(RASGOS, VARIABLES_CONTROL))) |>
  pivot_longer(-c(clave, origen), names_to = "rasgo", values_to = "valor")

largo_hum <- largo |>
  filter(origen == ORIGEN_HUMANO) |>
  select(clave, rasgo, hum = valor)

# Valor agrupado de la IA: media de los 4 LLM para cada texto humano
largo_ia <- largo |>
  filter(origen %in% ORIGEN_LLM, clave %in% claves_completas) |>
  group_by(clave, rasgo) |>
  summarise(valor = mean(valor), .groups = "drop") |>
  mutate(origen = ORIGEN_AGRUPADO)

largo_todo <- bind_rows(largo, largo_ia)

# ---------------------------------------------------------------------
# 4. FUNCIÓN DE COMPARACIÓN PAREADA (un rasgo, un LLM)
# ---------------------------------------------------------------------
comparar_pareado <- function(hum, llm) {
  ok  <- complete.cases(hum, llm)
  hum <- hum[ok]
  llm <- llm[ok]
  dif <- llm - hum                      # diferencia por pareja: LLM - humano
  n   <- length(dif)
  
  out <- tibble(
    n_pares    = n,
    media_hum  = if (n > 0) mean(hum) else NA_real_,
    media_llm  = if (n > 0) mean(llm) else NA_real_,
    dif_medias = if (n > 0) mean(dif) else NA_real_,
    d_cohen    = NA_real_,
    p_shapiro  = NA_real_,
    prueba     = "No aplicable",
    estadistico = NA_real_,
    p_valor    = NA_real_
  )
  
  # Sin pares suficientes o sin variabilidad (p. ej. rasgo = 0 en todos
  # los textos): la prueba no se puede calcular -> "No aplicable".
  if (n < 3 || isTRUE(sd(dif) == 0)) return(out)
  
  out$d_cohen   <- mean(dif) / sd(dif)
  out$p_shapiro <- if (n <= 5000) shapiro.test(dif)$p.value else NA_real_
  
  if (!is.na(out$p_shapiro) && out$p_shapiro > ALFA_NORMALIDAD) {
    tt <- t.test(dif)                                   # t pareada
    out$prueba      <- "t pareada"
    out$estadistico <- unname(tt$statistic)
    out$p_valor     <- tt$p.value
  } else {
    ww <- suppressWarnings(wilcox.test(dif, exact = FALSE))  # Wilcoxon
    out$prueba      <- "Wilcoxon"
    out$estadistico <- unname(ww$statistic)
    out$p_valor     <- ww$p.value
  }
  out
}

# ---------------------------------------------------------------------
# 5. EJECUCIÓN: cada LLM y la IA agrupada frente a humanos, rasgo a rasgo
# ---------------------------------------------------------------------
resultados <- map_dfr(ORIGENES_CONTRASTE, function(modelo) {
  largo_todo |>
    filter(origen == modelo) |>
    select(clave, rasgo, llm = valor) |>
    inner_join(largo_hum, by = c("clave", "rasgo")) |>
    group_by(rasgo) |>
    group_modify(~ comparar_pareado(.x$hum, .x$llm)) |>
    ungroup() |>
    mutate(modelo = modelo)
})

# ---------------------------------------------------------------------
# 6. CORRECCIÓN DE HOLM, DIRECCIÓN, MARCA Y MAGNITUD DEL EFECTO
# ---------------------------------------------------------------------
ajustar <- function(df) {
  df |>
    mutate(grupo_holm = if (HOLM_POR == "llm") modelo else "global") |>
    group_by(grupo_holm) |>
    mutate(p_holm = p.adjust(p_valor, method = "holm")) |>
    ungroup() |>
    mutate(
      direccion = case_when(
        is.na(p_valor)  ~ "No aplicable",
        dif_medias > 0  ~ "Clase positiva ↑",
        dif_medias < 0  ~ "Clase negativa ↓",
        TRUE            ~ "Sin diferencia"
      ),
      marca = case_when(
        is.na(p_holm)  ~ "n.a.",
        p_holm < 0.001 ~ "+++",
        p_holm < 0.01  ~ "++",
        p_holm < 0.05  ~ "+",
        TRUE           ~ "ns"
      ),
      magnitud = case_when(
        is.na(d_cohen)     ~ NA_character_,
        abs(d_cohen) < 0.2 ~ "insignificante",
        abs(d_cohen) < 0.5 ~ "pequeño",
        abs(d_cohen) < 0.8 ~ "mediano",
        TRUE               ~ "grande"
      )
    ) |>
    arrange(match(modelo, ORIGENES_CONTRASTE), match(rasgo, c(RASGOS, VARIABLES_CONTROL)))
}

res_rasgos  <- resultados |> filter(rasgo %in% RASGOS)             |> ajustar()
res_control <- resultados |> filter(rasgo %in% VARIABLES_CONTROL)  |> ajustar()

cat("\n--- Resumen por LLM (rasgos significativos tras Holm) ---\n")
res_rasgos |>
  group_by(modelo) |>
  summarise(significativos   = sum(p_holm < 0.05, na.rm = TRUE),
            con_t_pareada    = sum(prueba == "t pareada"),
            con_wilcoxon     = sum(prueba == "Wilcoxon"),
            no_aplicables    = sum(prueba == "No aplicable"),
            .groups = "drop") |>
  print()

# ---------------------------------------------------------------------
# 7. TABLAS
# ---------------------------------------------------------------------
fmt_p <- function(p) {
  case_when(
    is.na(p)   ~ "n.a.",
    p < 0.001  ~ formatC(p, format = "e", digits = 2, decimal.mark = ","),
    TRUE       ~ formatC(p, format = "f", digits = 3, decimal.mark = ",")
  )
}

# 7a. Tabla de detalle (formato de la tabla 1 del guión), una por LLM
tabla_detalle <- function(df) {
  df |>
    transmute(
      Rasgo                              = nombre_bonito(rasgo),
      `Media humanos (clase negativa)`   = media_hum,
      `Media IA`                        = media_llm,
      `Diferencia de medias`             = dif_medias,
      `Dirección`                        = direccion,
      `Tamaño del efecto (d de Cohen)`   = d_cohen,
      `Magnitud del efecto`              = magnitud,
      `p-valor (bruto)`                  = p_valor,
      `p-valor (Holm)`                   = p_holm,
      Marca                              = marca,
      Prueba                             = prueba,
      `p Shapiro (diferencias)`          = p_shapiro,
      `n pares`                          = n_pares
    )
}

# 7b. Tabla principal: rasgos en filas, LLM en columnas, celda = p Holm + flecha
tabla_mapa <- res_rasgos |>
  mutate(flecha = case_when(direccion == "Clase positiva ↑" ~ "↑",
                            direccion == "Clase negativa ↓" ~ "↓",
                            TRUE ~ ""),
         celda  = str_trim(paste(fmt_p(p_holm), flecha))) |>
  select(rasgo, modelo, celda) |>
  pivot_wider(names_from = modelo, values_from = celda) |>
  select(rasgo, all_of(ORIGENES_CONTRASTE)) |>
  arrange(match(rasgo, RASGOS)) |>
  mutate(Rasgo = nombre_bonito(rasgo), .keep = "unused") |>
  relocate(Rasgo)

# 7c. Criterio doble: un rasgo se considera discriminativo de la IA en general
#     si (1) el contraste agrupado es significativo (p Holm < 0,05) y
#     (2) la dirección coincide con la del contraste agrupado en al menos
#     UMBRAL_DIRECCION de los 4 LLM.
res_llm <- res_rasgos |> filter(modelo %in% ORIGEN_LLM)
res_agr <- res_rasgos |> filter(modelo == ORIGEN_AGRUPADO)

direccion_por_llm <- res_llm |>
  mutate(flecha = case_when(is.na(p_valor) ~ "n.a.",
                            dif_medias > 0 ~ "↑",
                            dif_medias < 0 ~ "↓",
                            TRUE           ~ "=")) |>
  select(rasgo, modelo, flecha) |>
  pivot_wider(names_from = modelo, values_from = flecha)

coincidencias <- res_llm |>
  left_join(select(res_agr, rasgo, dif_agr = dif_medias), by = "rasgo") |>
  group_by(rasgo) |>
  summarise(
    n_misma_direccion = sum(!is.na(p_valor) &
                              sign(dif_medias) == sign(dif_agr) &
                              sign(dif_agr) != 0, na.rm = TRUE),
    n_signif_misma_direccion = sum(!is.na(p_holm) & p_holm < 0.05 &
                                     sign(dif_medias) == sign(dif_agr) &
                                     sign(dif_agr) != 0, na.rm = TRUE),
    .groups = "drop")

criterio_doble <- res_agr |>
  select(rasgo, dif_agr = dif_medias, direccion_agr = direccion,
         d_agr = d_cohen, p_holm_agr = p_holm, marca_agr = marca) |>
  left_join(direccion_por_llm, by = "rasgo") |>
  left_join(coincidencias,     by = "rasgo") |>
  mutate(
    agrupado_signif = !is.na(p_holm_agr) & p_holm_agr < 0.05,
    discriminativo  = agrupado_signif & n_misma_direccion >= UMBRAL_DIRECCION,
    valoracion = case_when(
      is.na(p_holm_agr) ~ "No aplicable",
      discriminativo    ~ paste0("Discriminativo (misma dirección en ",
                                 n_misma_direccion, "/", length(ORIGEN_LLM), " LLM)"),
      agrupado_signif   ~ paste0("Dudoso: significativo agrupado, pero misma dirección solo en ",
                                 n_misma_direccion, "/", length(ORIGEN_LLM), " LLM"),
      TRUE              ~ "No discriminativo (contraste agrupado no significativo)"
    )
  ) |>
  arrange(match(rasgo, RASGOS))

tabla_criterio <- criterio_doble |>
  transmute(
    Rasgo = nombre_bonito(rasgo),
    across(all_of(ORIGEN_LLM), .names = "Dirección {.col}"),
    `Dirección agrupada`        = direccion_agr,
    `d de Cohen agrupada`       = d_agr,
    `p-valor agrupado (Holm)`   = p_holm_agr,
    `Marca agrupada`            = marca_agr,
    `LLM con la misma dirección` =
      paste0(n_misma_direccion, "/", length(ORIGEN_LLM)),
    `LLM significativos con la misma dirección` =
      paste0(n_signif_misma_direccion, "/", length(ORIGEN_LLM)),
    `Rasgo discriminativo`      = if_else(discriminativo, "Sí", "No"),
    `Valoración`                = valoracion
  )

cat("\n--- Criterio doble ---\n")
cat("Rasgos discriminativos de la IA en general:",
    sum(criterio_doble$discriminativo), "de", length(RASGOS), "\n")

# ---------------------------------------------------------------------
# 8. EXPORTACIÓN: Excel con mapa de calor, CSV completo y figura
# ---------------------------------------------------------------------
color_celda <- function(direccion, marca) {
  if (is.na(marca) || marca == "n.a.") return("#FFFFFF")
  if (marca == "ns") return("#F2F2F2")
  paleta <- if (str_detect(direccion, "↑")) {
    c("+" = "#FDDBC7", "++" = "#F4A582", "+++" = "#D6604D")   # LLM > humano
  } else {
    c("+" = "#D1E5F0", "++" = "#92C5DE", "+++" = "#4393C3")   # humano > LLM
  }
  unname(paleta[marca])
}

wb <- createWorkbook()

# Hoja 1: mapa de calor
addWorksheet(wb, "Mapa_calor")
writeData(wb, "Mapa_calor", tabla_mapa)
for (j in seq_along(ORIGENES_CONTRASTE)) {
  for (i in seq_along(RASGOS)) {
    fila <- res_rasgos |> filter(rasgo == RASGOS[i], modelo == ORIGENES_CONTRASTE[j])
    addStyle(wb, "Mapa_calor",
             createStyle(fgFill = color_celda(fila$direccion, fila$marca),
                         halign = "center",
                         border = if (j == length(ORIGENES_CONTRASTE)) "left" else NULL,
                         borderStyle = "medium"),
             rows = i + 1, cols = j + 1)
  }
}
addStyle(wb, "Mapa_calor", createStyle(textDecoration = "bold"),
         rows = 1, cols = 1:(length(ORIGENES_CONTRASTE) + 1), gridExpand = TRUE)
setColWidths(wb, "Mapa_calor", cols = 1:(length(ORIGENES_CONTRASTE) + 1),
             widths = c(52, rep(22, length(ORIGENES_CONTRASTE))))

# Hojas de detalle: una por LLM
for (m in ORIGENES_CONTRASTE) {
  hoja <- substr(paste0("Detalle_", m), 1, 31)
  tab  <- tabla_detalle(filter(res_rasgos, modelo == m))
  addWorksheet(wb, hoja)
  writeData(wb, hoja, tab)
  addStyle(wb, hoja, createStyle(numFmt = "0.0000"),
           rows = 2:(nrow(tab) + 1), cols = c(2, 3, 4, 6), gridExpand = TRUE)
  addStyle(wb, hoja, createStyle(numFmt = "0.00E+00"),
           rows = 2:(nrow(tab) + 1), cols = c(8, 9, 12), gridExpand = TRUE)
  addStyle(wb, hoja, createStyle(textDecoration = "bold"),
           rows = 1, cols = 1:ncol(tab), gridExpand = TRUE)
  setColWidths(wb, hoja, cols = 1:ncol(tab), widths = "auto")
}

# Hoja del criterio doble (verde: discriminativo; amarillo: dudoso)
addWorksheet(wb, "Criterio_doble")
writeData(wb, "Criterio_doble", tabla_criterio)
for (i in seq_len(nrow(criterio_doble))) {
  relleno <- if (criterio_doble$discriminativo[i]) {
    "#C6E0B4"
  } else if (criterio_doble$agrupado_signif[i]) {
    "#FFE699"
  } else {
    "#FFFFFF"
  }
  addStyle(wb, "Criterio_doble", createStyle(fgFill = relleno),
           rows = i + 1, cols = 1:ncol(tabla_criterio), gridExpand = TRUE)
}
addStyle(wb, "Criterio_doble", createStyle(numFmt = "0.00E+00"),
         rows = 2:(nrow(tabla_criterio) + 1),
         cols = which(names(tabla_criterio) == "p-valor agrupado (Holm)"),
         gridExpand = TRUE, stack = TRUE)
addStyle(wb, "Criterio_doble", createStyle(textDecoration = "bold"),
         rows = 1, cols = 1:ncol(tabla_criterio), gridExpand = TRUE)
setColWidths(wb, "Criterio_doble", cols = 1:ncol(tabla_criterio), widths = "auto")

# Hoja de control de longitud
addWorksheet(wb, "Control_longitud")
writeData(wb, "Control_longitud",
          res_control |>
            mutate(variable = nombre_bonito(rasgo)) |>
            select(modelo, variable, everything(), -rasgo, -grupo_holm))

# Hoja de emparejamiento
addWorksheet(wb, "Emparejamiento")
writeData(wb, "Emparejamiento", resumen_pares)

# Hoja de leyenda
addWorksheet(wb, "Leyenda")
writeData(wb, "Leyenda", tibble(
  Elemento = c("Diferencia", "↑ / Clase positiva", "↓ / Clase negativa",
               "+++ / ++ / + / ns", "Prueba", "Tamaño del efecto",
               "Corrección", "Color", "IA agrupada", "Criterio doble"),
  Descripción = c(
    "Valor del LLM menos valor humano, calculado por pareja de textos.",
    "El LLM usa más el rasgo que los humanos.",
    "Los humanos usan más el rasgo que el LLM.",
    "p Holm < 0,001 / < 0,01 / < 0,05 / no significativo.",
    paste0("t pareada si las diferencias son normales (Shapiro p > ",
           ALFA_NORMALIDAD, "); si no, Wilcoxon de rangos con signo."),
    "d de Cohen pareada: media de las diferencias / DE de las diferencias (0,2 pequeño, 0,5 mediano, 0,8 grande).",
    paste0("Holm aplicado ", if (HOLM_POR == "llm") paste0("dentro de cada LLM y del contraste agrupado (", length(RASGOS), " pruebas cada uno)") else paste0("a las ", length(RASGOS) * length(ORIGENES_CONTRASTE), " pruebas"), "."),
    "Rojo: LLM > humano. Azul: humano > LLM. Más intenso = más significativo. Gris: ns.",
    paste0("Para cada texto humano se promedia el rasgo de sus ", length(ORIGEN_LLM), " contrapartidas (solo textos humanos con los ", length(ORIGEN_LLM), " LLM) y se compara con el valor humano."),
    paste0("Rasgo discriminativo de la IA en general: contraste agrupado significativo (p Holm < 0,05) y misma dirección que el agrupado en al menos ",
           UMBRAL_DIRECCION, " de los ", length(ORIGEN_LLM), " LLM.")
  )
))

saveWorkbook(wb, file.path(CARPETA_SALIDA, "resultados_paso5.xlsx"), overwrite = TRUE)

# CSV con todos los resultados (formato largo, para el paso 6 o para revisar)
write_csv(res_rasgos |> mutate(rasgo_nombre = nombre_bonito(rasgo), .after = rasgo),
          file.path(CARPETA_SALIDA, "resultados_completos.csv"))

write_csv(criterio_doble |> mutate(rasgo_nombre = nombre_bonito(rasgo), .after = rasgo),
          file.path(CARPETA_SALIDA, "criterio_doble.csv"))

# Figura del mapa de calor
g <- res_rasgos |>
  mutate(valor  = sign(dif_medias) * -log10(pmax(p_holm, 1e-300)),
         rasgo  = factor(nombre_bonito(rasgo), levels = rev(nombre_bonito(RASGOS))),
         modelo = factor(modelo, levels = ORIGENES_CONTRASTE)) |>
  ggplot(aes(modelo, rasgo, fill = valor)) +
  geom_tile(color = "white") +
  geom_text(aes(label = marca), size = 3) +
  geom_vline(xintercept = length(ORIGEN_LLM) + 0.5, linewidth = 0.8) +
  scale_fill_gradient2(low = "#2166AC", mid = "#F7F7F7", high = "#B2182B",
                       midpoint = 0, na.value = "grey90",
                       name = "± -log10(p Holm)\nrojo: LLM > humano\nazul: humano > LLM") +
  labs(x = NULL, y = NULL,
       title = "Rasgos lingüísticos: cada LLM y la IA agrupada frente a los textos humanos",
       subtitle = sprintf("Método de extracción de rasgos: %s", METODO)) +
  theme_minimal(base_size = 11)
ggsave(file.path(CARPETA_SALIDA, "mapa_calor.png"), g,
       width = 11, height = 9, dpi = 300)

# Reproducibilidad: versiones de R y paquetes
writeLines(capture.output(sessionInfo()),
           file.path(CARPETA_SALIDA, "sessionInfo.txt"))

cat("\nListo. Resultados en la carpeta:", CARPETA_SALIDA, "\n")