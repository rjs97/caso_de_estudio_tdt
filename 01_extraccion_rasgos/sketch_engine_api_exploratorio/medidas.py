from collections import Counter
from datetime import datetime
from dotenv import load_dotenv
import json
import os
import pandas as pd
import re
import requests
import sys
import time

# cargar variables del archivo .env
load_dotenv()

USERNAME = os.environ.get('USERNAME')
API_KEY = os.environ.get('API_KEY')
BASE_URL = 'https://api.sketchengine.eu/bonito/run.cgi'
CORPUS = 'user/radsubra/caso_de_estudio'
OUTPUT_FILE = 'outputs/medidas'

CQL_QUERIES = {
  'tokens': '[lc=".*"]',
  'oraciones': '<s/>',
  'adjetivos': '[pos="j"]',
  'adverbios': '[pos="r"]',
  'conjunciones': '[pos="c"]',
  'sustantivos': '[pos="n"]',
  'preposiciones': '[pos="i"]',
  'pronombres': '[pos="p"]',
  'verbos': '[pos="v"]',
  'puntuacion': '[tag="F.*"]',
  'ps_etc': '[lemma="\\.\\.\\.|etc"]',
  'svo': '[ws(".*-v", ".*subject.*", ".*")] within <s/>'
}

api_calls = Counter()

def call_sketchengine_api(endpoint, data):
  params = {
    'corpname': CORPUS,
    'format': 'json',
    **data,
  }
  minute = datetime.now().strftime("%H:%M")
  api_calls[minute] += 1
  if api_calls[minute] > 100:
    print(json.dumps(api_calls, indent=2))
    time.sleep(30)
  try:
    res = requests.get(BASE_URL + endpoint, params=params, auth=(USERNAME, API_KEY))
    
    if res.status_code == 429:
        print("Rate limit reached. Stopping.")
        sys.exit()

    if res.json().get('processing'):
        print('Processing...')
        time.sleep(3)
        res = call_sketchengine_api(endpoint, data)
    return res.json()
  except:
    print(f"failed calling API {endpoint} for with params {data}")
    print(res)
    return { 'suggestions' : [] }


def extract_token_stats(items):
  return {
    "vocabulario_unico": len(items),
    "palabras_unicas": len([p for p in items if re.match(r"\w+", p.get("Word")[0].get("n"))]),
    "palabra_freq1": len([p for p in items if p.get("frq") == 1]),
    "palabra_freq2": len([p for p in items if p.get("frq") == 2]),
  }

def extract_puntuacion_stats(items):
  punct_map = {
    '.': 'puntos',
    ',': 'comas',
    '"': 'comillas',
    ':': 'dos_puntos',
    '(': 'parentesis_apertura',
    ')': 'parentesis_cierre'
  }
  stats = { "otra_puntuacion": 0 }
  for p in items:
    token = p.get("Word")[0].get("n")
    if punct_map.get(token):
      stats[punct_map[token]] = p.get('frq')
    else:
      stats["otra_puntuacion"] += p.get("frq")
  return stats

def write_to_file(resultados):
  pd.DataFrame(resultados).fillna(0).to_csv(f"{OUTPUT_FILE}-{datetime.now()}.csv", index=False)
  print(json.dumps(api_calls, indent=2))

# MAIN CODE STARTS HERE
file_ids = call_sketchengine_api('/attr_vals', {'avattr': 'doc.id', 'avmaxitems': 200, 'avpat': '.*'})
conjunto = file_ids.get('suggestions')

freq_params = {
  'fmaxitems': 0
}
resultados = []
for doc in conjunto:
  medidas_doc = {'file_id': doc}
  for medida in CQL_QUERIES:
    freq_params['q'] = f"q{CQL_QUERIES[medida]} within <doc id=\"{doc}\"/>"
    try:
      res = call_sketchengine_api('/freqml', freq_params)

      if res.get("Blocks") and res.get("Blocks")[0]:
        block = res.get("Blocks")[0]
        medidas_doc[medida] = block.get("totalfrq")
        if 'pos' in CQL_QUERIES[medida]:
          medidas_doc[f"{medida}_unicos"] = block.get("total")
        elif medida == "tokens":
          token_stats = extract_token_stats(res.get("Blocks")[0].get("Items"))
          medidas_doc = {**medidas_doc, **token_stats}
        elif medida == "puntuacion":
          punt_stats = extract_puntuacion_stats(res.get("Blocks")[0].get("Items"))
          medidas_doc = {**medidas_doc, **punt_stats}
      else:
        # rellenar columnas sin datos
        medidas_doc[medida] = 0
        if 'pos' in CQL_QUERIES[medida]:
          medidas_doc[f"{medida}_unicos"] = 0
    except:
      write_to_file(resultados)
  
  print(f"processed {doc}")
  time.sleep(10)
  resultados.append(medidas_doc)

write_to_file(resultados)