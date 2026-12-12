import os, tempfile, unittest
from build_site import build

class BuildSiteTests(unittest.TestCase):
    def test_wraps_page_and_copies_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, data, out = (os.path.join(tmp, n) for n in ("p.html", "n.json", "out"))
            open(src, "w", encoding="utf-8").write("<title>T</title><main>x</main>")
            open(data, "w", encoding="utf-8").write('{"items": []}')
            build(src, data, out)
            html = open(os.path.join(out, "index.html"), encoding="utf-8").read()
            self.assertTrue(html.startswith("<!DOCTYPE html>"))
            self.assertIn('<html lang="bg">', html)
            self.assertIn('content="noindex"', html)
            self.assertIn("<main>x</main>", html)
            self.assertEqual(open(os.path.join(out, "data.json"), encoding="utf-8").read(), '{"items": []}')

if __name__ == "__main__":
    unittest.main()
