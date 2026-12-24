"""Builds the site from invented texts, episodes and photographs, and checks the result."""
import datetime as dt
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import build  # noqa: E402


class Build(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        for f in ("site.yml", "software.yml"):
            shutil.copy(HERE / f, self.dir)
        shutil.copytree(HERE / "static", self.dir / "static")
        for f in ("posts", "podcast/audio", "photos/autumn", "guides/diagrams"):
            (self.dir / f).mkdir(parents=True)
        build.ROOT = self.dir

    def tearDown(self):
        shutil.rmtree(self.dir)

    def make(self):
        build.build(self.dir / "_site")
        return self.dir / "_site"

    def post(self, name, head, body="Text."):
        (self.dir / "posts" / name).write_text(f"---\n{head}\n---\n{body}\n", encoding="utf-8")

    def test_empty_site_has_every_page(self):
        out = self.make()
        for p in ("index.html", "writing/index.html", "software/index.html", "podcast/index.html", "gallery/index.html", "404.html", "feed.xml", "sitemap.xml", "robots.txt"):
            self.assertTrue((out / p).exists(), p)

    def test_new_style_has_a_new_address(self):
        find = lambda: re.search(r'static/style\.css\?v=\w{8}', (self.make() / "index.html").read_text(encoding="utf-8"))[0]
        old = find()
        self.assertEqual(old, find())
        with open(self.dir / "static/style.css", "a") as f:
            f.write("/* new */")
        self.assertNotEqual(old, find())

    def test_text_with_formulas(self):
        self.post("2027-01-31-first.md", "title: A & B\ntopic: Mathematics", "Let $a_1 * b_1 * c_1 < 2$ and `$x$`.\n\n$$\\pi_*(x) \\\\ y_1$$\n\n![p](pic.jpg) It costs $5 and $6.")
        Image.new("RGB", (20, 20)).save(self.dir / "posts/pic.jpg")
        page = (self.make() / "writing/first/index.html").read_text()
        for s in ("$a_1 * b_1 * c_1 &lt; 2$", "<code>$x$</code>", "$$\\pi_*(x) \\\\ y_1$$", 'src="../files/pic.jpg"', "A &amp; B", "katex", "costs $5 and $6"):
            self.assertIn(s, page)

    def test_guides(self):
        (self.dir / "guides.yml").write_text("- title: First steps\n  text: Begin.\n  guides: [one, two]\n")
        (self.dir / "guides/one.md").write_text("---\ntitle: One\ndescription: First.\ndiagram: d.svg\n---\n\nSee [two](../two/).\n\n## Do {#do}\n\n- [ ] A **task**\n- [ ] Another\n")
        with self.assertRaisesRegex(ValueError, "d.svg"):
            self.make()
        (self.dir / "guides/diagrams/d.svg").write_text("<svg/>")
        with self.assertRaisesRegex(ValueError, "guides/two.md"):
            self.make()
        (self.dir / "guides/two.md").write_text("---\ntitle: Two\ndescription: Second.\n---\n\nText.\n")
        out = self.make()
        page = (out / "guides/one/index.html").read_text()
        self.assertEqual(page.count('type="checkbox"'), 2)
        for s in ('<a href="#do">Do</a>', "A <strong>task</strong></span></label>", '"@type": "Article"', 'href="../two/"'):
            self.assertIn(s, page)
        self.assertIn("guides/two/</loc>", (out / "sitemap.xml").read_text())
        (self.dir / "guides/three.md").write_text("---\ntitle: Three\ndescription: Third.\n---\n\nText.\n")
        with self.assertRaisesRegex(ValueError, "three"):
            self.make()

    def test_draft_is_not_published(self):
        self.post("2027-01-31-first.md", "title: Secret\ndraft: true")
        self.assertNotIn("Secret", (self.make() / "writing/index.html").read_text())

    def test_wrong_name_is_explained(self):
        self.post("my text.md", "title: A")
        with self.assertRaisesRegex(ValueError, "2027-01-31"):
            self.make()

    def test_photograph(self):
        ex = Image.Exif()
        ex.get_ifd(0x8769)[0x9003] = "2026:10:12 10:00:00"
        ex.get_ifd(0x8825)[1] = "N"
        ex[0x0112] = 6
        Image.new("RGB", (3000, 2000), "orange").save(self.dir / "photos/autumn/Mont Bellevue 2.jpg", exif=ex)
        out = self.make()
        with Image.open(out / "photos/autumn-mont-bellevue-2-jpg-large.jpg") as f:
            im = f.copy()
        self.assertEqual(im.size, (1333, 2000))
        self.assertFalse(im.getexif())
        self.assertIn('data-note="Mont Bellevue, October 2026"', (out / "gallery/index.html").read_text())

    def test_captions_and_seasons(self):
        self.assertEqual([build.caption_of(s) for s in ("IMG_1234", "Lac-des-Nations_3", "2026-12-20 Marais", "DSC00012", "P1010203")], ["", "Lac des Nations", "Marais", "", ""])
        self.assertEqual([build.season_of(dt.date(2026, m, 1)) for m in (1, 4, 7, 10, 12)], ["winter", "spring", "summer", "autumn", "winter"])

    def test_episode_and_feed(self):
        (self.dir / "podcast/one.md").write_text("---\ntitle: One\ndate: 2027-02-01\naudio: audio/one.mp3\nminutes: 3\n---\nNotes.\n")
        with self.assertRaisesRegex(ValueError, "does not exist"):
            self.make()
        (self.dir / "podcast/audio/one.mp3").write_bytes(b"x" * 10)
        feed = (self.make() / "podcast/feed.xml").read_text()
        self.assertIn('length="10" type="audio/mpeg"', feed)
        self.assertIn("<itunes:duration>180<", feed)


if __name__ == "__main__":
    unittest.main()
