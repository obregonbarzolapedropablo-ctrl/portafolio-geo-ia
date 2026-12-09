"""Comprueba los tres proyectos sin conexión a internet.  Uso: python pruebas.py"""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent
for carpeta in ("auditor-geo", "asistente-documentos", "revisor-seguridad"):
    sys.path.insert(0, str(RAIZ / carpeta))

import asistente
import auditor
import cabeceras


def nota(nombre):
    return sum(ok for ok, _, _ in auditor.auditar(*auditor.leer(str(RAIZ / "auditor-geo" / "ejemplo" / nombre))))


class Pruebas(unittest.TestCase):
    def test_auditor_antes_y_despues(self):
        self.assertEqual(nota("antes"), 0)
        self.assertEqual(nota("despues"), 8)

    def test_asistente_responde_y_cita(self):
        archivo, texto = asistente.responder("¿Cuánto tarda el envío?", asistente.cargar())
        self.assertEqual(archivo, "tienda-ejemplo.txt")
        self.assertIn("2 a 4 días", texto)
        self.assertIn("30 días", asistente.responder("¿Puedo devolver un producto?", asistente.cargar())[1])

    def test_asistente_no_inventa(self):
        self.assertIsNone(asistente.responder("¿Venden seguros de coche?", asistente.cargar()))

    def test_cabeceras(self):
        self.assertEqual(sum(ok for ok, _, _ in cabeceras.revisar({})), 0)
        completas = {
            "Strict-Transport-Security": "max-age=1",
            "Content-Security-Policy": "frame-ancestors 'none'",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
        }
        self.assertEqual(sum(ok for ok, _, _ in cabeceras.revisar(completas)), 5)


if __name__ == "__main__":
    unittest.main()
