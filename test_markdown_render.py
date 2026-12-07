import unittest

from markdown_render import render_markdown


class TestMarkdown(unittest.TestCase):
    def test_images_in_order(self):
        summary, blocks = render_markdown("before ![one](https://example.com/1.png) after\n\n"
                                          "![two](https://example.com/2.png)\n\nend")
        self.assertEqual(["rich_text", "image", "rich_text", "image", "rich_text"],
                         [b["type"] for b in blocks])
        self.assertEqual(["one", "two"], [b["alt_text"] for b in blocks if b["type"] == "image"])
        self.assertIn("after", summary)

    def test_inline_styles_and_links(self):
        _, blocks = render_markdown("**bold *italic*** [link](https://example.com) ~~old~~")
        leaves = blocks[0]["elements"][0]["elements"]
        self.assertTrue(any(e.get("style") == {"bold": True, "italic": True} for e in leaves))
        self.assertTrue(any(e["type"] == "link" and e["url"] == "https://example.com" for e in leaves))
        self.assertTrue(any(e.get("style") == {"strike": True} for e in leaves))

    def test_native_blocks(self):
        fence = "\x60" * 3
        _, blocks = render_markdown(fence + "python\nx = 1\n" + fence +
                                    "\n\n> quote\n\n---\n\n| A | B |\n|---|---|\n| 1 | 2 |")
        self.assertEqual(["rich_text", "rich_text", "divider", "table"], [b["type"] for b in blocks])
        self.assertEqual("rich_text_preformatted", blocks[0]["elements"][0]["type"])
        self.assertEqual("rich_text_quote", blocks[1]["elements"][0]["type"])
        self.assertEqual(2, len(blocks[3]["rows"]))

    def test_nested_lists(self):
        _, blocks = render_markdown("3. first\n   - nested\n4. second")
        elements = blocks[0]["elements"]
        self.assertEqual([0, 1, 0], [e["indent"] for e in elements])
        self.assertEqual(2, elements[0]["offset"])
        self.assertEqual(3, elements[2]["offset"])

    def test_invalid_input_rejected(self):
        for source in (" ", "![image](relative.png)", "- ![image](https://example.com/a.png)",
                       "\n\n".join(["paragraph"] * 51)):
            with self.subTest(source=source), self.assertRaises(ValueError):
                render_markdown(source)
