"""Tablero interactivo de producción regional de cobre en Chile (2010-2018).

Evaluación: Solemne II - FITO9017 (Unidad 3, Semana 13)
Universidad San Sebastian

Ejecución local:
    python -m streamlit run app.py
"""

import matplotlib.pyplot as plt
import streamlit as st

from api_cobre import (
    ErrorAPICobre,
    PORTAL_DATASET_URL,
    calcular_resumen_kpis,
    cargar_datos_cobre,
    variacion_entre_extremos,
)
from graficos import (
    figura_a_png,
    figura_comparativa_tecnologias,
    figura_evolucion_anual,
    figura_ranking_regional,
    formato_cl,
)

OPCIONES_TIPO = {
    "Total": "Total",
    "Concentrados": "Concentrados",
    "Cátodos SX-EW": "Catodos_SX_EW",
}

st.set_page_config(
    page_title="Producción regional de cobre · datos.gob.cl",
    layout="wide",
)


@st.cache_data(ttl=600, show_spinner=False)
def obtener_datos_en_cache():
    return cargar_datos_cobre()


def main():
    st.title("Producción regional de cobre")
    st.markdown(
        f"[Fuente oficial · Ministerio de Minería (datos.gob.cl)]({PORTAL_DATASET_URL})"
    )

    try:
        with st.spinner("Consultando API oficial de datos.gob.cl..."):
            df, meta = obtener_datos_en_cache()
    except ErrorAPICobre as err:
        st.error(f"No se pudieron obtener los datos desde datos.gob.cl: {err}")
        st.info("Verifica tu conexión a Internet e intenta nuevamente con el botón de recarga.")
        if st.button("Reintentar consulta"):
            obtener_datos_en_cache.clear()
            st.rerun()
        return

    st.caption(f"Origen: {meta['metodo']} · {meta['registros']} registros leídos")

    # --- Barra lateral de filtros ---
    with st.sidebar:
        st.header("Filtros")
        anio_min = int(df["Anio"].min())
        anio_max = int(df["Anio"].max())
        rango_anios = st.slider(
            "Período",
            min_value=anio_min,
            max_value=anio_max,
            value=(anio_min, anio_max),
            step=1,
        )

        regiones_disponibles = sorted(df["Region"].unique().tolist())
        regiones_sel = st.multiselect(
            "Regiones",
            options=regiones_disponibles,
            default=regiones_disponibles,
        )

        etiqueta_tipo = st.selectbox(
            "Tipo de producción",
            options=list(OPCIONES_TIPO.keys()),
            index=0,
        )
        col_tipo = OPCIONES_TIPO[etiqueta_tipo]

        st.caption("Unidad: miles de toneladas métricas finas (ktmf).")

        if st.button("Volver a consultar la API", use_container_width=True):
            obtener_datos_en_cache.clear()
            st.rerun()

    if not regiones_sel:
        st.warning("Selecciona al menos una región en la barra lateral para visualizar los resultados.")
        return

    df_filtrado = df[
        (df["Anio"] >= rango_anios[0])
        & (df["Anio"] <= rango_anios[1])
        & (df["Region"].isin(regiones_sel))
    ].copy()

    if df_filtrado.empty:
        st.warning("No hay registros disponibles para la combinación de filtros seleccionada.")
        return

    faltantes = int(df_filtrado[["Concentrados", "Catodos_SX_EW"]].isna().any(axis=1).sum())
    if faltantes:
        st.warning(
            f"{faltantes} registro(s) tienen datos vacíos o ilegibles en la fuente. "
            "Los totales no incluyen esos valores."
        )

    # --- Indicadores clave (KPIs) ---
    kpis = calcular_resumen_kpis(df_filtrado, columna_tipo=col_tipo)
    var_pct = variacion_entre_extremos(df_filtrado, col_tipo)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Producción acumulada", f"{formato_cl(kpis['acumulado'], 1)} ktmf")
    c2.metric("Región con mayor producción", kpis["region_lider"])
    c3.metric("Participación líder", f"{formato_cl(kpis['participacion_lider'], 1)} %")
    if var_pct is not None:
        signo = "+" if var_pct > 0 else ""
        c4.metric(
            f"Variación {rango_anios[0]}-{rango_anios[1]}",
            f"{signo}{formato_cl(var_pct, 1)} %",
        )
    else:
        c4.metric("Año máximo", f"{kpis['anio_peak']}")

    # --- Pestanas principales ---
    tab1, tab2, tab3, tab4 = st.tabs([
        "Evolución anual",
        "Comparación regional",
        "Concentrados vs. SX-EW",
        "Datos",
    ])

    with tab1:
        fig1 = figura_evolucion_anual(df_filtrado, col_tipo, etiqueta_tipo)
        st.pyplot(fig1)
        st.download_button(
            "Descargar gráfico (PNG)",
            data=figura_a_png(fig1),
            file_name=f"evolucion_anual_{col_tipo.lower()}.png",
            mime="image/png",
        )
        plt.close(fig1)

    with tab2:
        fig2 = figura_ranking_regional(df_filtrado, col_tipo, etiqueta_tipo)
        st.pyplot(fig2)
        st.download_button(
            "Descargar gráfico (PNG)",
            data=figura_a_png(fig2),
            file_name=f"comparacion_regional_{col_tipo.lower()}.png",
            mime="image/png",
        )
        plt.close(fig2)

    with tab3:
        vc = variacion_entre_extremos(df_filtrado, "Concentrados")
        vs = variacion_entre_extremos(df_filtrado, "Catodos_SX_EW")
        k1, k2 = st.columns(2)
        if vc is not None:
            k1.metric("Cambio Concentrados", f"{'+' if vc > 0 else ''}{formato_cl(vc, 1)} %")
        if vs is not None:
            k2.metric("Cambio Cátodos SX-EW", f"{'+' if vs > 0 else ''}{formato_cl(vs, 1)} %")

        fig3 = figura_comparativa_tecnologias(df_filtrado)
        st.pyplot(fig3)
        st.download_button(
            "Descargar gráfico (PNG)",
            data=figura_a_png(fig3),
            file_name="concentrados_vs_sxew.png",
            mime="image/png",
        )
        plt.close(fig3)

    with tab4:
        st.subheader("Registros filtrados")
        tabla = df_filtrado.rename(columns={
            "Anio": "Año", "Region": "Región", "Catodos_SX_EW": "Cátodos SX-EW",
        })
        st.dataframe(tabla, use_container_width=True, hide_index=True)

        csv_bytes = tabla.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            "Descargar datos filtrados (CSV)",
            data=csv_bytes,
            file_name=f"cobre_regional_{rango_anios[0]}_{rango_anios[1]}.csv",
            mime="text/csv",
        )


if __name__ == "__main__":
    main()
