// Same CommonMark/GFM subset and native Block Kit strategy as the Python PoC.
// @deno-types="npm:@types/markdown-it@14.1.2"
import MarkdownIt from "markdown-it";

type Style = { bold?: boolean; italic?: boolean; strike?: boolean; code?: boolean };
type Leaf = { type: "text"; text: string; style?: Style } |
  { type: "link"; url: string; text: string; style?: Style };
type Section = {
  type: "rich_text_section" | "rich_text_quote" | "rich_text_preformatted";
  elements: Leaf[];
};
type List = { type: "rich_text_list"; style: "ordered" | "bullet"; indent: number; offset?: number; elements: Section[] };
type Rich = { type: "rich_text"; elements: (Section | List)[] };
type Image = { type: "image"; image_url: string; alt_text: string; title?: { type: "plain_text"; text: string } };
type Table = { type: "table"; rows: (Rich | { type: "raw_text"; text: string })[][] };
export type Block = Rich | Image | Table | { type: "divider" };

type Token = ReturnType<MarkdownIt["parse"]>[number];
type Node = { type: string; content: string; attrs: Record<string, string>; children: Node[] };
const parser = new MarkdownIt("commonmark", { html: false }).enable(["table", "strikethrough"]);

export class MarkdownError extends Error {}

function tree(tokens: Token[]): Node[] {
  const root: Node[] = [];
  const stack: Node[][] = [root];
  for (const token of tokens) {
    if (token.nesting === -1) {
      stack.pop();
      continue;
    }
    const node: Node = {
      type: token.nesting === 1 ? token.type.replace(/_open$/, "") : token.type,
      content: token.content,
      attrs: Object.fromEntries(token.attrs ?? []),
      children: token.children ? tree(token.children) : [],
    };
    stack[stack.length - 1].push(node);
    if (token.nesting === 1) stack.push(node.children);
  }
  return root;
}

