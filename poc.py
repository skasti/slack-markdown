"""Pure message selection and update construction, independent of Slack I/O."""
import re

from markdown_render import render_markdown

MIXED = "render_markdown_poc"
CONTROL = "rich_text_control"


def preformatted_text(parts):
    """Reconstruct the visible literal source from Slack text and link elements."""
    chunks = []
    for part in parts:
        kind = part.get("type")
        if kind == "text":
            value = part.get("text")
        elif kind == "link":
            value = part.get("text", part.get("url"))
        else:
            raise ValueError("Unsupported content in the Slack code block.")
        if not isinstance(value, str):
            raise ValueError("Invalid text or link in the Slack code block.")
        chunks.append(value)
    return "".join(chunks)


def markdown_source(message):
    """Accept exactly one Slack code block; do not reinterpret already-rendered messages."""
    if message.get("files") or message.get("attachments"):
        raise ValueError("Select a message containing only one Markdown code block.")
    blocks = message.get("blocks")
    if blocks:
        code = []
        for block in blocks:
            if block.get("type") != "rich_text":
                raise ValueError("Select a message containing only one Markdown code block.")
            for element in block.get("elements", []):
                parts = element.get("elements", [])
                if element.get("type") == "rich_text_preformatted":
                    code.append(preformatted_text(parts))
                elif element.get("type") == "rich_text_section" and all(
                    p.get("type") == "text" and not p.get("text", "").strip() for p in parts
                ):
                    continue
                else:
                    raise ValueError("Select a message containing only one Markdown code block.")
        if len(code) == 1 and code[0].strip():
            return code[0]
    else:
        # Older payloads may only expose Slack mrkdwn text.
        match = re.fullmatch(r"\s*" + re.escape("\x60" * 3) + r"(.*?)" +
                             re.escape("\x60" * 3) + r"\s*", message.get("text", ""), re.S)
        if match and "\x60" * 3 not in match[1] and match[1].strip():
            return match[1].replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
    raise ValueError("Select a message containing only one non-empty Markdown code block.")


def build_update(payload, user_id, team_id):
    """Build chat.update arguments, or reject before any write."""
    if payload.get("type") != "message_action":
        raise ValueError("Not a message shortcut.")
    if (payload.get("team") or {}).get("id") != team_id:
        raise ValueError("Not the configured workspace.")
    if (payload.get("user") or {}).get("id") != user_id:
        raise ValueError("Only the configured user may render Markdown.")
    message = payload.get("message") or {}
    if message.get("user") != user_id:
        raise ValueError("Only your own messages can be updated.")
    if message.get("type") != "message" or message.get("subtype") or message.get("bot_id"):
        raise ValueError("Select an ordinary user-written message.")
    channel = (payload.get("channel") or {}).get("id")
    ts = message.get("ts")
    if not channel or not ts:
        raise ValueError("Missing channel or message timestamp.")
    if payload.get("callback_id") == CONTROL:
        raise ValueError("The control experiment is retired. Use Render Markdown instead.")
    if payload.get("callback_id") != MIXED:
        raise ValueError("Unknown shortcut.")

    summary, blocks = render_markdown(markdown_source(message))
    return {"channel": channel, "ts": ts, "text": summary, "blocks": blocks}
