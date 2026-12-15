"""
Fase 3: Extracción de los 30 rasgos lingüísticos exclusivamente con spaCy.

Utiliza el modelo indicado (es_core_news_lg) sobre el texto limpio reconstruido
de cada documento (conservando las mayúsculas durante el análisis de spaCy para
preservar la precisión en PROPN, segmentación y dependencias SVO). Con
lowercase_tokens=True, las formas únicas y conteos de frecuencia (vocabulario,
categorías únicas, hápax y dís legómena) se normalizan a minúsculas (lc).
"""

from __future__ import annotations

from collections import Counter
from typing import Any

import pandas as pd
import spacy


QUOTE_CHARS = {'"', "'", "«", "»", "“", "”", "‘", "’"}
ELLIPSIS_TOKENS = {"...", "…"}
SPECIFIC_PUNCT_CHARS = {",", ":", "(", ")", ".", ";"} | QUOTE_CHARS | ELLIPSIS_TOKENS
LEXICAL_POS = {"NOUN", "PROPN", "VERB", "AUX", "ADJ", "ADV"}

FEATURE_NAMES = [
    "Ratio Tipo de Token (TTR)",
    "Densidad Léxica (LD)",
    "Proporción de adjetivos",
    "Proporción de adjetivos únicos",
    "Proporción de adverbios",
    "Proporción de adverbios únicos",
    "Proporción de conjunciones",
    "Proporción de conjunciones únicas",
    "Proporción de sustantivos",
    "Proporción de sustantivos únicos",
    "Proporción de preposiciones",
    "Proporción de preposiciones únicas",
    "Proporción de pronombres",
    "Proporción de pronombres únicos",
    "Proporción de verbos",
    "Proporción de verbos únicos",
    "Densidad de hápax legómenon",
    "Densidad de dís legómenon",
    "Proporción de oraciones",
    "Proporción de oraciones con estructura canónica SVO",
    "Proporción de símbolos ortográficos",
    "Proporción de comas",
    "Proporción de comillas",
    "Proporción de dos puntos",
    "Proporción de puntos suspensivos o 'etc.'",
    "Proporción de paréntesis de apertura",
    "Proporción de paréntesis de cierre",
    "Proporción de puntos",
    "Proporción de punto y comas",
    "Proporción de otra puntuación",
]


def _safe_div(numerator: float, denominator: float) -> float:
    return float(numerator / denominator) if denominator > 0 else 0.0


def _pos_stats(
    words: list[spacy.tokens.Token],
    pos_set: set[str],
    total_palabras: int,
    lowercase_tokens: bool = True,
) -> tuple[float, float]:
    matched = [
        t.text.lower() if lowercase_tokens else t.text
        for t in words
        if t.pos_ in pos_set
    ]
    return _safe_div(len(matched), total_palabras), _safe_div(len(set(matched)), total_palabras)


def _is_svo_sentence(sent: spacy.tokens.Span) -> bool:
    """Devuelve True si la oración contiene un verbo con nsubj/nsubj:pass a su izquierda y obj a su derecha."""
    for token in sent:
        if token.pos_ in {"VERB", "AUX"}:
            has_left_subj = any(
                child.dep_ in {"nsubj", "nsubj:pass"} and child.i < token.i
                for child in token.children
            )
            if not has_left_subj:
                continue
            has_right_obj = any(
                child.dep_ == "obj" and token.i < child.i
                for child in token.children
            )
            if has_right_obj:
                return True
    return False


