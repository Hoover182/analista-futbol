import os
import sys
import unittest
from unittest import mock

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import api_to_csv as A  # noqa: E402
from verificar_descarga import problemas  # noqa: E402


class Resp:
    headers = {}

    def __init__(self, status=200, cuerpo=None):
        self.status_code, self._c = status, cuerpo or {"response": [1], "errors": []}

    def json(self):
        return self._c


class Pedidos(unittest.TestCase):
    def pedir(self, respuestas):
        with mock.patch.object(A.requests, "get", side_effect=respuestas) as g, mock.patch.object(A.time, "sleep"):
            return A._get_api("http://x"), g.call_count

    def test_reintenta_429_por_status(self):
        r, n = self.pedir([Resp(429), Resp(429), Resp()])
        self.assertEqual((r.status_code, n), (200, 3))

    def test_reintenta_429_por_errors(self):
        r, n = self.pedir([Resp(200, {"errors": {"rateLimit": "x"}}), Resp()])
        self.assertEqual(n, 2)

    def test_se_rinde(self):
        r, n = self.pedir([Resp(429)] * 4)
        self.assertEqual((r.status_code, n), (429, 4))

    def test_otros_errores_no_se_reintentan(self):
        self.assertEqual(self.pedir([Resp(403)])[1], 1)


def tabla(n, tiros=10, goles=1):
    return pd.DataFrame({"fixture_id": range(n), "estado": "FT", "goles_local": goles, "goles_visitante": goles,
                         "tiros_total_local": tiros, "tiros_total_visitante": tiros})


class Control(unittest.TestCase):
    def test_igual_pasa(self):
        self.assertEqual(problemas(tabla(50), tabla(50)), [])

    def test_stats_perdidas(self):
        self.assertTrue(problemas(tabla(50), tabla(50, tiros=None)))

    def test_partidos_perdidos(self):
        self.assertTrue(problemas(tabla(50), tabla(49)))

    def test_resultado_perdido(self):
        self.assertTrue(problemas(tabla(50), tabla(50, goles=None)))


if __name__ == "__main__":
    unittest.main()
