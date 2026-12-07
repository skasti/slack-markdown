# Slack Markdown — archived Python PoC

This is the original single-user in-place experiment. Run commands from this directory only. The current app is documented in the repository root.

Render a Markdown code block in your own Slack message, in place. Single-user prototype using native Block Kit and Socket Mode. No source storage, database or replacement messages.

## Setup

1. Clone this repository.
2. Open https://api.slack.com/apps, select **Create New App → From an app manifest**, select your test workspace, paste the contents of `manifest.json` (JSON) and create the app.
3. Under **OAuth & Permissions**, install the app into the workspace as the user who will perform the test. Copy both the Bot User OAuth Token (`xoxb-`) and User OAuth Token (`xoxp-`).
4. Under **Basic Information → App-Level Tokens**, generate an app-level token with the `connections:write` scope (`xapp-`).
5. Copy `.env.example` to `.env` and fill in the three tokens locally. Never commit or share them. If your workspace requires admin approval, obtain it first.
6. Run:

   ```sh
   docker compose up --build
   ```

   Wait for the startup log confirming the user and bot tokens belong to the same workspace and the Socket Mode connection is established. No public endpoint is needed.

## Usage

1. Create one Slack code block in the normal message editor and paste Markdown into it. Send it (channel or thread reply).
2. Open the message's More actions menu and select **Render Markdown** (or **Render Markdown (PoC)** if using the original app manifest).
3. The app parses the code block and updates the same message using the configured user token. The result uses native rich text and separate image/table/divider blocks. Headings are bold rich text, not size-specific headings. Images need public HTTP(S) URLs. Slack retrieves images; the app does not download them.

Supported: paragraphs, headings, emphasis, bold, strikethrough, inline code, links, images between or within paragraphs, code fences, simple/nested lists, paragraph quotes, tables and dividers. Some complex nested structures (including images inside lists/quotes/tables and linked images) are rejected rather than silently discarded. Relative links are rejected. Unsupported or invalid input leaves the original message unchanged. HTML is treated as literal text. Markdown task lists are ordinary lists with literal checkbox markers.

Only a single non-empty code block is accepted. Slack can represent automatically recognized URLs as link elements even inside code blocks; their displayed text (or URL when no display text is provided) is included in the Markdown source. Already-rendered messages with other block types or attached files are rejected. No Markdown copy or undo functionality is provided; use Slack's normal editor after rendering. Test with disposable messages first.

### Upgrading from the PoC

Run `git pull --ff-only` and `docker compose up --build`. Existing tokens and callback ID still work. Optionally replace the app manifest in Slack's administration UI with the updated manifest to rename the shortcut and remove the obsolete Rich text control. The old control now does nothing except return an explanatory private message. No new scopes are required.

Only the configured user can update their own ordinary messages in the configured workspace. The app logs block types, message identifiers and result codes, not content or credentials. It acknowledges shortcuts before making API calls and never posts a replacement or deletes messages.

## Local tests

```sh
python -m unittest -v
```

Install the dependencies with `pip install -r requirements.txt` first. Tests require no Slack credentials. They cover target selection, ownership/workspace checks and block construction; they do not exercise Slack. To run the live app without Docker, install `requirements.txt`, export the environment variables from .env securely, and run `python app.py`.

## References

- [chat.update](https://docs.slack.dev/reference/methods/chat.update/) (including block_mismatch)
- [Message shortcuts](https://docs.slack.dev/interactivity/implementing-shortcuts/)
- [Socket Mode](https://docs.slack.dev/tools/bolt-python/concepts/socket-mode/)
- [Manifest](https://docs.slack.dev/reference/app-manifest/)