def _compute_doc_features(sp_doc: spacy.tokens.Doc, lowercase_tokens: bool = True) -> dict[str, Any]:
    tokens = [t for t in sp_doc if not t.is_space]
    words = [t for t in tokens if not t.is_punct]
    sents = list(sp_doc.sents)

    total_tokens = len(tokens)
    total_palabras = len(words)
    total_oraciones = len(sents)

    def _form(t: spacy.tokens.Token) -> str:
        return t.text.lower() if lowercase_tokens else t.text

    word_counts = Counter(_form(t) for t in words)
    vocabulario_unico = len(word_counts)

    lexical_unique = len({_form(t) for t in words if t.pos_ in LEXICAL_POS})
    adj_p, adj_u = _pos_stats(words, {"ADJ"}, total_palabras, lowercase_tokens)
    adv_p, adv_u = _pos_stats(words, {"ADV"}, total_palabras, lowercase_tokens)
    conj_p, conj_u = _pos_stats(words, {"CCONJ", "SCONJ"}, total_palabras, lowercase_tokens)
    noun_p, noun_u = _pos_stats(words, {"NOUN", "PROPN"}, total_palabras, lowercase_tokens)
    prep_p, prep_u = _pos_stats(words, {"ADP"}, total_palabras, lowercase_tokens)
    pron_p, pron_u = _pos_stats(words, {"PRON"}, total_palabras, lowercase_tokens)
    verb_p, verb_u = _pos_stats(words, {"VERB", "AUX"}, total_palabras, lowercase_tokens)

    hapax = sum(1 for c in word_counts.values() if c == 1)
    dis = sum(1 for c in word_counts.values() if c == 2)
    svo_sents = sum(1 for sent in sents if _is_svo_sentence(sent))

    total_punct = sum(1 for t in tokens if t.is_punct)
    commas = sum(1 for t in tokens if t.text == ",")
    quotes = sum(1 for t in tokens if t.text in QUOTE_CHARS)
    colons = sum(1 for t in tokens if t.text == ":")
    ellipsis_etc = sum(
        1 for t in tokens
        if t.text in ELLIPSIS_TOKENS or t.text.lower() in {"etc", "etc."}
    )
    etc_non_punct = sum(
        1 for t in tokens
        if not t.is_punct and t.text.lower() in {"etc", "etc."}
    )
    open_paren = sum(1 for t in tokens if t.text == "(")
    close_paren = sum(1 for t in tokens if t.text == ")")
    periods = sum(1 for t in tokens if t.text == ".")
    semicolons = sum(1 for t in tokens if t.text == ";")
    other_punct = sum(
        1 for t in tokens
        if t.is_punct and t.text not in SPECIFIC_PUNCT_CHARS
    )

    return {
        "total_tokens": total_tokens,
        "total_palabras": total_palabras,
        "vocabulario_unico": vocabulario_unico,
        "total_oraciones": total_oraciones,
        "etc_non_punct_count": etc_non_punct,
        "Ratio Tipo de Token (TTR)": _safe_div(vocabulario_unico, total_palabras),
        "Densidad Léxica (LD)": _safe_div(lexical_unique, total_palabras),
        "Proporción de adjetivos": adj_p,
        "Proporción de adjetivos únicos": adj_u,
        "Proporción de adverbios": adv_p,
        "Proporción de adverbios únicos": adv_u,
        "Proporción de conjunciones": conj_p,
        "Proporción de conjunciones únicas": conj_u,
        "Proporción de sustantivos": noun_p,
        "Proporción de sustantivos únicos": noun_u,
        "Proporción de preposiciones": prep_p,
        "Proporción de preposiciones únicas": prep_u,
        "Proporción de pronombres": pron_p,
        "Proporción de pronombres únicos": pron_u,
        "Proporción de verbos": verb_p,
        "Proporción de verbos únicos": verb_u,
        "Densidad de hápax legómenon": _safe_div(hapax, vocabulario_unico),
        "Densidad de dís legómenon": _safe_div(dis, vocabulario_unico),
        "Proporción de oraciones": _safe_div(total_oraciones, total_palabras),
        "Proporción de oraciones con estructura canónica SVO": _safe_div(svo_sents, total_oraciones),
        "Proporción de símbolos ortográficos": _safe_div(total_punct, total_tokens),
        "Proporción de comas": _safe_div(commas, total_tokens),
        "Proporción de comillas": _safe_div(quotes, total_tokens),
        "Proporción de dos puntos": _safe_div(colons, total_tokens),
        "Proporción de puntos suspensivos o 'etc.'": _safe_div(ellipsis_etc, total_tokens),
        "Proporción de paréntesis de apertura": _safe_div(open_paren, total_tokens),
        "Proporción de paréntesis de cierre": _safe_div(close_paren, total_tokens),
        "Proporción de puntos": _safe_div(periods, total_tokens),
        "Proporción de punto y comas": _safe_div(semicolons, total_tokens),
        "Proporción de otra puntuación": _safe_div(other_punct, total_tokens),
    }


def extract_all_features(
    docs: list[dict[str, Any]],
    model_name: str = "es_core_news_lg",
    lowercase_tokens: bool = True,
) -> pd.DataFrame:
    """Procesa todos los documentos con spaCy y devuelve el DataFrame (Anexo II)."""
    nlp = spacy.load(model_name)
    texts = [d["text"] for d in docs]
    rows: list[dict[str, Any]] = []

    for doc_meta, sp_doc in zip(docs, nlp.pipe(texts, batch_size=16)):
        feats = _compute_doc_features(sp_doc, lowercase_tokens=lowercase_tokens)
        row = {
            "id": doc_meta.get("id", ""),
            "tipo_version": doc_meta.get("tipo_version", ""),
            "id_ref": doc_meta.get("id_ref", ""),
            "dominio": doc_meta.get("dominio", ""),
            "ambito": doc_meta.get("ambito", ""),
            "subambito": doc_meta.get("subambito", ""),
            "titulo_obra": doc_meta.get("titulo_obra", ""),
            "puntuacion": doc_meta.get("puntuacion", ""),
            **feats,
        }
        rows.append(row)

    return pd.DataFrame(rows)
