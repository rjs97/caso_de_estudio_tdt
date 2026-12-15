"""
Cálculo de rasgos lingüísticos POR DOCUMENTO con la API de Sketch Engine.

Rasgos calculados para cada documento (doc.id):
  - total_tokens        tokens del documento (incluye puntuación)
  - total_palabras      tokens que cuentan como palabra (solo_alfabeticos)
  - vocabulario_unico   formas distintas (en minúsculas, atributo `lc`) entre las palabras
  - TTR                 vocabulario único / total de palabras
  - LD                  palabras léxicas únicas / total de palabras
  - proporción de cada categoría gramatical (adjetivos, adverbios, conjunciones, sustantivos, preposiciones, pronombres, verbos) sobre el total de palabras
  - proporción de formas únicas de cada categoría gramatical sobre el total de palabras
  - densidad_hapax_legomenon  formas con frecuencia 1 / vocabulario único
  - densidad_dis_legomenon    formas con frecuencia 2 / vocabulario único
  - total_oraciones     número de estructuras <s> del documento
  - proporcion_oraciones  total de oraciones / total de palabras
  - proporcion_oraciones_svo_canonicas  oraciones SVO canónicas / total de oraciones
  - proporciones de puntuación, comas, comillas, dos puntos, puntos suspensivos/etc.,
    paréntesis, puntos y punto y coma sobre el total de tokens
  - proporcion_otra_puntuacion  otros signos de puntuación / total de tokens
  

Endpoints usados:
  GET /search/corp_info   tamaños globales (para validar)
  GET /search/freqml      frecuencias agrupadas por documento (una llamada recorre todos los documentos)

Cómo funciona: freqml cuenta, para cada acierto de una consulta CQL, el valor de uno o
varios atributos (doc.id y opcionalmente la forma `lc`). Así se obtienen los
recuentos de todos los documentos de golpe, sin una llamada por documento.

Configuración: archivo config.env (SKE_CORPNAME, SKE_API_KEY, SKE_BASE_URL).
Uso:           python rasgos_documentos.py [ruta_env]
Salida:        magnitudes_por_documento.csv
"""

import csv
import os
import sys

import requests
from dotenv import load_dotenv

RUTA_CONFIG_POR_DEFECTO = "config.env"
TIMEOUT = 120          # segundos por petición
FMAXITEMS = 1000       # filas pedidas por página (si la API da menos, el bucle lo gestiona)
MAX_PAGINAS = 500      # tope de seguridad

# Atributos del corpus
ATRIBUTO_DOC = "doc.id"
ATRIBUTO_ORIGEN = "doc.tipo_version"
ATRIBUTO_REF = "doc.id_ref"
ATRIBUTO_VOCABULARIO = "lc"   # formas en minúsculas
ATRIBUTO_TAG = "tag"
ATRIBUTO_PALABRA = "word"
FORMAS_COMILLAS = {"\"", "'", "«", "»", "“", "”", "‘", "’", "„", "‟", "‹", "›"}
FORMAS_PUNTOS_SUSPENSIVOS = {"…", "..."}
FORMAS_PUNTUACION_CLASIFICADA = (
    FORMAS_COMILLAS
    | FORMAS_PUNTOS_SUSPENSIVOS
    | {",", ":", ";", ".", "(", ")"}
)

CATEGORIAS_GRAMATICALES = {
    "adjetivos": "A",
    "adverbios": "R",
    "conjunciones": "C",
    "sustantivos": "N",
    "preposiciones": "S",
    "pronombres": "P",
    "verbos": "V",
}
CATEGORIA_POR_TAG = {tag: categoria for categoria, tag in CATEGORIAS_GRAMATICALES.items()}
CODIGOS_LEXICOS = {"N", "V", "A", "R"}

# Consultas CQL
CONSULTA_TOKENS = "q[]"
CONSULTA_PUNTUACION = 'q[tag="F.*"]'
CONSULTA_PUNTOS_SUSPENSIVOS = 'q[word="(…|\\.\\.\\.)"]'
CONSULTA_TRES_PUNTOS = 'q[word="\\."] [word="\\."] [word="\\."]'
CONSULTA_ETC = 'q[lc="etc"] [word="\\."]'
CONSULTA_ORACIONES = "q<s/>"
CONSULTA_ORACIONES_SVO = (
    'q<s/> containing (([tag="D.*"]? [tag="A.*"]* [tag="N.*"] | '
    '[tag="PP.*"]) [tag="R.*"]{0,2} [tag="V[MAS][ISM].*"] '
    '[tag="R.*"]{0,2} [tag="D.*"]? [tag="A.*"]* [tag="N.*"])'
)
CONSULTA_DOCS = "q<doc/>"
CONSULTA_PALABRAS = 'q[word="[[:alpha:]].*"]'

