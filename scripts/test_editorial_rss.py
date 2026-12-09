import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from xml.etree import ElementTree as ET
from generate_editorial_rss import BASE, NS, as_date, build

class FeedTests(unittest.TestCase):
    def test_selection_and_xml(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            def page(name, published, extra="", canonical=None):
                schema = {"@type":"Article", "headline":"Liderança & carreira", "description":"A < B",
                          "datePublished": published, "author":{"name":"Equipe YOUP"},
                          "image":"https://example.org/image.jpg"}
                (root/name).write_text('<html><head><link rel="canonical" href="'+(canonical or BASE+name)+'">'+extra+
                    '<script type="application/ld+json">'+json.dumps(schema)+'</script></head></html>', encoding="utf-8")
            page("artigo-antigo.html", "2026-12-08")
            page("coluna-existente.html", "2026-12-09")
            page("materia-nova.html", "2026-12-09")
            page("coluna-programada.html", "2026-12-10")
            page("artigo-sem-data.html", "")
            page("artigo-privado.html", "2026-12-09", '<meta name="robots" content="noindex">')
            page("artigo-duplicado.html", "2026-12-09", canonical=BASE+"materia-nova.html")
            page("portal-do-assessorado.html", "2026-12-09")
            page("artigo-horario.html", "2026-12-09", '<script>const d = new Date("2026-12-09T18:00:00-03:00"); if (new Date() < d) { window.location.href = "/"; }</script>')
            baseline = {"coluna-existente.html", "coluna-programada.html"}
            cutoff = date(2026,12,9)
            feed, stats = build(root, as_date("2026-12-09T12:00:00-03:00"), baseline, cutoff)
            self.assertEqual(stats["included"], 1)
            xml = ET.fromstring(ET.tostring(feed.getroot()))
            entry = xml.find("channel/item")
            self.assertEqual(entry.findtext("title"), "Liderança & carreira")
            self.assertEqual(entry.findtext("description"), "A < B")
            self.assertEqual(entry.findtext("guid"), BASE+"materia-nova.html")
            self.assertEqual(entry.findtext("dc:creator", namespaces=NS), "Equipe YOUP")
            self.assertIsNotNone(entry.find("media:content", NS))
            later, stats = build(root, as_date("2026-12-10T12:00:00-03:00"), baseline, cutoff)
            self.assertEqual(stats["included"], 3)
            self.assertEqual(len({i.findtext("guid") for i in later.findall("channel/item")}), 3)

if __name__ == "__main__":
    unittest.main()
