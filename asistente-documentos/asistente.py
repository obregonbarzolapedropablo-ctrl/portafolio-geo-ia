"""Asistente de documentos: busca la respuesta en los textos de una empresa y cita de dónde salió.

Si no la encuentra, lo dice en lugar de inventar.

Uso:
    python asistente.py "¿Cuánto tarda el envío?"
"""
import math
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

DOCUMENTOS = Path(__file__).parent / "documentos"
VACIAS = set("a al como con cual cuando cuanto de del donde el en es esta hay la las lo los me mi o para por "
             "que se si su sus un una unas unos y yo tiene tienen hacen puedo".split())


def palabras(texto):
    sin_tildes = unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()
    return [p.rstrip("s")[:6] for p in re.findall(r"[a-z0-9]+", sin_tildes) if p not in VACIAS]


def cargar(carpeta=DOCUMENTOS):
    fragmentos = []
    for archivo in sorted(carpeta.glob("*.txt")):
        for parrafo in archivo.read_text(encoding="utf-8").split("\n\n"):
            if parrafo.strip():
                fragmentos.append((archivo.name, parrafo.strip()))
    return fragmentos


def responder(pregunta, fragmentos):
    """Devuelve (archivo, párrafo), o None si no hay una respuesta fiable."""
    buscadas = set(palabras(pregunta))
    contados = [Counter(palabras(texto)) for _, texto in fragmentos]
    if not buscadas or not contados:
        return None
    media = sum(sum(c.values()) for c in contados) / len(contados)
    mejor, mejor_puntos = None, 0.0
    for fragmento, cuenta in zip(fragmentos, contados):
        presentes = [p for p in buscadas if p in cuenta]
        if len(presentes) / len(buscadas) < 0.5:
            continue
        puntos = 0.0
        for p in presentes:
            en_cuantos = sum(p in c for c in contados)
            rareza = math.log(1 + (len(contados) - en_cuantos + 0.5) / (en_cuantos + 0.5))
            puntos += rareza * cuenta[p] * 2.2 / (cuenta[p] + 1.2 * (0.25 + 0.75 * sum(cuenta.values()) / media))
        if puntos > mejor_puntos:
            mejor, mejor_puntos = fragmento, puntos
    return mejor


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    hallazgo = responder(sys.argv[1], cargar())
    if hallazgo is None:
        print("No encuentro eso en los documentos. Conviene preguntar a una persona del equipo.")
    else:
        print(f"{hallazgo[1]}\n\nFuente: {hallazgo[0]}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