COLUMNAS = [
    "documento", "origen", "id_ref",
    "total_tokens", "total_palabras", "vocabulario_unico",
    "total_oraciones",
    "TTR", "LD",
    "proporcion_adjetivos", "proporcion_adjetivos_unicos",
    "proporcion_adverbios", "proporcion_adverbios_unicos",
    "proporcion_conjunciones", "proporcion_conjunciones_unicas",
    "proporcion_sustantivos", "proporcion_sustantivos_unicos",
    "proporcion_preposiciones", "proporcion_preposiciones_unicas",
    "proporcion_pronombres", "proporcion_pronombres_unicos",
    "proporcion_verbos", "proporcion_verbos_unicos",
    "densidad_hapax_legomenon", "densidad_dis_legomenon",
    "proporcion_oraciones", "proporcion_oraciones_svo_canonicas",
    "proporcion_simbolos_ortograficos", "proporcion_comas",
    "proporcion_comillas", "proporcion_dos_puntos",
    "proporcion_puntos_suspensivos_etc", "proporcion_parentesis_apertura",
    "proporcion_parentesis_cierre", "proporcion_puntos",
    "proporcion_punto_y_coma", "proporcion_otra_puntuacion",
]


class ErrorSke(Exception):
    pass


# ---------------------------------------------------------------------------
# CONFIGURACIÓN
# ---------------------------------------------------------------------------
def leer_config(ruta):
    if not os.path.exists(ruta):
        sys.exit(f"No encuentro el archivo de configuración: {ruta}")

    load_dotenv(ruta)

    corpname = os.environ.get("SKE_CORPNAME", "").strip()
    api_key = os.environ.get("SKE_API_KEY", "").strip()
    base_url = os.environ.get("SKE_BASE_URL", "https://api.sketchengine.eu").strip()

    if not corpname or "NOMBRE_CORPUS" in corpname:
        sys.exit(f"Rellena 'SKE_CORPNAME' en {ruta}.")
    if not api_key or api_key.startswith("PEGA_AQUI"):
        sys.exit(f"Rellena 'SKE_API_KEY' en {ruta}.")

    return {"corpname": corpname, "api_key": api_key, "base_url": base_url.rstrip("/")}


