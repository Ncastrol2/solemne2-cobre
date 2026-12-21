"""Consulta y limpieza de datos de produccion regional de cobre (datos.gob.cl).

Fuente oficial: Ministerio de Mineria - Produccion de cobre por region (Historico).
Recurso CKAN:   1626ac10-8d8b-4974-821a-c75a2a25fba8
Librerias:      requests, json, pandas
"""

import io
import json
import re
import pandas as pd
import requests

PORTAL_DATASET_URL = (
    "https://datos.gob.cl/dataset/produccion-de-cobre-por-region-historico"
)
RESOURCE_ID = "1626ac10-8d8b-4974-821a-c75a2a25fba8"
CKAN_DATASTORE_URL = "https://datos.gob.cl/api/3/action/datastore_search"
CKAN_RESOURCE_SHOW_URL = "https://datos.gob.cl/api/3/action/resource_show"
DIRECT_CSV_URL = (
    "https://prod.datos.gob.cl/dataset/f8a62346-bc25-4fe8-a41f-a5a503f2f50f/"
    "resource/1626ac10-8d8b-4974-821a-c75a2a25fba8/download/"
    "produccion-de-cobre-por-region.csv"
)

HEADERS = {
    "User-Agent": "USS-FITO9017-SolemneII/1.0 (uso academico)"
}


class ErrorAPICobre(Exception):
    """Error controlado al consultar o interpretar los datos de datos.gob.cl."""


def _a_numero(serie):
    """Convierte textos numericos con coma o punto decimal a float."""
    limpio = (
        serie.astype(str)
        .str.strip()
        .str.replace("\u00a0", "", regex=False)
        .str.replace(".", "", regex=False)
        .str.replace(",", ".", regex=False)
    )
    # Si el string original ya venia con punto decimal (ej. 1835.0), no perderlo
    es_decimal_punto = serie.astype(str).str.strip().str.match(r"^-?\d+\.\d+$")
    res = pd.to_numeric(limpio, errors="coerce")
    if es_decimal_punto.any():
        res.loc[es_decimal_punto] = pd.to_numeric(
            serie.loc[es_decimal_punto].astype(str).str.strip(), errors="coerce"
        )
    return res.fillna(0.0)


