# Slack Markdown PoC

A single-user experiment: can a message shortcut replace a normal Slack message with native text/image/text blocks, without creating a new message?

**Use a disposable test workspace and messages.** Both shortcuts overwrite the selected message if Slack accepts the update. No source preservation, Markdown parser, bot-post fallback, database or multi-user OAuth is implemented.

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

## Experiment

In a test channel (invite the app with `/invite @Markdown PoC` if needed), send two ordinary messages yourself, for example "PoC mixed blocks" and "PoC rich text control". Optionally add a reaction and a thread reply to the first message and copy its message link.

- On the first message, choose **More actions → Render Markdown (PoC)**. This sends rich text, an image, then rich text to `chat.update`, using the user token and original channel/timestamp. The content is deliberately hardcoded.
- On the second message, choose **More actions → Rich text control**. This sends only a rich_text block to the same API.
- Check the ephemeral feedback and container logs. On success, verify the original message link, author, reaction and thread reply are unchanged; for the mixed test, verify the image is visible between the two text blocks.

| Mixed test | Control | Interpretation |
| --- | --- | --- |
| Success, image visible | Success | In-place rendering is viable for this tested message type. |
| block_mismatch | Success | Slack rejects changing the original block types; a separate app-authored message may be needed. |
| Other API error | Any | Inspect the Slack error code and configuration before concluding. |
| Success, image absent | Any | API acceptance alone does not establish client rendering. |

Try a thread reply separately if the channel test works. To test a different publicly accessible PNG/JPEG/GIF, set `POC_IMAGE_URL` in .env.

Only the user associated with the configured user token can invoke updates, and only on their own ordinary messages in the configured workspace. The app logs block types, message identifiers and result codes, not message content or credentials. It acknowledges shortcuts before the API call, and never posts a replacement message or deletes anything.

## Local tests

```sh
python -m unittest -v
```

The unit tests require only Python 3.12+ (no Slack credentials or dependencies). They cover target selection, ownership/workspace checks and block construction; they do not exercise Slack. To run the live app without Docker, install `requirements.txt`, export the environment variables from .env securely, and run `python app.py`.

## References

- [chat.update](https://docs.slack.dev/reference/methods/chat.update/) (including block_mismatch)
- [Message shortcuts](https://docs.slack.dev/interactivity/implementing-shortcuts/)
- [Socket Mode](https://docs.slack.dev/tools/bolt-python/concepts/socket-mode/)
- [Manifest](https://docs.slack.dev/reference/app-manifest/)
