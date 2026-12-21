# Dashboard de Producción Regional de Cobre en Chile (2010–2018)

**Asignatura:** FITO9017 · Solemne II (Unidad 3, Semana 13)  
**Institución:** Universidad San Sebastián (USS)  
**Fuente de datos:** Ministerio de Minería — *Producción de cobre por región (Histórico)* en `datos.gob.cl`

## Estructura del proyecto
- `api_cobre.py`: consulta HTTP `GET` a la API CKAN (`datos.gob.cl`), parseo con `json`, normalización con `pandas` y cálculo de indicadores.
- `graficos.py`: gráficos de `matplotlib` (evolución anual, ranking regional con etiquetas directas y comparativa Concentrados vs. Cátodos SX-EW) con exportación a PNG.
- `app.py`: aplicación web en `streamlit` con barra lateral de filtros, KPIs dinámicos, 4 pestañas y descarga en CSV/PNG.
- `test_logica.py`: pruebas unitarias sin conexión (`unittest`).
- `requirements.txt`: librerías requeridas (`requests`, `pandas`, `matplotlib`, `streamlit`).

## Ejecución local
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS / Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m streamlit run app.py
```

## Pruebas unitarias
```bash
python -m unittest test_logica.py
```

## Despliegue en Streamlit Community Cloud
1. Subir estos archivos a un repositorio en GitHub.
2. Ingresar a https://share.streamlit.io/ y conectar el repositorio.
3. Seleccionar `app.py` como archivo principal y presionar **Deploy**.
