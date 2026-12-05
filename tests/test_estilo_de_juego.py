import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import api_to_csv as A  # noqa: E402

RUTA = os.path.join(os.path.dirname(__file__), "datos", "fixture_forest_brighton.json")


def cargar():
    with open(RUTA, encoding="utf-8") as fh:
        return json.load(fh)


def gol(minuto, equipo, detalle="Normal Goal", extra=None):
    return {"time": {"elapsed": minuto, "extra": extra}, "team": {"name": equipo},
            "player": {"name": "X"}, "type": "Goal", "detail": detalle}


class Estilo(unittest.TestCase):
    def test_estadisticas_reales_de_la_api(self):
        f = cargar()
        e = A.extraer_estadisticas_estilo(f["statistics"], "Nottingham Forest")
        self.assertEqual(e["pases_total_local"], 359)
        self.assertEqual(e["pases_precisos_visitante"], 531)
        self.assertEqual(e["tiros_dentro_local"], 10)
        self.assertEqual(e["tiros_fuera_visitante"], 7)      # Shots off Goal
        self.assertEqual(e["tiros_bloqueados_visitante"], 8)
        self.assertEqual(e["fuera_juego_local"], 0)          # 0 real, no None

    def test_sin_stats_queda_none(self):
        e = A.extraer_estadisticas_estilo([], "X")
        self.assertTrue(all(v is None for v in e.values()))
        self.assertEqual(set(e), set(A.COLUMNAS_ESTILO))

    def test_formaciones(self):
        f = cargar()
        self.assertEqual(A.extraer_formaciones(f["lineups"], "Nottingham Forest"),
                         {"formacion_local": "3-4-2-1", "formacion_visitante": "4-2-3-1"})
        self.assertEqual(A.extraer_formaciones([], "X"),
                         {"formacion_local": None, "formacion_visitante": None})

    def test_minutos_de_gol(self):
        eventos = [gol(67, "B"), gol(12, "A"), gol(45, "A", extra=2), gol(80, "B", "Missed Penalty"),
                   gol(90, "A", "Own Goal", extra=3)]
        with mock.patch.object(A, "api_get", return_value={"response": eventos}):
            m = A.obtener_datos_mitad(1, "A", "B")
        self.assertEqual(m["minutos_goles_local"], "12;45;90")
        self.assertEqual(m["minutos_goles_visitante"], "67")
        self.assertEqual((m["goles_local_1t"], m["goles_local_2t"]), (2, 1))

    def test_construir_fila_completa(self):
        f = cargar()

        def falso(endpoint, params=None):
            return {"fixtures/statistics": {"response": f["statistics"]},
                    "fixtures/events": {"response": []},
                    "fixtures/lineups": {"response": f["lineups"]}}[endpoint]

        with mock.patch.object(A, "api_get", side_effect=falso):
            fila = A.construir_fila(f, "Premier League", pedir_formacion=True)
        self.assertEqual(fila["posesion_local"], 36)          # lo viejo sigue igual
        self.assertEqual(fila["pases_total_visitante"], 638)
        self.assertEqual(fila["formacion_local"], "3-4-2-1")
        self.assertEqual(fila["minutos_goles_local"], "")     # 0-0: sin goles, no None
        for c in A.COLUMNAS_ESTILO + A.COLUMNAS_PARTIDO_ESTILO:
            self.assertIn(c, fila)

    def test_sin_pedir_formacion_no_llama_a_lineups(self):
        f = cargar()
        pedidos = []

        def falso(endpoint, params=None):
            pedidos.append(endpoint)
            return {"response": f["statistics"] if endpoint == "fixtures/statistics" else []}

        with mock.patch.object(A, "api_get", side_effect=falso):
            fila = A.construir_fila(f, "Premier League")
        self.assertEqual(pedidos, ["fixtures/statistics", "fixtures/events"])
        self.assertIsNone(fila["formacion_local"])
        self.assertEqual(fila["pases_total_local"], 359)

    def test_partido_no_terminado_no_pide_nada(self):
        f = cargar()
        f["fixture"]["status"]["short"] = "NS"
        with mock.patch.object(A, "api_get") as g:
            fila = A.construir_fila(f, "Premier League")
        g.assert_not_called()
        self.assertIsNone(fila["formacion_local"])
        self.assertIsNone(fila["pases_total_local"])


if __name__ == "__main__":
    unittest.main()
