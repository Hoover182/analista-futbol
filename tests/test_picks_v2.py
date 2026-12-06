import os
import sys
import unittest

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "picks_v2"))
from comun import DECISIVO, gana, prob_justa, sin_margen  # noqa: E402
from medir_clv import medir  # noqa: E402

PIN = {"Match Winner": {"Home": 2.0, "Draw": 3.6, "Away": 4.2},
       "Goals Over/Under": {"Over 2.5": 1.95, "Under 2.5": 1.95}}


class PicksV2(unittest.TestCase):
    def test_sin_margen_suma_uno(self):
        p = sin_margen([2.0, 3.6, 4.2])
        self.assertAlmostEqual(p.sum(), 1, places=6)
        self.assertTrue(p[0] > p[1] > p[2])

    def test_doble_oportunidad_desde_1x2(self):
        h, d = prob_justa(PIN, "Match Winner", "Home"), prob_justa(PIN, "Match Winner", "Draw")
        self.assertAlmostEqual(prob_justa(PIN, "Double Chance", "Home/Draw"), h + d)

    def test_totales(self):
        self.assertAlmostEqual(prob_justa(PIN, "Goals Over/Under", "Over 2.5"), 0.5)

    def test_gana(self):
        self.assertTrue(gana("Double Chance", "Draw/Away", 1, 1))
        self.assertFalse(gana("Goals Over/Under", "Over 1.5", 1, 0))
        self.assertTrue(gana("Match Winner", "Away", 0, 1))

    def test_decisivo(self):
        for r in ("Final", "Clausura - Final", "Semi-finals", "Round of 16", "Play-offs"):
            self.assertTrue(DECISIVO.search(r), r)
        for r in ("Regular Season - 15", "Clausura - 12", "League Stage - 6"):
            self.assertFalse(DECISIVO.search(r), r)

    def test_medir_clv_y_resultado(self):
        reg = pd.DataFrame([dict(fecha_registro="x", fixture_id=1, partido="A - B", mercado="Goals Over/Under",
                                 seleccion="Over 2.5", cuota_tomada=2.10, stake=1)])
        cier = pd.DataFrame([dict(fixture_id=1, casa="Pinnacle", mercado="Goals Over/Under", seleccion=s, cuota=1.95)
                             for s in ("Over 2.5", "Under 2.5")])
        part = pd.DataFrame([dict(fixture_id=1, estado="FT", goles_local=2, goles_visitante=1,
                                  goles_90_local=None, goles_90_visitante=None)])
        m = medir(reg, cier, part).iloc[0]
        self.assertAlmostEqual(m.clv, 2.10 * 0.5 - 1)
        self.assertAlmostEqual(m.ganancia, 1.10)


if __name__ == "__main__":
    unittest.main()
