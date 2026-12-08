"""Coteja los índices de noticias publicados por este repositorio."""
import json
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree

NEWS = Path(__file__).resolve().parents[1] / "news"


def leer_json(ruta):
    return json.loads(ruta.read_text(encoding="utf-8"))


def enlace(valor):
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"Enlace ausente o inválido: {valor!r}")
    url = urlsplit(valor)
    if url.scheme not in {"https", "http"} or not url.hostname:
        raise ValueError(f"Enlace no absoluto: {valor!r}")
    return valor


def validar(directorio):
    feed = leer_json(directorio / "feed.json")
    rss = ElementTree.parse(directorio / "feed.xml").getroot()
    if feed.get("version") != "https://jsonfeed.org/version/1.1" or rss.tag != "rss" or rss.get("version") != "2.0":
        raise ValueError("Se esperaba JSON Feed 1.1 y RSS 2.0")
    json_urls = [enlace(item["url"]) for item in feed["items"]]
    rss_urls = [enlace(item.findtext("link")) for item in rss.findall("./channel/item")]
    if not json_urls or len(set(json_urls)) != len(json_urls) or sorted(json_urls) != sorted(rss_urls):
        raise ValueError("Los dos feeds deben identificar los mismos artículos, una vez cada uno")

    for ruta in directorio.glob("*.jsonld"):
        ficha = leer_json(ruta)
        if ficha["@type"] == "NewsArticle" and enlace(ficha["url"]) not in json_urls:
            raise ValueError(f"{ruta.name} identifica un artículo ausente de los feeds")
    for bloque in leer_json(directorio / "linkset.json")["linkset"]:
        enlace(bloque["anchor"])
        for relacion, destinos in bloque.items():
            if relacion != "anchor":
                for destino in destinos:
                    enlace(destino["href"])
    return len(json_urls)


if __name__ == "__main__":
    print(f"Artículos cotejados en ambos feeds: {validar(NEWS)}")