function text(value: string, style: Style = {}): Leaf {
  return { type: "text", text: value, ...(Object.keys(style).length ? { style } : {}) };
}
function section(elements: Leaf[], type: Section["type"] = "rich_text_section"): Section {
  return { type, elements };
}
function rich(...elements: Rich["elements"]): Rich {
  return { type: "rich_text", elements };
}
function plain(node: Node): string {
  if (["text", "code_inline", "fence", "code_block"].includes(node.type)) return node.content;
  if (["softbreak", "hardbreak"].includes(node.type)) return "\n";
  return node.children.map(plain).join("");
}
function image(node: Node): Image {
  const url = node.attrs.src ?? "";
  let parsed: URL;
  try { parsed = new URL(url); } catch { throw new MarkdownError("Images must have a public HTTP(S) URL."); }
  if (!["http:", "https:"].includes(parsed.protocol) || !parsed.hostname) {
    throw new MarkdownError("Images must have a public HTTP(S) URL.");
  }
  const alt = plain(node) || "Image";
  const title = node.attrs.title;
  if (url.length > 3000 || alt.length > 2000 || (title?.length ?? 0) > 2000) {
    throw new MarkdownError("Image URL or alternative text exceeds Slack limits.");
  }
  return { type: "image", image_url: url, alt_text: alt,
    ...(title ? { title: { type: "plain_text", text: title } } : {}) };
}
function inline(node: Node, style: Style = {}, href?: string): (Leaf | Image)[] {
  const kind = node.type;
  if (["text", "code_inline", "softbreak", "hardbreak"].includes(kind)) {
    const value = kind === "softbreak" || kind === "hardbreak" ? "\n" : node.content;
    if (!value) return [];
    const current = kind === "code_inline" ? { ...style, code: true } : style;
    return [href ? { type: "link", url: href, text: value, ...(Object.keys(current).length ? { style: current } : {}) } : text(value, current)];
  }
  if (kind === "image") {
    if (href) throw new MarkdownError("Linked images are not supported yet.");
    return [image(node)];
  }
  if (["inline", "strong", "em", "s", "link"].includes(kind)) {
    const current = kind === "strong" ? { ...style, bold: true } :
      kind === "em" ? { ...style, italic: true } :
      kind === "s" ? { ...style, strike: true } : style;
    const target = kind === "link" ? node.attrs.href : href;
    if (target && !/^[a-z][a-z0-9+.-]*:/i.test(target)) {
      throw new MarkdownError("Relative links are not supported.");
    }
    return node.children.flatMap((child) => inline(child, current, target));
  }
  throw new MarkdownError("Unsupported inline Markdown element.");
}
function leaves(node: Node, style: Style = {}): Leaf[] {
  return inline(node, style).map((element) => {
    if (element.type === "image") throw new MarkdownError("Images in tables, lists or quotes are not supported yet.");
    return element;
  });
}
function paragraphs(node: Node): Block[] {
  const blocks: Block[] = [];
  let pending: Leaf[] = [];
  for (const element of inline(node.children[0], node.type === "heading" ? { bold: true } : {})) {
    if (element.type === "image") {
      if (pending.length) blocks.push(rich(section(pending)));
      pending = [];
      blocks.push(element);
    } else pending.push(element);
  }
  if (pending.length) blocks.push(rich(section(pending)));
  return blocks;
}
function lists(node: Node, indent = 0): List[] {
  if (indent > 8) throw new MarkdownError("List nesting exceeds Slack limits.");
  const style = node.type === "ordered_list" ? "ordered" : "bullet";
  let number = Number(node.attrs.start ?? 1);
  const result: List[] = [];
  for (const item of node.children) {
    const first = item.children[0];
    if (first?.type !== "paragraph") throw new MarkdownError("Unsupported list item structure.");
    const parts = leaves(first.children[0]);
    const nested: Node[] = [];
    for (const child of item.children.slice(1)) {
      if (["bullet_list", "ordered_list"].includes(child.type)) nested.push(child);
      else if (child.type === "paragraph" && !nested.length) parts.push(text("\n\n"), ...leaves(child.children[0]));
      else throw new MarkdownError("Unsupported content in a list item.");
    }
    result.push({
      type: "rich_text_list", style, indent,
      ...(style === "ordered" ? { offset: number - 1 } : {}),
      elements: [section(parts.length ? parts : [text(" ")])],
    });
    for (const child of nested) result.push(...lists(child, indent + 1));
    number++;
  }
  return result;
}
function table(node: Node): Table {
  const rows = node.children.flatMap((group) => group.children.map((row) => row.children.map((cell) => {
    const elements = leaves(cell.children[0], cell.type === "th" ? { bold: true } : {});
    return elements.length ? rich(section(elements)) : { type: "raw_text" as const, text: "" };
  })));
  if (rows.length > 100 || rows.some((row) => row.length > 20)) throw new MarkdownError("Table exceeds Slack limits.");
  return { type: "table", rows };
}
function renderNode(node: Node): Block[] {
  switch (node.type) {
    case "paragraph":
    case "heading": return paragraphs(node);
    case "fence":
    case "code_block": return [rich(section([text(node.content || " ")], "rich_text_preformatted"))];
    case "hr": return [{ type: "divider" }];
    case "blockquote": {
      const elements: Leaf[] = [];
      for (const child of node.children) {
        if (child.type !== "paragraph") throw new MarkdownError("Only paragraphs are supported inside quotes.");
        if (elements.length) elements.push(text("\n\n"));
        elements.push(...leaves(child.children[0]));
      }
      return elements.length ? [rich(section(elements, "rich_text_quote"))] : [];
    }
    case "bullet_list":
    case "ordered_list": return [rich(...lists(node))];
    case "table": return [table(node)];
    default: throw new MarkdownError("Unsupported Markdown block.");
  }
}
function fallback(block: Block | Section | List | Leaf | { type: "raw_text"; text: string }): string {
  switch (block.type) {
    case "image": return block.alt_text;
    case "divider": return "---";
    case "table": return block.rows.map((row) => row.map(fallback).join(" | ")).join("\n");
    case "text":
    case "raw_text":
    case "link": return block.text;
    default: return block.elements.map(fallback).join(block.type === "rich_text" || block.type === "rich_text_list" ? "\n" : "");
  }
}

export function renderMarkdown(source: string): { text: string; blocks: Block[] } {
  const blocks = tree(parser.parse(source, {})).flatMap(renderNode);
  if (!blocks.length) throw new MarkdownError("Markdown is empty.");
  if (blocks.length > 50) throw new MarkdownError("Rendered message exceeds Slack's 50-block limit.");
  if (blocks.filter((block) => block.type === "table").length > 1) throw new MarkdownError("Slack supports only one table per message.");
  return { blocks, text: blocks.map(fallback).join("\n\n").replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;") };
}
