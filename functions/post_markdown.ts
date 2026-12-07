import { DefineFunction, Schema, SlackFunction } from "deno-slack-sdk/mod.ts";
import { MarkdownError, renderMarkdown } from "../lib/markdown_render.ts";

export const PostMarkdown = DefineFunction({
  callback_id: "post_markdown",
  title: "Post Markdown",
  description: "Convert Markdown into native Slack blocks and send one message.",
  source_file: "functions/post_markdown.ts",
  input_parameters: {
    properties: {
      markdown: { type: Schema.types.string },
      channel: { type: Schema.slack.types.channel_id },
      user: { type: Schema.slack.types.user_id },
    },
    required: ["markdown", "channel", "user"],
  },
  output_parameters: {
    properties: {},
    required: [],
  },
});

export default SlackFunction(PostMarkdown, async ({ inputs, client }) => {
  let rendered: ReturnType<typeof renderMarkdown>;
  try {
    rendered = renderMarkdown(inputs.markdown);
  } catch (error) {
    return { error: error instanceof MarkdownError ? error.message : "Markdown conversion failed. Nothing was sent." };
  }

  try {
    // The actor comes from the Slack trigger, not a form field. Do not log profiles or Markdown.
    const profile = await client.users.info({ user: inputs.user });
    if (!profile.ok || !profile.user) return { error: "Could not identify the author. Nothing was sent." };
    const user = profile.user;
    const name = user.profile?.display_name || user.real_name || user.name || "Slack user";
    const icon = user.profile?.image_48;
    const payload = {
      channel: inputs.channel,
      ...rendered,
      // Retain explicit attribution: Slack still owns the message as an app post.
      username: name + " via Slack Markdown",
      ...(icon ? { icon_url: icon } : {}),
      mrkdwn: false,
      unfurl_links: false,
      unfurl_media: false,
    };
    const result = await client.chat.postMessage(payload as Parameters<typeof client.chat.postMessage>[0]);
    if (!result.ok) return { error: "Slack rejected the message. Check channel access and app permissions." };
    return { outputs: {} };
  } catch {
    // The outcome of a failed transport call may be unknown; do not automatically retry.
    return { error: "Could not confirm that the message was sent. Check the selected channel before retrying." };
  }
});
