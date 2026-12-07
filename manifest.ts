import { Manifest } from "deno-slack-sdk/mod.ts";
import ComposeMarkdown from "./workflows/compose_markdown.ts";

export default Manifest({
  name: "Slack Markdown",
  description: "Compose and send native Slack messages from Markdown.",
  icon: "assets/icon.png",
  workflows: [ComposeMarkdown],
  outgoingDomains: [],
  botScopes: [
    "commands",
    "chat:write",
    "chat:write.public",
    "chat:write.customize",
    "users:read",
  ],
});