def _normalizar_nombre(col):
    """Quita tildes y deja el nombre de columna en minusculas para mapearlo."""
    c = str(col).strip().lower()
    reemplazos = {"á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "ñ": "n"}
    for orig, dest in reemplazos.items():
        c = c.replace(orig, dest)
    return re.sub(r"[^a-z0-9]+", "_", c).strip("_")


def normalizar_dataframe(df_crudo):
    """Estandariza columnas a: Anio, Region, Concentrados, Catodos_SX_EW, Total."""
    if df_crudo is None or df_crudo.empty:
        raise ErrorAPICobre("La respuesta no contiene filas para procesar.")

    df = df_crudo.copy()
    mapa_cols = {_normalizar_nombre(c): c for c in df.columns}

    def buscar(*claves):
        for norm, orig in mapa_cols.items():
            if any(k in norm for k in claves):
                return orig
        return None

    col_anio = buscar("anio", "ano", "year", "periodo")
    col_region = buscar("region")
    col_conc = buscar("concentrado")
    col_sxew = buscar("sx_ew", "sxew", "catodo")

    if not all([col_anio, col_region, col_conc, col_sxew]):
        raise ErrorAPICobre(
            f"Columnas inesperadas en la fuente: {list(df.columns)}"
        )

    out = pd.DataFrame({
        "Anio": pd.to_numeric(df[col_anio], errors="coerce"),
        "Region": df[col_region].astype(str).str.strip(),
        "Concentrados": _a_numero(df[col_conc]),
        "Catodos_SX_EW": _a_numero(df[col_sxew]),
    })

    out = out.dropna(subset=["Anio"]).copy()
    out["Anio"] = out["Anio"].astype(int)
    out = out[out["Region"] != ""].copy()
    out["Total"] = out["Concentrados"] + out["Catodos_SX_EW"]
    out = out.drop_duplicates(subset=["Anio", "Region"], keep="last")
    out = out.sort_values(["Anio", "Region"]).reset_index(drop=True)
    return out


def consultar_api_ckan(resource_id=RESOURCE_ID, limite=1000, timeout=20):
    """Consulta datastore_search mediante HTTP GET y parsea JSON explicitamente.

    Retorna una tupla (DataFrame normalizado, diccionario de metadatos).
    """
    params = {"resource_id": resource_id, "limit": limite}
    try:
        resp = requests.get(
            CKAN_DATASTORE_URL,
            params=params,
            headers=HEADERS,
            timeout=timeout,
        )
        resp.raise_for_status()
        carga = json.loads(resp.text)
    except requests.RequestException as err:
        raise ErrorAPICobre(f"Fallo de conexion HTTP al DataStore: {err}") from err
    except json.JSONDecodeError as err:
        raise ErrorAPICobre(f"La respuesta no es JSON valido: {err}") from err

    if not carga.get("success", False):
        raise ErrorAPICobre("La API CKAN respondio success=False.")

    registros = carga.get("result", {}).get("records", [])
    if not registros:
        raise ErrorAPICobre("El DataStore respondio sin registros.")

    df = normalizar_dataframe(pd.DataFrame(registros))
    meta = {
        "metodo": "API REST CKAN (datastore_search)",
        "url": resp.url,
        "registros": len(df),
    }
    return df, meta


def descargar_csv_por_api(resource_id=RESOURCE_ID, timeout=20):
    """Alternativa oficial: resuelve la URL del recurso via resource_show y lee el CSV."""
    url_csv = DIRECT_CSV_URL
    try:
        resp_meta = requests.get(
            CKAN_RESOURCE_SHOW_URL,
            params={"id": resource_id},
            headers=HEADERS,
            timeout=timeout,
        )
        if resp_meta.status_code == 200:
            info = json.loads(resp_meta.text)
            if info.get("success") and info.get("result", {}).get("url"):
                url_csv = info["result"]["url"]
    except (requests.RequestException, json.JSONDecodeError):
        pass  # Se intenta con DIRECT_CSV_URL conocida

    try:
        resp = requests.get(url_csv, headers=HEADERS, timeout=timeout)
        resp.raise_for_status()
    except requests.RequestException as err:
        raise ErrorAPICobre(f"No fue posible descargar el recurso CSV: {err}") from err

    texto = resp.content.decode("utf-8-sig", errors="replace")
    sep = ";" if texto.splitlines()[0].count(";") > texto.splitlines()[0].count(",") else ","
    df = normalizar_dataframe(pd.read_csv(io.StringIO(texto), sep=sep))
    meta = {
        "metodo": "API REST CKAN (resource_show + CSV)",
        "url": url_csv,
        "registros": len(df),
    }
    return df, meta


def cargar_datos_cobre(resource_id=RESOURCE_ID):
    """Obtiene los datos desde datos.gob.cl priorizando DataStore JSON."""
    try:
        return consultar_api_ckan(resource_id=resource_id)
    except ErrorAPICobre:
        return descargar_csv_por_api(resource_id=resource_id)


def calcular_resumen_kpis(df, columna_tipo="Total"):
    """Calcula KPIs basicos para las tarjetas superiores del tablero."""
    if df.empty:
        return {
            "acumulado": 0.0,
            "region_lider": "Sin datos",
            "participacion_lider": 0.0,
            "anio_peak": None,
            "valor_peak": 0.0,
        }

    acumulado = float(df[columna_tipo].sum())
    por_region = df.groupby("Region")[columna_tipo].sum().sort_values(ascending=False)
    region_lider = str(por_region.index[0])
    participacion = (float(por_region.iloc[0]) / acumulado * 100.0) if acumulado > 0 else 0.0

    por_anio = df.groupby("Anio")[columna_tipo].sum()
    anio_peak = int(por_anio.idxmax())
    valor_peak = float(por_anio.max())

    return {
        "acumulado": acumulado,
        "region_lider": region_lider,
        "participacion_lider": participacion,
        "anio_peak": anio_peak,
        "valor_peak": valor_peak,
    }


def variacion_entre_extremos(df, columna):
    """Variacion porcentual entre el primer y ultimo anio presente en df."""
    if df.empty or df["Anio"].nunique() < 2:
        return None
    serie = df.groupby("Anio")[columna].sum().sort_index()
    inicial = float(serie.iloc[0])
    final = float(serie.iloc[-1])
    if inicial == 0:
        return None
    return (final - inicial) / inicial * 100.0
