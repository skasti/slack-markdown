# Agent guidance

Read README.md before changing this repository. The primary app is a Slack-hosted Deno SDK workflow. The previous Python Socket Mode experiment is preserved under legacy/python for reference only.

- Use the native Slack workflow and Block Kit patterns in the current code.
- Keep Markdown parsing pure and separate from Slack API calls; use markdown-it rather than a hand-written parser.
- Never log or store message content, profiles or credentials. No external runtime domains, datastores or personal OAuth tokens.
- Only send following an explicit user submission. Preserve source order and fail before posting if input cannot be rendered. Do not silently post a fallback or automatically retry an ambiguous send.
- The message is app-authored; do not imply that the app can impersonate the actual sender or edit the user's original message.
- Run `deno task check` and `deno task test` after changes. Report separately whether Slack deployment and runtime integration were verified.