# ---------------------------------------------------------------------------
# CLIENTE DE LA API
# ---------------------------------------------------------------------------
class ClienteSke:
    def __init__(self, cfg):
        self.cfg = cfg
        self.sesion = requests.Session()
        self.sesion.headers["Authorization"] = f"Bearer {cfg['api_key']}"

    def get(self, ruta, **params):
        """GET a <base_url><ruta>; devuelve el JSON o lanza ErrorSke."""
        params = {"corpname": self.cfg["corpname"], "format": "json", **params}
        try:
            resp = self.sesion.get(f"{self.cfg['base_url']}{ruta}", params=params, timeout=TIMEOUT)
        except requests.RequestException as e:
            raise ErrorSke(f"No se pudo conectar ({ruta}): {e}")
        if resp.status_code in (401, 403):
            raise ErrorSke(f"Autenticación rechazada ({resp.status_code}): revisa la API key.")
        if resp.status_code >= 400:
            raise ErrorSke(f"HTTP {resp.status_code} en {ruta}: {resp.text[:300]}")
        try:
            datos = resp.json()
        except ValueError:
            raise ErrorSke(f"La respuesta de {ruta} no es JSON: {resp.text[:300]}")
        if isinstance(datos, dict) and datos.get("error"):
            raise ErrorSke(f"Error de Sketch Engine en {ruta}: {datos['error']}")
        return datos

    def tamanos(self):
        """sizes de /search/corp_info como dict de enteros."""
        sizes = self.get("/search/corp_info").get("sizes", {})
        return {k: int(v) for k, v in sizes.items() if str(v).isdigit()}

    def freqml(self, consulta, atributos):
        """
        Hace una consulta CQL y devuelve las frecuencias de uno o varios atributos.

        Devuelve una lista de (valores, frecuencia).
        `valores` es una tupla con el valor de cada atributo, en el orden pedido.

        Ejemplos:
        - `freqml("q[]", ["doc.id"])` obtiene el número de tokens de cada documento.
        - `freqml(CONSULTA_PALABRAS, ["doc.id", "lc"])` cuenta cada forma (`lc`) por documento.
        """
        # Preparar parámetros de la consulta
        params = {"q": consulta, "group": 0, "fmaxitems": FMAXITEMS, "freqlevel": len(atributos)}
        for i, atributo in enumerate(atributos, start=1):
            params[f"ml{i}attr"] = atributo
            params[f"ml{i}ctx"] = "0"  # posición 0 = primer token del acierto

        # Recorrer páginas hasta que no haya más resultados o se supere el máximo
        filas, total, primera_anterior = [], None, None
        for pagina in range(1, MAX_PAGINAS + 1):
            datos = self.get("/search/freqml", fpage=pagina, **params)
            bloques = datos.get("Blocks") or []
            items = bloques[0].get("Items") if bloques else None
            if not items:
                break
            total = bloques[0].get("total", total)

            nuevas = []
            for it in items:
                valores = tuple(w["n"] for w in it["Word"])
                if len(valores) != len(atributos):
                    raise ErrorSke(
                        f"Se esperaban {len(atributos)} valores por fila y llegaron {len(valores)}: {valores}"
                    )
                nuevas.append((valores, int(it["frq"]))) # par (valores, frecuencia), por ejemplo (("doc1", "forma1"), 5)

            if primera_anterior is not None and nuevas[0][0] == primera_anterior:
                raise ErrorSke("La API devuelve la misma página repetida: revisa fpage/fmaxitems.")
            primera_anterior = nuevas[0][0]
            filas.extend(nuevas)

            if total is not None and len(filas) >= total:
                break
        else:
            raise ErrorSke(f"Se superó el máximo de {MAX_PAGINAS} páginas.")
        return filas


# ---------------------------------------------------------------------------
# EXTRACCIÓN
# ---------------------------------------------------------------------------
def suma_por_documento(filas):
    """
    Suma las frecuencias de cada atributo por documento.
    `[(valores, frq)] -> {doc: suma de frq}`, tomando `valores[0]` como documento.
    """
    res = {}
    for valores, frq in filas:
        res[valores[0]] = res.get(valores[0], 0) + frq
    return res


