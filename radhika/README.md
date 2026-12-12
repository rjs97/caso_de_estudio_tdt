## Usage
`pip install -r requirements.txt`

### Sacar medidas inicials (recuentos de palabras y tokens)
`python3 medidas.py`

### Construir Anexo 2 (proporciones por documento)


### Construir Anexo 1 (promedios por tipo de IA)


### Notas adicionales
Dado que la API de SketchEngine tiene un [limite de solicitudes](https://www.sketchengine.eu/fair-use-policy/) de 2.000/dia (100/min, 900/hora), no se podía pedir todas las medidas de forma directa. Por eso, se calculan todas las medidas relacionadas con palabras/tokens y con puntuación con una sola solicitud.