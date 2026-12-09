"""Auditor GEO: revisa si una web está preparada para que la IA la lea y la entienda.

Uso:
    python auditor.py https://tu-web.com
    python auditor.py ejemplo/antes        (carpeta local con index.html)
"""
import json
import sys
import urllib.error
import urllib.request
import urllib.robotparser
from html.parser import HTMLParser
from pathlib import Path

BOTS_IA = ["OAI-SearchBot", "GPTBot", "Claude-SearchBot", "ClaudeBot", "PerplexityBot", "Google-Extended"]


class Pagina(HTMLParser):
    def __init__(self):
        super().__init__()
        self.titulo = ""
        self.descripcion = ""
        self.h1 = 0
        self.bloques_jsonld = []
        self.palabras = 0
        self._dentro = None

    def handle_starttag(self, etiqueta, atributos):
        a = dict(atributos)
        if etiqueta == "meta" and (a.get("name") or "").lower() == "description":
            self.descripcion = (a.get("content") or "").strip()
        elif etiqueta == "h1":
            self.h1 += 1
        elif etiqueta == "title":
            self._dentro = "title"
        elif etiqueta == "script":
            self._dentro = "jsonld" if a.get("type") == "application/ld+json" else "script"
            if self._dentro == "jsonld":
                self.bloques_jsonld.append("")
        elif etiqueta == "style":
            self._dentro = "style"

    def handle_endtag(self, etiqueta):
        if etiqueta in ("title", "script", "style"):
            self._dentro = None

    def handle_data(self, datos):
        if self._dentro == "title":
            self.titulo += datos.strip()
        elif self._dentro == "jsonld":
            self.bloques_jsonld[-1] += datos
        elif self._dentro is None:
            self.palabras += len(datos.split())


def tipos_jsonld(bloques):
    tipos = set()

    def recorrer(nodo):
        if isinstance(nodo, dict):
            valor = nodo.get("@type")
            if isinstance(valor, str):
                tipos.add(valor)
            elif isinstance(valor, list):
                tipos.update(v for v in valor if isinstance(v, str))
            for hijo in nodo.values():
                recorrer(hijo)
        elif isinstance(nodo, list):
            for hijo in nodo:
                recorrer(hijo)

    for bloque in bloques:
        try:
            recorrer(json.loads(bloque))
        except json.JSONDecodeError:
            pass
    return tipos


def bots_bloqueados(robots_txt):
    reglas = urllib.robotparser.RobotFileParser()
    reglas.parse(robots_txt.splitlines())
    return [bot for bot in BOTS_IA if not reglas.can_fetch(bot, "/")]


def auditar(html, robots_txt, tiene_sitemap):
    """Devuelve una lista de (correcto, comprobación, detalle)."""
    p = Pagina()
    p.feed(html)
    tipos = tipos_jsonld(p.bloques_jsonld)
    bloqueados = bots_bloqueados(robots_txt)
    empresa = tipos & {"Organization", "LocalBusiness", "ProfessionalService", "MedicalClinic", "LegalService"}
    return [
        (not bloqueados, "Rastreadores de IA permitidos", "bloqueados: " + ", ".join(bloqueados) if bloqueados else "todos"),
        (10 <= len(p.titulo) <= 70, "Título claro", p.titulo or "falta"),
        (50 <= len(p.descripcion) <= 170, "Meta descripción", f"{len(p.descripcion)} caracteres"),
        (p.h1 == 1, "Un solo H1", f"{p.h1} encontrados"),
        (bool(empresa), "Datos estructurados de la empresa", ", ".join(sorted(empresa)) or "falta"),
        ("FAQPage" in tipos, "Preguntas frecuentes marcadas", "sí" if "FAQPage" in tipos else "no"),
        (p.palabras >= 150, "Texto suficiente en el HTML", f"{p.palabras} palabras"),
        (tiene_sitemap, "Sitemap", "encontrado" if tiene_sitemap else "falta"),
    ]


def descargar(url):
    """Texto de la URL, o None si no existe (404)."""
    pedido = urllib.request.Request(url, headers={"User-Agent": "AuditorGEO/1.0"})
    try:
        with urllib.request.urlopen(pedido, timeout=20) as respuesta:
            return respuesta.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise


def leer(origen):
    if origen.startswith(("http://", "https://")):
        base = origen.rstrip("/")
        return (descargar(base) or "", descargar(base + "/robots.txt") or "", descargar(base + "/sitemap.xml") is not None)
    carpeta = Path(origen)
    robots = carpeta / "robots.txt"
    return (
        (carpeta / "index.html").read_text(encoding="utf-8"),
        robots.read_text(encoding="utf-8") if robots.exists() else "",
        (carpeta / "sitemap.xml").exists(),
    )


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        resultados = auditar(*leer(sys.argv[1]))
    except (OSError, ValueError) as error:
        sys.exit(f"No se pudo leer la web: {error}")
    correctos = sum(ok for ok, _, _ in resultados)
    print(f"Auditoría GEO de {sys.argv[1]}: {correctos} de {len(resultados)}\n")
    for ok, nombre, detalle in resultados:
        print(f"  {'[OK]   ' if ok else '[FALTA]'} {nombre}: {detalle}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
