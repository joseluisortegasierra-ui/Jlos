"""Coteja los índices de noticias publicados por este repositorio."""
import json
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlsplit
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

    base = urljoin(enlace(feed["feed_url"]), ".")
    fichas = {}
    for ruta in directorio.glob("*.jsonld"):
        ficha = leer_json(ruta)
        if ficha["@type"] == "NewsArticle":
            articulo = enlace(ficha["url"])
            if articulo not in json_urls:
                raise ValueError(f"{ruta.name} identifica un artículo ausente de los feeds")
            fichas[urljoin(base, ruta.name)] = articulo
    citadas = set()
    anclas = set()
    for bloque in leer_json(directorio / "linkset.json")["linkset"]:
        ancla = enlace(bloque["anchor"])
        anclas.add(ancla)
        for relacion, destinos in bloque.items():
            if relacion != "anchor":
                for destino in destinos:
                    href = urldefrag(enlace(destino["href"])).url
                    if relacion == "describedby" and href.startswith(base) and urlsplit(href).path.endswith(".jsonld"):
                        if fichas.get(href) != ancla:
                            raise ValueError("La ficha de noticia enlazada falta o corresponde a otro artículo")
                        citadas.add(href)
    if not set(json_urls) <= anclas or citadas != set(fichas):
        raise ValueError("El linkset ha perdido un artículo del feed o una ficha JSON-LD local")
    return len(json_urls)


if __name__ == "__main__":
    print(f"Artículos cotejados en ambos feeds: {validar(NEWS)}")
