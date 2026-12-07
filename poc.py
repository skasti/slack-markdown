"""Pure experiment logic, with no Slack or environment dependencies."""

MIXED = "render_markdown_poc"
CONTROL = "rich_text_control"
DEFAULT_IMAGE_URL = "https://api.slack.com/img/blocks/bkb_template_images/notifications.png"


def rich_text(text):
    return {
        "type": "rich_text",
        "elements": [
            {"type": "rich_text_section", "elements": [{"type": "text", "text": text}]}
        ],
    }


def build_update(payload, user_id, team_id, image_url=DEFAULT_IMAGE_URL):
    """Build chat.update arguments, or reject before any write."""
    if payload.get("type") != "message_action":
        raise ValueError("Not a message shortcut.")
    if (payload.get("team") or {}).get("id") != team_id:
        raise ValueError("Not the configured workspace.")
    if (payload.get("user") or {}).get("id") != user_id:
        raise ValueError("Only the configured user may run this experiment.")
    message = payload.get("message") or {}
    if message.get("user") != user_id:
        raise ValueError("Only your own messages can be updated.")
    if message.get("type") != "message" or message.get("subtype") or message.get("bot_id"):
        raise ValueError("Select an ordinary user-written test message.")
    channel = (payload.get("channel") or {}).get("id")
    ts = message.get("ts")
    if not channel or not ts:
        raise ValueError("Missing channel or message timestamp.")

    callback = payload.get("callback_id")
    if callback == MIXED:
        before = "Markdown PoC: text before image."
        after = "Markdown PoC: text after image."
        blocks = [
            rich_text(before),
            {"type": "image", "image_url": image_url, "alt_text": "PoC sample image"},
            rich_text(after),
        ]
        text = before + " [PoC sample image] " + after
    elif callback == CONTROL:
        text = "Markdown PoC: rich text control."
        blocks = [rich_text(text)]
    else:
        raise ValueError("Unknown shortcut.")

    return {"channel": channel, "ts": ts, "text": text, "blocks": blocks}
