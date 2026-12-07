"""Local single-user Slack Socket Mode experiment."""
import logging
import os

from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from poc import CONTROL, MIXED, build_update

log = logging.getLogger("markdown-poc")


def required_token(name, prefix):
    value = os.environ.get(name, "").strip()
    if not value.startswith(prefix):
        raise SystemExit(f"Set {name} to a {prefix} token in your local environment.")
    return value


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    app_token = required_token("SLACK_APP_TOKEN", "xapp-")
    bot_token = required_token("SLACK_BOT_TOKEN", "xoxb-")
    user_token = required_token("SLACK_USER_TOKEN", "xoxp-")

    user_client = WebClient(token=user_token)
    bot_client = WebClient(token=bot_token)
    try:
        user_auth = user_client.auth_test()
        bot_auth = bot_client.auth_test()
    except SlackApiError as error:
        raise SystemExit(f"Slack auth.test failed: {error.response.get('error')}") from None
    user_id = user_auth.get("user_id")
    team_id = user_auth.get("team_id")
    if not user_id or not team_id or team_id != bot_auth.get("team_id"):
        raise SystemExit("User and bot tokens must belong to the same workspace.")

    app = App(token=bot_token)

    def feedback(respond, text):
        try:
            respond(text=text, response_type="ephemeral", replace_original=False)
        except Exception as error:
            log.warning("Ephemeral feedback failed (%s); inspect logs.", type(error).__name__)

    @app.shortcut(MIXED)
    @app.shortcut(CONTROL)
    def run_experiment(ack, shortcut, respond):
        ack()
        try:
            update = build_update(shortcut, user_id, team_id)
        except ValueError as error:
            log.info("Rejected shortcut: %s", error)
            feedback(respond, str(error))
            return

        except Exception as error:
            log.warning("Markdown conversion failed (%s)", type(error).__name__)
            feedback(respond, "Markdown conversion failed. Original message unchanged.")
            return

        original_types = [b.get("type") for b in shortcut["message"].get("blocks", [])]
        requested_types = [b["type"] for b in update["blocks"]]
        log.info("chat.update channel=%s ts=%s original=%s requested=%s",
                 update["channel"], update["ts"], original_types, requested_types)
        try:
            result = user_client.chat_update(**update)
        except SlackApiError as error:
            code = error.response.get("error", "unknown_error")
            log.info("chat.update rejected: %s", code)
            feedback(respond, f"Slack rejected chat.update: {code}. No fallback posted.")
            return
        except Exception as error:
            log.warning("chat.update outcome unknown (%s)", type(error).__name__)
            feedback(respond, "Update outcome unknown. Inspect the original message; no fallback posted.")
            return

        returned = result.get("message") or {}
        returned_types = [b.get("type") for b in returned.get("blocks", [])]
        log.info("chat.update accepted channel=%s ts=%s author=%s blocks=%s",
                 result.get("channel"), result.get("ts"), returned.get("user"), returned_types)
        feedback(respond, "Markdown rendered.")

    log.info("User and bot authenticated in the same workspace. Starting Socket Mode.")
    SocketModeHandler(app, app_token).start()


if __name__ == "__main__":
    main()
