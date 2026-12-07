# Slack Markdown

A Slack-hosted workflow that turns standard Markdown into native Block Kit and publishes a single message following explicit form submission. No server to operate, database, stored Markdown or individual OAuth tokens. The old Python Socket Mode proof of concept is preserved under [legacy/python](legacy/python/README.md), and is not used by the workflow.

## Setup (developer sandbox)

1. Install the [Slack CLI](https://docs.slack.dev/tools/slack-cli/) and [Deno](https://docs.slack.dev/tools/deno-slack-sdk/guides/installing-deno/).
2. Clone this repository (or pull the latest main). Run the following in the repository root:

   ```sh
   slack login
   deno task check
   deno task test
   slack deploy
   ```

   Complete the CLI authorization in your developer sandbox and select that workspace when prompted. Use the deployed app, not an older local Socket Mode app. No manual creation at api.slack.com/apps or .env is needed.

3. Create a link trigger for the deployed app (select the deployed app if prompted):

   ```sh
   slack trigger create --trigger-def triggers/compose_markdown.ts
   ```

   Copy the shortcut URL printed by the CLI into a test channel or add it as a channel bookmark. Clicking it opens the form. Slack also supports discovering link-trigger workflows via the slash/shortcut menu; type `/` and look for **Slack Markdown**. This is a workflow shortcut, not a reserved traditional slash command. Availability depends on trigger access and Slack client behavior.

4. Select the target channel (prefilled if available), paste raw Markdown without outer code fences, and click **Send**. Check the app has access to the selected channel; invite it to a private test channel if necessary. Use `slack trigger access --help` and the Slack UI to grant other sandbox members access if needed.

For local debugging, `slack run` uses a separate development app and needs its own trigger; stop it and deploy for genuine Slack-hosted execution. Do not test sensitive messages until the employer has approved the app and its processing.

## Behavior and limits

- Native rich text for paragraphs, bold headings, emphasis, links, inline code, code blocks, lists and quotes; separate image, table and divider blocks. Public HTTP(S) images are fetched by Slack, not by this app. No HTML execution.
- Images in lists, quotes or tables, linked images, relative links and certain complex structures are rejected rather than silently discarded. Markdown task markers remain literal. One table and at most 50 output blocks per message.
- The form sets a conservative 3,000-character input limit. No outer code fence is required.
- Messages are posted by the app; the displayed name is the initiating user's display name plus "via Slack Markdown", with their avatar if available. This does not transfer authorship or guarantee that the invoking user can edit/delete the post. Thread-specific posting is not implemented.
- The app only requests `commands`, `chat:write`, `chat:write.public` (public channels without bot membership), `chat:write.customize` (display attribution), and `users:read` (the initiating user's display name/avatar). No message-history access, email access or user OAuth tokens. The channel is chosen in a Slack form.
- No outgoing runtime domains, app-managed content logs or storage. Slack itself handles workflow execution and may retain workflow inputs, logs and messages under its own policies; this is not a guarantee of EEA-only execution or zero retention. Verify these with the employer before production use.
- npm dependencies are supported in Slack-hosted deployments in beta; verify the actual deploy, not only local execution. The pinned markdown-it dependency is resolved at build/deploy time.

## Sandbox acceptance tests

Use the GitHub screenshot review Markdown from the previous PoC; verify the inline code, heading and actual image. Also try text after the image, multiple images, a second user, a private channel where the app is invited, and invalid Markdown that must not produce a message. Verify the final sender attribution and editing behavior in Slack. Use the link if the shortcut is not discoverable in the slash menu.

## References

- [Deno SDK](https://docs.slack.dev/tools/deno-slack-sdk/)
- [Forms](https://docs.slack.dev/tools/deno-slack-sdk/guides/creating-a-form/)
- [Link triggers](https://docs.slack.dev/tools/deno-slack-sdk/guides/creating-link-triggers/)
- [Deployment](https://docs.slack.dev/tools/deno-slack-sdk/guides/deploying-to-slack/)
- [chat.postMessage](https://docs.slack.dev/reference/methods/chat.postMessage/)
