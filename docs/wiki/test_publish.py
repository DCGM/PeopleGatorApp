"""Tests for the wiki builder: page names, link rewriting and failures."""
import tempfile
import unittest
from pathlib import Path

import publish  # unittest discover -s docs/wiki puts this directory on sys.path


class WikiTestCase(unittest.TestCase):
    """Builds a wiki from a small throwaway repository."""

    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.root = Path(self.scratch.name).resolve()
        self.wiki = self.root / "docs/wiki"
        self.saved = publish.ROOT, publish.WIKI, publish.REPOSITORY
        publish.ROOT, publish.WIKI, publish.REPOSITORY = self.root, self.wiki, "owner/repo"
        self.write("docs/wiki/Home.md", "# Home\n\nSee [the guide](../GUIDE.md).\n")
        self.write("docs/wiki/images/shot.png", "png")
        self.write("docs/GUIDE.md", "# Guide\n\n## Set up `uv`, then run!\n\nText.\n")
        self.write("docs/wiki/manual/en/start.md", "# Začínáme\n\n![Shot](../../images/shot.png)\n")
        self.write("src/app.py", "print()\n")
        self.sidebar("- [Guide](../GUIDE.md)\n- [Začínáme](manual/en/start.md)\n")

    def tearDown(self):
        publish.ROOT, publish.WIKI, publish.REPOSITORY = self.saved
        self.scratch.cleanup()

    def write(self, relative, text):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def sidebar(self, text):
        self.write("docs/wiki/_Sidebar.md", text)

    def build(self):
        out = self.root / "out"
        publish.Wiki.load().build(out)
        return out

    def assertFails(self, message):
        with self.assertRaises(publish.WikiError) as raised:
            self.build()
        self.assertIn(message, str(raised.exception))


class PageNameTests(unittest.TestCase):
    def test_titles_become_ascii_hyphenated_names(self):
        self.assertEqual(publish.page_name("Development setup"), "Development-setup")
        self.assertEqual(publish.page_name("Propojení tváří a zmínek"), "Propojeni-tvari-a-zminek")
        self.assertEqual(publish.page_name("OpenObserve RUM"), "OpenObserve-RUM")

    def test_heading_anchors_follow_github(self):
        self.assertEqual(publish.slug("Set up `uv`, then run!"), "set-up-uv-then-run")
        self.assertEqual(publish.slug("Self-contained production Compose"), "self-contained-production-compose")
        self.assertEqual(publish.slug("[Linked](x.md) heading"), "linked-heading")


class BuildTests(WikiTestCase):
    def test_sidebar_pages_are_written_under_their_titles(self):
        out = self.build()
        self.assertEqual(sorted(path.name for path in out.glob("*.md")),
                         ["Guide.md", "Home.md", "Zaciname.md", "_Sidebar.md"])
        self.assertEqual((out / "_Sidebar.md").read_text(), "- [Guide](Guide)\n- [Začínáme](Zaciname)\n")
        self.assertEqual((out / "images/shot.png").read_text(), "png")
        self.assertIn("![Shot](images/shot.png)", (out / "Zaciname.md").read_text())

    def test_links_are_rewritten_for_the_wiki(self):
        self.write("docs/GUIDE.md", "\n".join([
            "# Guide",
            "[home](wiki/Home.md) [part](GUIDE.md#guide) [self](#guide) [code](../src/app.py)",
            "[folder](../src/) [web](https://example.com/x.md) ![remote](../src/app.py)",
            "`[kept](../src/app.py)` and <a href=\"wiki/Home.md\">html</a>",
            "```sh",
            "[kept](nowhere.md)",
            "```",
        ]))
        text = (self.build() / "Guide.md").read_text()
        self.assertIn("[home](Home) [part](Guide#guide) [self](#guide)", text)
        self.assertIn("[code](https://github.com/owner/repo/blob/main/src/app.py)", text)
        self.assertIn("[folder](https://github.com/owner/repo/tree/main/src)", text)
        self.assertIn("[web](https://example.com/x.md)", text)
        self.assertIn("![remote](https://github.com/owner/repo/raw/main/src/app.py)", text)
        self.assertIn("`[kept](../src/app.py)`", text)
        self.assertIn('<a href="Home">html</a>', text)
        self.assertIn("```sh\n[kept](nowhere.md)\n```", text)

    def test_pages_from_outside_the_wiki_link_back_to_their_source(self):
        out = self.build()
        self.assertIn("[docs/GUIDE.md](https://github.com/owner/repo/blob/main/docs/GUIDE.md)",
                      (out / "Guide.md").read_text())
        self.assertNotIn("Source:", (out / "Home.md").read_text())

    def test_missing_files_fail(self):
        self.write("docs/GUIDE.md", "# Guide\n\n[gone](missing.md)\n")
        self.assertFails("docs/GUIDE.md: missing.md does not exist")

    def test_missing_anchors_fail(self):
        self.write("docs/wiki/Home.md", "# Home\n\n[guide](../GUIDE.md#nothing-here)\n")
        self.assertFails("docs/wiki/Home.md: ../GUIDE.md#nothing-here has no anchor #nothing-here")

    def test_duplicate_page_names_fail(self):
        self.write("docs/OTHER.md", "# Other\n")
        self.sidebar("- [Guide](../GUIDE.md)\n- [Guide](../OTHER.md)\n")
        self.assertFails("page name Guide is used by more than one file")

    def test_missing_sidebar_entries_fail(self):
        self.sidebar("- [Guide](../NOPE.md)\n")
        self.assertFails("_Sidebar.md: ../NOPE.md does not exist")

    def test_nothing_is_written_when_the_check_fails(self):
        self.write("docs/GUIDE.md", "# Guide\n\n[gone](missing.md)\n")
        with self.assertRaises(publish.WikiError):
            self.build()
        self.assertFalse((self.root / "out").exists())


if __name__ == "__main__":
    unittest.main()
