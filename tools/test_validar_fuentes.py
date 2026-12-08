import json
from pathlib import Path
import tempfile
import unittest
from urllib.parse import urljoin

from validar_fuentes import validar


class NoticiasTest(unittest.TestCase):
    def setUp(self):
        staging = tempfile.TemporaryDirectory()
        self.addCleanup(staging.cleanup)
        self.news = Path(staging.name)
        self.feed = "https://example.test/news/feed.json"
        self.articulo = "https://editor.example.test/articulo"
        self.ficha = urljoin(self.feed, "articulo.jsonld")
        self.guardar("feed.json", {"version": "https://jsonfeed.org/version/1.1", "feed_url": self.feed,
                                   "items": [{"url": self.articulo}]})
        (self.news / "feed.xml").write_text(f'<rss version="2.0"><channel><item><link>{self.articulo}</link></item></channel></rss>')
        self.guardar("articulo.jsonld", {"@type": "NewsArticle", "url": self.articulo})

    def guardar(self, nombre, valor):
        (self.news / nombre).write_text(json.dumps(valor), encoding="utf-8")

    def test_coteja_el_enlace_con_su_ficha_y_articulo(self):
        link = {"anchor": self.articulo, "describedby": [{"href": self.ficha, "type": "application/ld+json"}]}
        self.guardar("linkset.json", {"linkset": [link]})
        self.assertEqual(validar(self.news), 1)
        for bloques in ([], [dict(link, describedby=[])], [dict(link, anchor=self.articulo + "-otro")],
                        [dict(link, describedby=[{"href": urljoin(self.feed, "ausente.jsonld")}])]):
            with self.subTest(bloques=bloques), self.assertRaises(ValueError):
                self.guardar("linkset.json", {"linkset": bloques})
                validar(self.news)
