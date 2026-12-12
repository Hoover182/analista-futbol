"""fusionar_sin_perder: una fila re-descargada sin stats no pisa las ya guardadas
(corridas del cron del 08, 10, 11 y 12/12/2026 frenadas por verificar_descarga)."""
import os
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import api_to_csv as A  # noqa: E402
from verificar_descarga import problemas  # noqa: E402


def fila(fid, estado="FT", corners=5, tiros=12, goles=1, arbitro="X"):
    return {"fixture_id": fid, "estado": estado, "goles_local": goles, "goles_visitante": 0,
            "corners_local": corners, "corners_visitante": corners,
            "tiros_total_local": tiros, "tiros_total_visitante": tiros, "arbitro": arbitro}


class Fusion(unittest.TestCase):
    def setUp(self):
        self.viejo = pd.DataFrame([fila(1.0), fila(2.0), fila(3.0, estado="NS", corners=None, tiros=None, goles=None)])

    def test_stats_vacias_no_pisan(self):
        nuevo = pd.DataFrame([fila(1, corners=None, tiros=None)])
        df, prot = A.fusionar_sin_perder(self.viejo, nuevo)
        r = df.set_index("fixture_id").loc[1]
        self.assertEqual((r["corners_local"], r["tiros_total_visitante"]), (5, 12))
        self.assertEqual(prot, [1])
        self.assertEqual(len(df), 3)
        self.assertEqual(problemas(self.viejo, df), [])

    def test_valor_nuevo_gana(self):
        nuevo = pd.DataFrame([fila(1, corners=7, tiros=None)])
        df, prot = A.fusionar_sin_perder(self.viejo, nuevo)
        r = df.set_index("fixture_id").loc[1]
        self.assertEqual((r["corners_local"], r["tiros_total_local"]), (7, 12))

    def test_ns_que_termina_toma_lo_nuevo(self):
        nuevo = pd.DataFrame([fila(3, estado="FT", corners=4, tiros=9, goles=2)])
        df, prot = A.fusionar_sin_perder(self.viejo, nuevo)
        r = df.set_index("fixture_id").loc[3]
        self.assertEqual((r["estado"], r["corners_local"], r["goles_local"]), ("FT", 4, 2))
        self.assertEqual(prot, [])

    def test_ns_sin_stats_no_se_rellena(self):
        # el partido 3 era NS: nada que conservar aunque vuelva FT sin stats
        nuevo = pd.DataFrame([fila(3, estado="FT", corners=None, tiros=None, goles=0)])
        df, _ = A.fusionar_sin_perder(self.viejo, nuevo)
        self.assertTrue(np.isnan(float(df.set_index("fixture_id").loc[3, "corners_local"])))

    def test_partido_nuevo_se_agrega(self):
        df, prot = A.fusionar_sin_perder(self.viejo, pd.DataFrame([fila(9)]))
        self.assertEqual(sorted(df["fixture_id"].astype(int)), [1, 2, 3, 9])

    def test_sin_fusion_el_control_frena(self):
        # lo que pasaba antes: concat + keep="last" pierde las stats
        viejo = pd.DataFrame([fila(float(i)) for i in range(1, 6)])
        nuevo = pd.DataFrame([fila(i, corners=None, tiros=None) for i in range(1, 6)])
        antes = pd.concat([viejo, nuevo]).drop_duplicates("fixture_id", keep="last")
        self.assertTrue(problemas(viejo, antes))
        df, prot = A.fusionar_sin_perder(viejo, nuevo)
        self.assertEqual(problemas(viejo, df), [])
        self.assertEqual(len(prot), 5)


if __name__ == "__main__":
    unittest.main()
