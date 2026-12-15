# Prototipo exploratorio — API de Sketch Engine

> [!NOTE]
> Este directorio recoge el **trabajo exploratorio inicial** realizado contra la API de Sketch Engine (`test.ipynb` y `medidas.py`). **No corresponde al código utilizado para los resultados finales** (sustituido por [`../sketch_engine_api/`](../sketch_engine_api/README.md)), pero se conserva en el repositorio como evidencia del proceso iterativo y del estudio de los límites de la API.

## Contenido

- [`test.ipynb`](test.ipynb): cuaderno de pruebas iniciales con distintos endpoints de Sketch Engine (`/corp_info`, `/wordlist`, `/concordance`, `/attr_vals`, `/corpora`).
- [`medidas.py`](medidas.py): primer script automatizado que iteraba documento por documento con pausas temporales (`time.sleep`) para respetar el *rate limit*.
- [`.env.example`](.env.example): plantilla de variables de entorno (`USERNAME`, `API_KEY`).

## Por qué se refactorizó en `sketch_engine_api/`

Dado que la API de Sketch Engine tiene un [límite de solicitudes](https://www.sketchengine.eu/fair-use-policy/) de 2.000/día (100/min, 900/hora), consultar documento a documento obligaba a introducir esperas largas y limitaba la escalabilidad. En la versión final ([`../sketch_engine_api/rasgos_documentos.py`](../sketch_engine_api/rasgos_documentos.py)) se rediseñó la extracción usando consultas agrupadas mediante `/search/freqml` por `doc.id`, obteniendo los recuentos de los 140 documentos en un número mínimo de peticiones.

## Uso (solo referencia)

```bash
cp .env.example .env   # Rellenar USERNAME y API_KEY
pip install requests python-dotenv pandas
python3 medidas.py
```
