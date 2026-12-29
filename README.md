# Predictor electoral del oficialismo argentino

Modelo que estima cuánto saca el oficialismo nacional en una elección a partir de indicadores económicos, con datos de 1985 a 2025 (21 elecciones nacionales), por provincia y por departamento.

- Resultados y lectura: [`docs/informe.md`](docs/informe.md)
- Literatura: [`docs/literatura.md`](docs/literatura.md)
- Predictor: `python src/12_predictor.py` (escenarios 2027) o con parámetros propios, ver el encabezado del script.

## Reproducir

```
pip install pandas numpy statsmodels matplotlib requests
python src/02_macro_descarga.py     # series oficiales (datos.gob.ar, Banco Mundial)
python src/03_macro_series.py       # base macro mensual con inflación corregida 2007-2016
python src/04_features_eleccion.py  # economía a la fecha de cada elección
python src/05_icg_economia.py       # economía -> ICG (mensual)
python src/06_panel_nacional.py && python src/07_modelo_nacional.py
python src/08_panel_provincia.py && python src/09_modelo_provincia.py
python src/10_panel_depto.py && python src/11_modelo_depto.py
python src/12_predictor.py && python src/13_graficos.py
python src/14_modelo_gobernadores.py && python src/15_icc_economia.py
python src/17_grafico_desempeno.py && python src/18_voto_por_grupo.py
python src/16_icg_grupos.py   # requiere data/raw/icg_microdatos/base_historica_icg.dta (se pide en el sitio de la UTDT; no versionado)
```

Los datos electorales y provinciales ya están en `data/`. Los crudos pesados (cachés de Wikipedia, descargas de INDEC) no se versionan; los regeneran `src/01_*`, `src/02_elecciones_*`, `src/02_prov_*` y `data/raw/alt/_build_alt.py`.

## Fuentes

Detalle por variable en `data/raw/alt/FUENTES_alt.md` y `data/processed/FUENTES_prov.md`.
