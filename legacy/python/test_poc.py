import copy
import unittest

from poc import CONTROL, MIXED, build_update, markdown_source

URL = "https://raw.githubusercontent.com/skasti/grbl-commander/60b647eeb7fecb0f4e35241db3429fb1b1974fbd/91/dro-disconnected/1024x720.png"
EXAMPLE = (
    "\nCompared with " + "\x60pr-assets/main/\x60" + ". Informational review images; no approval gate.\n\n"
    "### dro-disconnected — new, test-modified\n\n"
    "![dro-disconnected 1024x720](" + URL + ")\n"
)


def code_block(source):
    return {"type": "rich_text_preformatted", "elements": [{"type": "text", "text": source}]}


class TestExperiment(unittest.TestCase):
    def setUp(self):
        self.payload = {
            "type": "message_action", "callback_id": MIXED,
            "team": {"id": "T1"}, "user": {"id": "U1"},
            "channel": {"id": "C1"},
            "message": {"type": "message", "user": "U1", "ts": "123.456",
                        "text": "ignored", "blocks": [
                            {"type": "rich_text", "elements": [code_block(EXAMPLE)]}
                        ]},
        }

    def build(self):
        return build_update(self.payload, "U1", "T1")

    def test_review_example_preserves_target_and_payload(self):
        original = copy.deepcopy(self.payload)
        result = self.build()
        self.assertEqual(("C1", "123.456"), (result["channel"], result["ts"]))
        blocks = result["blocks"]
        self.assertEqual(["rich_text", "rich_text", "image"], [b["type"] for b in blocks])
        inline = blocks[0]["elements"][0]["elements"]
        self.assertEqual({"type": "text", "text": "pr-assets/main/", "style": {"code": True}}, inline[1])
        heading = blocks[1]["elements"][0]["elements"][0]
        self.assertEqual({"bold": True}, heading["style"])
        self.assertEqual("dro-disconnected — new, test-modified", heading["text"])
        self.assertEqual(URL, blocks[2]["image_url"])
        self.assertEqual("dro-disconnected 1024x720", blocks[2]["alt_text"])
        self.assertEqual(original, self.payload)

    def test_review_example_with_autolink_in_code_block(self):
        before, after = EXAMPLE.split(URL)
        parts = self.payload["message"]["blocks"][0]["elements"][0]["elements"]
        parts[:] = [
            {"type": "text", "text": before},
            {"type": "link", "url": URL},
            {"type": "text", "text": after},
        ]
        self.assertEqual(EXAMPLE, markdown_source(self.payload["message"]))
        self.assertEqual(URL, self.build()["blocks"][2]["image_url"])

    def test_link_uses_visible_text_when_present(self):
        parts = self.payload["message"]["blocks"][0]["elements"][0]["elements"]
        parts[:] = [{"type": "link", "url": "https://example.com", "text": "literal source"}]
        self.assertEqual("literal source", markdown_source(self.payload["message"]))

    def test_unknown_code_element_still_rejected(self):
        parts = self.payload["message"]["blocks"][0]["elements"][0]["elements"]
        parts.append({"type": "emoji", "name": "smile"})
        with self.assertRaises(ValueError):
            self.build()

    def test_link_without_source_rejected(self):
        parts = self.payload["message"]["blocks"][0]["elements"][0]["elements"]
        parts.append({"type": "link"})
        with self.assertRaises(ValueError):
            self.build()

    def test_legacy_control_no_longer_writes(self):
        self.payload["callback_id"] = CONTROL
        with self.assertRaises(ValueError):
            self.build()

    def test_other_actor(self):
        self.payload["user"]["id"] = "U2"
        with self.assertRaises(ValueError):
            self.build()

    def test_other_author(self):
        self.payload["message"]["user"] = "U2"
        with self.assertRaises(ValueError):
            self.build()

    def test_other_workspace(self):
        self.payload["team"]["id"] = "T2"
        with self.assertRaises(ValueError):
            self.build()

    def test_missing_target(self):
        del self.payload["message"]["ts"]
        with self.assertRaises(ValueError):
            self.build()

    def test_bot_message(self):
        self.payload["message"]["bot_id"] = "B1"
        with self.assertRaises(ValueError):
            self.build()

    def test_unknown_callback(self):
        self.payload["callback_id"] = "unknown"
        with self.assertRaises(ValueError):
            self.build()

    def test_thread_reply_uses_own_timestamp(self):
        self.payload["message"]["thread_ts"] = "111.222"
        self.assertEqual("123.456", self.build()["ts"])

    def test_reject_already_rendered(self):
        self.payload["message"]["blocks"] = self.build()["blocks"]
        with self.assertRaises(ValueError):
            self.build()

    def test_reject_multiple_code_blocks(self):
        self.payload["message"]["blocks"][0]["elements"].append(code_block("more"))
        with self.assertRaises(ValueError):
            self.build()

    def test_reject_text_outside_code(self):
        self.payload["message"]["blocks"][0]["elements"].append(
            {"type": "rich_text_section", "elements": [{"type": "text", "text": "extra"}]})
        with self.assertRaises(ValueError):
            self.build()

    def test_reject_attachments(self):
        self.payload["message"]["files"] = [{"id": "F1"}]
        with self.assertRaises(ValueError):
            self.build()

    def test_legacy_text_only_payload(self):
        del self.payload["message"]["blocks"]
        self.payload["message"]["text"] = "\x60"*3 + "\n**Bold** &amp; &lt;tag&gt;\n" + "\x60"*3
        self.assertIn("Bold &amp; &lt;tag&gt;", self.build()["text"])


if __name__ == "__main__":
    unittest.main()
