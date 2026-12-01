import os
import sys
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from aviso_renovacion import mensaje  # noqa: E402

FIN = datetime(2026, 12, 25, 16, 37, 18, tzinfo=timezone.utc)


class T(unittest.TestCase):
    def test_dias_de_aviso(self):
        # la corrida diaria real, 11:17 UTC
        avisos = []
        d = datetime(2026, 12, 2, 11, 17, tzinfo=timezone.utc)
        while d <= FIN:
            if mensaje(FIN, d):
                avisos.append(d.day)
            d += timedelta(days=1)
        self.assertEqual(avisos, [15, 18, 20, 22, 23, 24, 25])

    def test_lejos_no_avisa(self):
        self.assertIsNone(mensaje(FIN, datetime(2026, 12, 1, tzinfo=timezone.utc)))

    def test_vencido_avisa_siempre(self):
        self.assertIn("VENCIO", mensaje(FIN, FIN + timedelta(days=4)))
        self.assertIn("VENCIO", mensaje(FIN, FIN - timedelta(days=20), activo=False))


if __name__ == "__main__":
    unittest.main()
