import tempfile
import unittest
from datetime import date
from pathlib import Path
from xml.etree import ElementTree as ET
import generate_editorial_rss as editorial
import generate_instagram_editorial as ig

class InstagramTests(unittest.TestCase):
    def test_isolation_and_metadata(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def write(name, day, desc, custom=""):
                (root/name).write_text(f'<html><head><meta property="og:type" content="article"><meta property="og:title" content="NR-1 &amp; liderança"><meta property="og:description" content="{desc}"><meta property="og:image" content="https://example.org/a.png"><meta property="article:published_time" content="{day}"><meta name="youp:instagram-caption" content="{custom}"><link rel="canonical" href="{ig.BASE}{name}"></head></html>',encoding="utf-8")
            write("materia-ja-publicada.html","2026-12-09","Resumo anterior")
            write("materia-nova.html","2026-12-10","Resumo sobre gestão de riscos psicossociais.")
            write("materia-futura.html","2026-12-11","Resumo futuro")
            write("coluna-custom.html","2026-12-10","Resumo", "Texto editorial personalizado.")
            now=editorial.as_date("2026-12-10T12:00:00-03:00")
            src,_=editorial.build(root,now,{"materia-ja-publicada.html"},date(2026,12,9))
            original=ET.tostring(src.getroot())
            feed=ig.make_feed(root,src)
            self.assertEqual(original,ET.tostring(src.getroot()))
            items=feed.findall("channel/item")
            self.assertEqual(len(items),2)
            for item in items:
                text=item.findtext("description")
                self.assertIn(ig.BRAND,text)
                self.assertIn("Link na bio",text)
                self.assertNotIn("https://",text)
                self.assertLessEqual(len(text),1200)
                self.assertEqual(item.findtext("guid"),item.findtext("link"))
                self.assertIsNotNone(item.find("media:content",ig.NS))
            custom=next(i for i in items if "coluna-custom" in i.findtext("link"))
            self.assertIn("Texto editorial personalizado.",custom.findtext("description"))
            normal=next(i for i in items if "materia-nova" in i.findtext("link"))
            self.assertGreater(len(normal.findtext("description")),600)
            all_items,_=editorial.build(root,now,set(),date(1900,1,1))
            initial=ig.add_initial_articles(src,all_items,("materia-ja-publicada.html","materia-nova.html","materia-futura.html"))
            initial_links=[i.findtext("link") for i in initial.findall("channel/item")]
            self.assertEqual(len(initial_links),3)
            self.assertEqual(len(set(initial_links)),3)
            self.assertIn(ig.BASE+"materia-ja-publicada.html",initial_links)
            self.assertNotIn(ig.BASE+"materia-futura.html",initial_links)
            self.assertEqual(original,ET.tostring(src.getroot()))
            self.assertEqual(initial_links,[i.findtext("link") for i in ig.add_initial_articles(initial,all_items,("materia-ja-publicada.html",)).findall("channel/item")])
            page=ig.bio_page(all_items)
            self.assertIn("materia-ja-publicada.html?utm_source=instagram",page)
            self.assertIn("materia-nova.html?utm_source=instagram",page)
            self.assertNotIn("materia-futura.html",page)
            self.assertIn("NR-1 &amp; liderança",page)
            self.assertIn(ig.BRAND,page)

if __name__=="__main__": unittest.main()
