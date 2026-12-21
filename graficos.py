"""Funciones de visualización con Matplotlib para el tablero de cobre."""

import io
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick


AZUL = "#1E3A52"
COBRE = "#9A4E2E"
VERDE_AGUA = "#2A7B76"
GRIS = "#6B7280"


def formato_cl(valor, decimales=1):
    """Formatea numeros con punto de miles y coma decimal (ej. 50.312,5)."""
    txt = f"{valor:,.{decimales}f}"
    return txt.replace(",", "X").replace(".", ",").replace("X", ".")


def _aplicar_estilo_limpio(ax, eje_grilla="y"):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#4B5563")
    ax.spines["bottom"].set_color("#4B5563")
    ax.grid(axis=eje_grilla, color="#E5E7EB", linestyle="--", linewidth=0.7, zorder=0)


def figura_evolucion_anual(df, columna, etiqueta_tipo):
    """Gráfico de línea con la evolución anual agregada para la selección."""
    serie = df.groupby("Anio")[columna].sum().sort_index()
    fig, ax = plt.subplots(figsize=(8.2, 4.1))

    ax.plot(
        serie.index,
        serie.values,
        color=VERDE_AGUA,
        marker="o",
        markersize=6,
        linewidth=2.2,
        zorder=3,
    )

    margen = max(serie.values.max() * 0.14, 10)
    for anio, val in serie.items():
        ax.text(
            anio,
            val + margen * 0.25,
            formato_cl(val, 1),
            ha="center",
            va="bottom",
            fontsize=8.2,
            color="#111827",
        )

    ax.set_ylim(0, serie.values.max() + margen)
    ax.set_xticks(serie.index)
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda y, _: formato_cl(y, 0)))
    ax.set_ylabel("Miles de toneladas métricas finas (ktmf)")
    ax.set_title(f"Evolución anual · {etiqueta_tipo}", loc="left", fontweight="bold", pad=12)
    _aplicar_estilo_limpio(ax, "y")
    fig.tight_layout()
    return fig


def figura_ranking_regional(df, columna, etiqueta_tipo):
    """Barras horizontales ordenadas con etiqueta directa en todas las regiones."""
    por_region = df.groupby("Region")[columna].sum().sort_values(ascending=True)
    total = por_region.sum()

    fig, ax = plt.subplots(figsize=(8.2, max(3.8, len(por_region) * 0.48)))
    barras = ax.barh(por_region.index, por_region.values, color=COBRE, height=0.64, zorder=3)

    max_val = max(por_region.values.max(), 1.0)
    for barra, val in zip(barras, por_region.values):
        pct = (val / total * 100.0) if total > 0 else 0.0
        etiqueta = f"{formato_cl(val, 1)} ktmf ({formato_cl(pct, 1)} %)"
        ax.text(
            val + max_val * 0.015,
            barra.get_y() + barra.get_height() / 2,
            etiqueta,
            va="center",
            ha="left",
            fontsize=8.2,
            color="#111827",
        )

    ax.set_xlim(0, max_val * 1.28)
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: formato_cl(x, 0)))
    ax.set_xlabel("Miles de toneladas métricas finas (ktmf)")
    ax.set_title(
        f"Producción acumulada por región · {etiqueta_tipo}",
        loc="left",
        fontweight="bold",
        pad=12,
    )
    _aplicar_estilo_limpio(ax, "x")
    fig.tight_layout()
    return fig


def figura_comparativa_tecnologias(df):
    """Compara Concentrados vs. Catodos SX-EW a lo largo de los anios filtrados."""
    resumen = (
        df.groupby("Anio")[["Concentrados", "Catodos_SX_EW"]]
        .sum()
        .sort_index()
    )

    fig, ax = plt.subplots(figsize=(8.2, 4.1))
    ax.plot(
        resumen.index,
        resumen["Concentrados"],
        color=AZUL,
        marker="o",
        linewidth=2.2,
        label="Concentrados",
        zorder=3,
    )
    ax.plot(
        resumen.index,
        resumen["Catodos_SX_EW"],
        color=COBRE,
        marker="s",
        linewidth=2.2,
        label="Cátodos SX-EW",
        zorder=3,
    )

    # Etiquetas en el primer y último año. El desplazamiento es en puntos de
    # pantalla, así funciona igual con regiones grandes o pequeñas.
    max_y = max(resumen["Concentrados"].max(), resumen["Catodos_SX_EW"].max(), 10)
    for anio in {resumen.index[0], resumen.index[-1]}:
        vc = resumen.loc[anio, "Concentrados"]
        vs = resumen.loc[anio, "Catodos_SX_EW"]
        juntas = abs(vc - vs) < max_y * 0.12 and min(vc, vs) > max_y * 0.12
        for valor, otro, color in ((vc, vs, AZUL), (vs, vc, COBRE)):
            debajo = juntas and valor < otro
            ax.annotate(
                formato_cl(valor, 1),
                (anio, valor),
                xytext=(0, -14 if debajo else 7),
                textcoords="offset points",
                ha="center",
                fontsize=8,
                color=color,
                fontweight="bold",
            )

    ax.set_ylim(0, max_y * 1.18)
    ax.set_xticks(resumen.index)
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda y, _: formato_cl(y, 0)))
    ax.set_ylabel("Miles de toneladas métricas finas (ktmf)")
    ax.set_title("Concentrados vs. Cátodos SX-EW (ktmf)", loc="left", fontweight="bold", pad=12)
    ax.legend(frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.09))
    _aplicar_estilo_limpio(ax, "y")
    fig.tight_layout()
    return fig


def figura_a_png(fig):
    """Exporta una figura de Matplotlib a bytes PNG en alta resolucion."""
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=200, bbox_inches="tight")
    buffer.seek(0)
    return buffer.getvalue()
