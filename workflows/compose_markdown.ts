import { DefineWorkflow, Schema } from "deno-slack-sdk/mod.ts";
import { PostMarkdown } from "../functions/post_markdown.ts";

const ComposeMarkdown = DefineWorkflow({
  callback_id: "compose_markdown",
  title: "Slack Markdown",
  description: "Paste Markdown and send it as a formatted Slack message.",
  input_parameters: {
    properties: {
      interactivity: { type: Schema.slack.types.interactivity },
      channel: { type: Schema.slack.types.channel_id },
      user: { type: Schema.slack.types.user_id },
    },
    required: ["interactivity", "user"],
  },
});

const form = ComposeMarkdown.addStep(Schema.slack.functions.OpenForm, {
  title: "Compose Markdown",
  description: "Send a message on your behalf via Slack Markdown.",
  interactivity: ComposeMarkdown.inputs.interactivity,
  submit_label: "Send",
  fields: {
    elements: [
      {
        name: "channel",
        title: "Send to",
        type: Schema.slack.types.channel_id,
        default: ComposeMarkdown.inputs.channel,
      },
      {
        name: "markdown",
        title: "Markdown",
        description: "Paste raw Markdown. No outer code fence needed.",
        type: Schema.types.string,
        long: true,
        minLength: 1,
        maxLength: 3000,
      },
    ],
    required: ["channel", "markdown"],
  },
});

ComposeMarkdown.addStep(PostMarkdown, {
  channel: form.outputs.fields.channel,
  markdown: form.outputs.fields.markdown,
  user: ComposeMarkdown.inputs.user,
});

export default ComposeMarkdown;
