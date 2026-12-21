"""Pruebas unitarias basicas de limpieza, calculo y graficos (sin depender de red)."""

import unittest
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from api_cobre import (
    ErrorAPICobre,
    calcular_resumen_kpis,
    normalizar_dataframe,
    variacion_entre_extremos,
)
from graficos import (
    figura_a_png,
    figura_comparativa_tecnologias,
    figura_evolucion_anual,
    figura_ranking_regional,
)


class TestProyectoCobre(unittest.TestCase):
    def setUp(self):
        self.crudo = pd.DataFrame([
            {"Año": "2010", "Región": "Antofagasta", "Concentrados": "1287,4", "Cátodos SX-EW": "1658,3"},
            {"Año": "2018", "Región": "Antofagasta", "Concentrados": "1835.0", "Cátodos SX-EW": "1316.0"},
            {"Año": "2018", "Región": "Arica y Parinacota", "Concentrados": "0", "Cátodos SX-EW": "0"},
        ])

    def test_normalizacion_y_total(self):
        df = normalizar_dataframe(self.crudo)
        self.assertEqual(list(df.columns), ["Anio", "Region", "Concentrados", "Catodos_SX_EW", "Total"])
        self.assertEqual(len(df), 3)
        fila_2018 = df[(df["Anio"] == 2018) & (df["Region"] == "Antofagasta")].iloc[0]
        self.assertAlmostEqual(fila_2018["Total"], 3151.0, places=2)

    def test_kpis_y_variacion(self):
        df = normalizar_dataframe(self.crudo)
        kpis = calcular_resumen_kpis(df, "Total")
        self.assertEqual(kpis["region_lider"], "Antofagasta")
        self.assertEqual(kpis["anio_peak"], 2018)
        var = variacion_entre_extremos(df, "Total")
        self.assertIsNotNone(var)
        self.assertAlmostEqual(var, (3151.0 - 2945.7) / 2945.7 * 100.0, places=1)

    def test_dato_vacio_no_es_cero(self):
        crudo = self.crudo.copy()
        crudo.loc[0, "Concentrados"] = ""
        df = normalizar_dataframe(crudo)
        fila = df[df["Anio"] == 2010].iloc[0]
        self.assertTrue(pd.isna(fila["Concentrados"]))
        self.assertAlmostEqual(fila["Total"], 1658.3, places=2)

    def test_columnas_invalidas(self):
        with self.assertRaises(ErrorAPICobre):
            normalizar_dataframe(pd.DataFrame([{"foo": 1, "bar": 2}]))

    def test_generacion_figuras(self):
        df = normalizar_dataframe(self.crudo)
        for fig in [
            figura_evolucion_anual(df, "Total", "Total"),
            figura_ranking_regional(df, "Total", "Total"),
            figura_comparativa_tecnologias(df),
        ]:
            png = figura_a_png(fig)
            self.assertTrue(len(png) > 5000)
            plt.close(fig)


if __name__ == "__main__":
    unittest.main()
