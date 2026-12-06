import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "picks_v2"))
from liquidar import liquidar  # noqa: E402
from referencia import derivadas, distribucion, grupos, justas_casa, precios_justos  # noqa: E402

FILA = {"estado": "FT", "goles_local": 2, "goles_visitante": 1, "goles_90_local": None, "goles_90_visitante": None,
        "goles_local_1t": 1, "goles_visitante_1t": 1, "corners_local": 6, "corners_visitante": 3,
        "tarjetas_local": 2, "tarjetas_visitante": 3, "tarjetas_rojas_local": 0, "tarjetas_rojas_visitante": 1}


class Liquidar(unittest.TestCase):
    def test_casos(self):
        casos = [("Match Winner", "Home", 1), ("Asian Handicap", "Home -1", 0), ("Asian Handicap", "Away -1", 0),
                 ("Asian Handicap", "Home -1.25", -0.5), ("Asian Handicap", "Home -0.75", 0.5),
                 ("Goals Over/Under", "Over 2.75", 0.5), ("Goals Over/Under", "Under 3.0", 0),
                 ("Corners Over Under", "Over 8.5", 1), ("Home Corners Over/Under", "Over 5.5", 1),
                 ("Cards Over/Under", "Under 5.5", -1), ("First Half Winner", "Draw", 1),
                 ("Second Half Winner", "Home", 1), ("Results/Both Teams Score", "Home/Yes", 1),
                 ("Corners Asian Handicap", "Away -2.5", -1), ("Home/Away", "Home", 1),
                 ("Away Team Total Cards", "Over 3.5", 1), ("Total Corners (1st Half)", "Over 4.5", None)]
        for m, s, e in casos:
            self.assertEqual(liquidar(m, s, FILA), e, (m, s))

    def test_sin_terminar(self):
        self.assertIsNone(liquidar("Match Winner", "Home", {**FILA, "estado": "NS"}))


class Referencia(unittest.TestCase):
    def test_handicap_se_agrupa_con_el_mismo_numero(self):
        g = grupos({"Home -1.5": 2.4, "Away -1.5": 1.6, "Home -1": 1.9, "Away -1": 1.95})
        self.assertEqual(sorted(sorted(x) for x in g), [["Away -1", "Home -1"], ["Away -1.5", "Home -1.5"]])

    def test_distribucion_reproduce_las_lineas(self):
        pin = {"Match Winner": {"Home": 1.55, "Draw": 4.2, "Away": 6.0},
               "Goals Over/Under": {"Over 2.5": 1.70, "Under 2.5": 2.25}}
        j = justas_casa(pin)
        d = derivadas(distribucion(j, "Match Winner", "Goals Over/Under"))
        self.assertAlmostEqual(d[("Match Winner", "Home")], j[("Match Winner", "Home")], places=2)
        self.assertAlmostEqual(d[("Goals Over/Under", "Over 2.5")], j[("Goals Over/Under", "Over 2.5")], places=2)
        self.assertAlmostEqual(d[("Both Teams Score", "Yes")] + d[("Both Teams Score", "No")], 1)

    def test_pinnacle_le_gana_al_consenso(self):
        casas = {"Pinnacle": {"Match Winner": {"Home": 2.0, "Draw": 3.5, "Away": 4.0}},
                 "Bet365": {"Match Winner": {"Home": 1.8, "Draw": 3.6, "Away": 4.5}},
                 "1xBet": {"Match Winner": {"Home": 1.85, "Draw": 3.6, "Away": 4.4}}}
        self.assertEqual(precios_justos(casas)[("Match Winner", "Home")][1], "pinnacle")


if __name__ == "__main__":
    unittest.main()
