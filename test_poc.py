import copy
import unittest

from poc import CONTROL, MIXED, DEFAULT_IMAGE_URL, build_update


class TestExperiment(unittest.TestCase):
    def setUp(self):
        self.payload = {
            "type": "message_action", "callback_id": MIXED,
            "team": {"id": "T1"}, "user": {"id": "U1"},
            "channel": {"id": "C1"},
            "message": {"type": "message", "user": "U1", "ts": "123.456", "text": "test"},
        }

    def build(self):
        return build_update(self.payload, "U1", "T1")

    def test_mixed_preserves_target_and_does_not_mutate_payload(self):
        original = copy.deepcopy(self.payload)
        result = self.build()
        self.assertEqual(("C1", "123.456"), (result["channel"], result["ts"]))
        self.assertEqual(["rich_text", "image", "rich_text"], [b["type"] for b in result["blocks"]])
        self.assertEqual(DEFAULT_IMAGE_URL, result["blocks"][1]["image_url"])
        self.assertEqual(original, self.payload)

    def test_control_only_rich_text(self):
        self.payload["callback_id"] = CONTROL
        self.assertEqual(["rich_text"], [b["type"] for b in self.build()["blocks"]])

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


if __name__ == "__main__":
    unittest.main()
