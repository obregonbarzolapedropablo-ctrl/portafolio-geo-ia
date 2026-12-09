"""Revisor de cabeceras de seguridad de una web (una sola petición normal, sin pruebas intrusivas).

Úsalo en webs propias o con permiso.

Uso:
    python cabeceras.py https://tu-web.com
"""
import sys
import urllib.error
import urllib.request


def revisar(cabeceras):
    """Recibe un diccionario de cabeceras y devuelve (correcto, nombre, para qué sirve)."""
    c = {nombre.lower(): valor.lower() for nombre, valor in cabeceras.items()}
    csp = c.get("content-security-policy", "")
    return [
        ("strict-transport-security" in c, "Strict-Transport-Security", "obliga a usar HTTPS"),
        (bool(csp), "Content-Security-Policy", "limita qué código puede cargar la página"),
        (c.get("x-content-type-options") == "nosniff", "X-Content-Type-Options", "evita que se adivine el tipo de archivo"),
        ("x-frame-options" in c or "frame-ancestors" in csp, "Protección contra marcos", "evita que incrusten la web para engañar con clics"),
        ("referrer-policy" in c, "Referrer-Policy", "controla qué dirección se comparte al salir"),
    ]


def main():
    if len(sys.argv) != 2 or not sys.argv[1].startswith(("http://", "https://")):
        sys.exit(__doc__)
    pedido = urllib.request.Request(sys.argv[1], headers={"User-Agent": "RevisorCabeceras/1.0"})
    try:
        with urllib.request.urlopen(pedido, timeout=20) as respuesta:
            resultados = revisar(dict(respuesta.headers.items()))
    except (urllib.error.URLError, OSError, ValueError) as error:
        sys.exit(f"No se pudo leer la web: {error}")
    for ok, nombre, para_que in resultados:
        print(f"  {'[OK]   ' if ok else '[FALTA]'} {nombre}: {para_que}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
