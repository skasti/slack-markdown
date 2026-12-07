import { TriggerContextData, TriggerTypes } from "deno-slack-api/mod.ts";
import { Trigger } from "deno-slack-sdk/types.ts";
import ComposeMarkdown from "../workflows/compose_markdown.ts";

const trigger: Trigger<typeof ComposeMarkdown.definition> = {
  type: TriggerTypes.Shortcut,
  name: "Slack Markdown",
  description: "Compose and send a formatted Markdown message.",
  workflow: "#/workflows/compose_markdown",
  inputs: {
    interactivity: { value: TriggerContextData.Shortcut.interactivity },
    channel: { value: TriggerContextData.Shortcut.channel_id },
    user: { value: TriggerContextData.Shortcut.user_id },
  },
};

export default trigger;