def extraer_rasgos_documento(cliente):
    """
    Función principal que extrae los rasgos lingüísticos por documento y devuelve un diccionario de 
    resultados y una lista de avisos.
    """
    avisos = []
    sizes = cliente.tamanos()
    print(f"corp_info: {sizes}", file=sys.stderr)

    # 1) Tokens por documento
    tokens = suma_por_documento(cliente.freqml(CONSULTA_TOKENS, [ATRIBUTO_DOC]))

    # 2) Signos de puntuación por documento
    signos_por_doc = {}
    filas_puntuacion = cliente.freqml(
        CONSULTA_PUNTUACION, [ATRIBUTO_DOC, ATRIBUTO_PALABRA]
    )
    for (doc, signo), frq in filas_puntuacion:
        conteos = signos_por_doc.setdefault(doc, {})
        conteos[signo] = conteos.get(signo, 0) + frq

    puntos_suspensivos = suma_por_documento(
        cliente.freqml(CONSULTA_PUNTOS_SUSPENSIVOS, [ATRIBUTO_DOC])
    )
    tres_puntos = suma_por_documento(
        cliente.freqml(CONSULTA_TRES_PUNTOS, [ATRIBUTO_DOC])
    )
    etc = suma_por_documento(
        cliente.freqml(CONSULTA_ETC, [ATRIBUTO_DOC])
    )

    # 2) Palabras por documento: solo se consideran tokens alfabéticos
    palabras = suma_por_documento(cliente.freqml(CONSULTA_PALABRAS, [ATRIBUTO_DOC]))
    total_palabras = sum(palabras.values())
    if total_palabras != sizes.get("wordcount"):
        avisos.append(
            f"La definición 'solo_alfabeticos' suma {total_palabras}, "
            f"pero corp_info.wordcount = {sizes.get('wordcount')}."
        )

    # 3) Frecuencias y formas únicas por categoría gramatical
    filas_vocab = cliente.freqml(
        CONSULTA_PALABRAS,
        [ATRIBUTO_DOC, ATRIBUTO_TAG, ATRIBUTO_VOCABULARIO],
    )
    formas_por_doc, formas_lexicas_por_doc, suma_vocab = {}, {}, {}
    frecuencias_forma = {}
    conteos_categoria, formas_categoria = {}, {}
    for (doc, tag, forma), frq in filas_vocab:
        codigo_tag = str(tag)[:1]
        formas_por_doc.setdefault(doc, set()).add(forma)
        suma_vocab[doc] = suma_vocab.get(doc, 0) + frq
        frecuencias_doc = frecuencias_forma.setdefault(doc, {})
        frecuencias_doc[forma] = frecuencias_doc.get(forma, 0) + frq

        if codigo_tag in CODIGOS_LEXICOS:
            formas_lexicas_por_doc.setdefault(doc, set()).add(forma)

        categoria = CATEGORIA_POR_TAG.get(codigo_tag)
        if categoria:
            conteos_doc = conteos_categoria.setdefault(doc, {})
            conteos_doc[categoria] = conteos_doc.get(categoria, 0) + frq
            formas_doc = formas_categoria.setdefault(doc, {})
            formas_doc.setdefault(categoria, set()).add(forma)

    vocabulario = {doc: len(formas) for doc, formas in formas_por_doc.items()}
    vocabulario_lexico = {
        doc: len(formas) for doc, formas in formas_lexicas_por_doc.items()
    }

    # 4) Oraciones por documento
    oraciones = suma_por_documento(cliente.freqml(CONSULTA_ORACIONES, [ATRIBUTO_DOC]))
    oraciones_svo = suma_por_documento(
        cliente.freqml(CONSULTA_ORACIONES_SVO, [ATRIBUTO_DOC])
    )

    # 5) Origen e id_ref
    meta = {}
    try:
        for (doc, origen, ref), _ in cliente.freqml(CONSULTA_DOCS, [ATRIBUTO_DOC, ATRIBUTO_ORIGEN, ATRIBUTO_REF]):
            meta[doc] = (origen, ref)
    except ErrorSke as e:
        avisos.append(f"No se pudieron leer los metadatos ({e}); el origen se deduce del id del documento.")

    # --- Resultado: un diccionario por documento -----------------------------
    resultados = {}
    for doc in sorted(tokens):
        origen, ref = meta.get(doc, ("", ""))
        total_tokens_doc = tokens.get(doc, 0)
        total_palabras_doc = palabras.get(doc, 0)
        total_oraciones_doc = oraciones.get(doc, 0)
        if total_palabras_doc:
            proporcion_oraciones = total_oraciones_doc / total_palabras_doc
            ttr = vocabulario.get(doc, 0) / total_palabras_doc
            densidad_lexica = vocabulario_lexico.get(doc, 0) / total_palabras_doc
        else:
            proporcion_oraciones = ttr = densidad_lexica = None
            avisos.append(
                f"[{doc}] no se calculan ratios: total_palabras = 0."
            )

        if total_oraciones_doc:
            proporcion_oraciones_svo = (
                oraciones_svo.get(doc, 0) / total_oraciones_doc
            )
        else:
            proporcion_oraciones_svo = None
            avisos.append(
                f"[{doc}] no se calcula proporcion_oraciones_svo_canonicas: "
                "total_oraciones = 0."
            )

        signos = signos_por_doc.get(doc, {})
        conteos_signos = {
            "proporcion_simbolos_ortograficos": sum(signos.values()),
            "proporcion_comas": signos.get(",", 0),
            "proporcion_comillas": sum(
                signos.get(comilla, 0) for comilla in FORMAS_COMILLAS
            ),
            "proporcion_dos_puntos": signos.get(":", 0),
            "proporcion_puntos_suspensivos_etc": (
                puntos_suspensivos.get(doc, 0)
                + tres_puntos.get(doc, 0)
                + etc.get(doc, 0)
            ),
            "proporcion_parentesis_apertura": signos.get("(", 0),
            "proporcion_parentesis_cierre": signos.get(")", 0),
            "proporcion_puntos": signos.get(".", 0),
            "proporcion_punto_y_coma": signos.get(";", 0),
            "proporcion_otra_puntuacion": sum(
                frecuencia
                for forma, frecuencia in signos.items()
                if forma not in FORMAS_PUNTUACION_CLASIFICADA
            ),
        }
        if total_tokens_doc:
            proporciones_signos = {
                nombre: cantidad / total_tokens_doc
                for nombre, cantidad in conteos_signos.items()
            }
        else:
            proporciones_signos = {
                nombre: None for nombre in conteos_signos
            }
            avisos.append(
                f"[{doc}] no se calculan proporciones de puntuación: total_tokens = 0."
            )

        total_vocabulario = vocabulario.get(doc, 0)
        if total_vocabulario:
            hapax = sum(
                frecuencia == 1
                for frecuencia in frecuencias_forma.get(doc, {}).values()
            ) / total_vocabulario
            dis_legomena = sum(
                frecuencia == 2
                for frecuencia in frecuencias_forma.get(doc, {}).values()
            ) / total_vocabulario
        else:
            hapax = dis_legomena = None
            avisos.append(
                f"[{doc}] no se calculan densidades de hápax ni dís legómenon: "
                "vocabulario_unico = 0."
            )

        proporciones = {}
        for categoria in CATEGORIAS_GRAMATICALES:
            total_categoria = conteos_categoria.get(doc, {}).get(categoria, 0)
            unicos_categoria = len(
                formas_categoria.get(doc, {}).get(categoria, set())
            )
            sufijo_unicos = (
                "unicas"
                if categoria in {"conjunciones", "preposiciones"}
                else "unicos"
            )
            if total_palabras_doc:
                proporciones[f"proporcion_{categoria}"] = (
                    total_categoria / total_palabras_doc
                )
                proporciones[f"proporcion_{categoria}_{sufijo_unicos}"] = (
                    unicos_categoria / total_palabras_doc
                )
            else:
                proporciones[f"proporcion_{categoria}"] = None
                proporciones[f"proporcion_{categoria}_{sufijo_unicos}"] = None

        resultados[doc] = {
            "documento": doc,
            "origen": origen,
            "id_ref": ref,
            "total_tokens": tokens.get(doc, 0),
            "total_palabras": total_palabras_doc,
            "vocabulario_unico": vocabulario.get(doc, 0),
            "total_oraciones": oraciones.get(doc, 0),
            "proporcion_oraciones": proporcion_oraciones,
            "proporcion_oraciones_svo_canonicas": proporcion_oraciones_svo,
            **proporciones_signos,
            "TTR": ttr,
            "LD": densidad_lexica,
            **proporciones,
            "densidad_hapax_legomenon": hapax,
            "densidad_dis_legomenon": dis_legomena,
        }

    # --- Validaciones --------------------------------------------------------
    if len(resultados) != sizes.get("doccount"):
        avisos.append(f"Documentos: {len(resultados)} (freqml) vs doccount={sizes.get('doccount')}.")
    for campo, clave in (("total_tokens", "tokencount"), ("total_oraciones", "sentcount")):
        suma = sum(r[campo] for r in resultados.values())
        if suma != sizes.get(clave):
            avisos.append(f"Suma de {campo} = {suma} vs corp_info.{clave} = {sizes.get(clave)}.")
    for doc, r in resultados.items():
        if not r["vocabulario_unico"] <= r["total_palabras"] <= r["total_tokens"]:
            avisos.append(f"[{doc}] incoherente: vocabulario={r['vocabulario_unico']}, "
                          f"palabras={r['total_palabras']}, tokens={r['total_tokens']}.")
        if suma_vocab.get(doc, 0) != r["total_palabras"]:
            avisos.append(f"[{doc}] la suma de frecuencias del vocabulario ({suma_vocab.get(doc, 0)}) "
                          f"no coincide con total_palabras ({r['total_palabras']}).")
    return resultados, avisos


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    # Configuración y cliente
    ruta_config = sys.argv[1] if len(sys.argv) > 1 else RUTA_CONFIG_POR_DEFECTO
    cliente = ClienteSke(leer_config(ruta_config))

    # Extraer rasgos por documento
    try:
        resultados, avisos = extraer_rasgos_documento(cliente)
    except ErrorSke as e:
        sys.exit(f"ERROR: {e}")

    # Guardar resultados en csv
    with open("resultados/api_rasgos_por_documento.csv", "w", encoding="utf-8", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=COLUMNAS)
        escritor.writeheader()
        escritor.writerows(resultados.values())

    print(f"\n{len(resultados)} documentos. Guardado en api_rasgos_por_documento.csv", file=sys.stderr)

    # Imprimir avisos o mensaje de éxito
    if avisos:
        for a in avisos:
            print(f"AVISO: {a}", file=sys.stderr)
    else:
        print("Todas las comprobaciones han pasado.", file=sys.stderr)