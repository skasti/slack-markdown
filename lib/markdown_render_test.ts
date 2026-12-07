import { assertEquals, assertThrows } from "@std/assert";
import { MarkdownError, renderMarkdown } from "./markdown_render.ts";

const url = "https://raw.githubusercontent.com/skasti/grbl-commander/60b647eeb7fecb0f4e35241db3429fb1b1974fbd/91/dro-disconnected/1024x720.png";
Deno.test("review example: inline code, heading and image", () => {
  const source = "Compared with \x60pr-assets/main/\x60. Informational review images; no approval gate.\n\n" +
    "### dro-disconnected — new, test-modified\n\n![dro-disconnected 1024x720](" + url + ")";
  const result = renderMarkdown(source);
  assertEquals(result.blocks, [
    { type: "rich_text", elements: [{ type: "rich_text_section", elements: [
      { type: "text", text: "Compared with " },
      { type: "text", text: "pr-assets/main/", style: { code: true } },
      { type: "text", text: ". Informational review images; no approval gate." },
    ] }] },
    { type: "rich_text", elements: [{ type: "rich_text_section", elements: [
      { type: "text", text: "dro-disconnected — new, test-modified", style: { bold: true } },
    ] }] },
    { type: "image", image_url: url, alt_text: "dro-disconnected 1024x720" },
  ]);
});
Deno.test("mixed content preserves ordering", () => {
  assertEquals(renderMarkdown("before ![one](https://example.com/1.png) after\n\n![two](https://example.com/2.png)\n\nend").blocks.map((b) => b.type),
    ["rich_text", "image", "rich_text", "image", "rich_text"]);
});
Deno.test("native blocks and literal code", () => {
  const fence = "\x60".repeat(3);
  assertEquals(renderMarkdown(fence + "python\nx = 1\n" + fence + "\n\n> quote\n\n---\n\n| A | B |\n|---|---|\n| 1 | 2 |").blocks.map((b) => b.type),
    ["rich_text", "rich_text", "divider", "table"]);
});
Deno.test("nested ordered list preserves offset", () => {
  assertEquals(renderMarkdown("3. first\n   - nested\n4. second").blocks, [{
    type: "rich_text", elements: [
      { type: "rich_text_list", style: "ordered", indent: 0, offset: 2, elements: [{ type: "rich_text_section", elements: [{ type: "text", text: "first" }] }] },
      { type: "rich_text_list", style: "bullet", indent: 1, elements: [{ type: "rich_text_section", elements: [{ type: "text", text: "nested" }] }] },
      { type: "rich_text_list", style: "ordered", indent: 0, offset: 3, elements: [{ type: "rich_text_section", elements: [{ type: "text", text: "second" }] }] },
    ],
  }]);
});
Deno.test("reject invalid or unsupported input", () => {
  for (const input of [" ", "![image](relative.png)", "- ![image](https://example.com/a.png)", Array(51).fill("paragraph").join("\n\n")]) {
    assertThrows(() => renderMarkdown(input), MarkdownError);
  }
});
Deno.test("fallback escapes mentions", () => {
  assertEquals(renderMarkdown("<!channel> & <tag>").text, "&lt;!channel&gt; &amp; &lt;tag&gt;");
});
