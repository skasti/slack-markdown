"""CommonMark/GFM parsing and conversion to native Slack blocks."""
from urllib.parse import urlsplit

from markdown_it import MarkdownIt
from markdown_it.tree import SyntaxTreeNode

PARSER = MarkdownIt("commonmark", {"html": False}).enable(["table", "strikethrough"])


def section(elements, kind="rich_text_section"):
    return {"type": kind, "elements": elements}


def rich(*elements):
    return {"type": "rich_text", "elements": list(elements)}


def text(value, style=None):
    result = {"type": "text", "text": value}
    if style:
        result["style"] = style
    return result


def plain(node):
    if node.type in ("text", "code_inline", "fence", "code_block"):
        return node.content
    if node.type in ("softbreak", "hardbreak"):
        return "\n"
    return "".join(plain(child) for child in node.children)


def image(node):
    url = node.attrs.get("src", "")
    alt = plain(node) or "Image"
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Images must have a public HTTP(S) URL.")
    if len(url) > 3000 or len(alt) > 2000:
        raise ValueError("Image URL or alternative text exceeds Slack's limits.")
    result = {"type": "image", "image_url": url, "alt_text": alt}
    if node.attrs.get("title"):
        title = node.attrs["title"]
        if len(title) > 2000:
            raise ValueError("Image title exceeds Slack's limit.")
        result["title"] = {"type": "plain_text", "text": title}
    return result


def inline(node, style=None, href=None):
    """Yield rich-text leaves and image blocks in source order."""
    style = style or {}
    kind = node.type
    if kind in ("text", "code_inline", "softbreak", "hardbreak"):
        value = "\n" if kind in ("softbreak", "hardbreak") else node.content
        if not value:
            return
        current = {**style, "code": True} if kind == "code_inline" else style
        leaf = {"type": "link", "url": href, "text": value} if href else text(value)
        if current:
            leaf["style"] = current
        yield leaf
    elif kind == "image":
        if href:
            raise ValueError("Linked images are not supported yet.")
        yield image(node)
    elif kind in ("inline", "strong", "em", "s", "link"):
        key = {"strong": "bold", "em": "italic", "s": "strike"}.get(kind)
        current = {**style, key: True} if key else style
        target = node.attrs["href"] if kind == "link" else href
        if target and not urlsplit(target).scheme:
            raise ValueError("Relative links are not supported; use an absolute URL.")
        for child in node.children:
            yield from inline(child, current, target)
    else:
        raise ValueError(f"Unsupported inline Markdown element: {kind}.")


def leaves(node, style=None):
    elements = list(inline(node, style))
    if any(e["type"] == "image" for e in elements):
        raise ValueError("Images in tables, lists or quotes are not supported yet.")
    return elements


def paragraphs(node):
    pending = []
    style = {"bold": True} if node.type == "heading" else {}
    for element in inline(node.children[0], style):
        if element["type"] == "image":
            if pending:
                yield rich(section(pending))
                pending = []
            yield element
        else:
            pending.append(element)
    if pending:
        yield rich(section(pending))


def list_elements(node, indent=0):
    """Native Slack lists; nested lists use separate indented list elements."""
    style = "ordered" if node.type == "ordered_list" else "bullet"
    number = int(node.attrs.get("start", 1))
    if indent > 8:
        raise ValueError("List nesting exceeds Slack's supported depth.")
    for item in node.children:
        if not item.children or item.children[0].type != "paragraph":
            raise ValueError("Unsupported list item structure.")
        parts = leaves(item.children[0].children[0])
        # Continuation paragraphs stay within their list item.
        sublists = []
        for child in item.children[1:]:
            if child.type in ("bullet_list", "ordered_list"):
                sublists.append(child)
            elif child.type == "paragraph" and not sublists:
                parts.extend([text("\n\n"), *leaves(child.children[0])])
            else:
                raise ValueError("Unsupported content in a list item.")
        entry = {"type": "rich_text_list", "style": style, "indent": indent,
                 "elements": [section(parts or [text(" ")])]}
        if style == "ordered":
            entry["offset"] = number - 1
        yield entry
        for child in sublists:
            yield from list_elements(child, indent + 1)
        number += 1


def table(node):
    rows = []
    for group in node.children:
        for row in group.children:
            cells = []
            for cell in row.children:
                elements = leaves(cell.children[0], {"bold": True} if cell.type == "th" else {})
                cells.append(rich(section(elements)) if elements else {"type": "raw_text", "text": ""})
            rows.append(cells)
    if len(rows) > 100 or any(len(row) > 20 for row in rows):
        raise ValueError("Table exceeds Slack's size limits.")
    return {"type": "table", "rows": rows}


def render_node(node):
    kind = node.type
    if kind in ("paragraph", "heading"):
        yield from paragraphs(node)
    elif kind in ("fence", "code_block"):
        yield rich(section([text(node.content)], "rich_text_preformatted"))
    elif kind == "hr":
        yield {"type": "divider"}
    elif kind == "blockquote":
        elements = []
        for child in node.children:
            if child.type != "paragraph":
                raise ValueError("Only paragraph content is supported inside quotes.")
            if elements:
                elements.append(text("\n\n"))
            elements.extend(leaves(child.children[0]))
        if elements:
            yield rich(section(elements, "rich_text_quote"))
    elif kind in ("bullet_list", "ordered_list"):
        yield rich(*list_elements(node))
    elif kind == "table":
        yield table(node)
    else:
        raise ValueError(f"Unsupported Markdown block: {kind}.")


def fallback(block):
    kind = block["type"]
    if kind == "image":
        return block["alt_text"]
    if kind == "divider":
        return "---"
    if kind == "table":
        return "\n".join(" | ".join(fallback(cell) if cell["type"] == "rich_text"
                                    else cell["text"] for cell in row) for row in block["rows"])
    if kind in ("text", "link"):
        return block.get("text", block.get("url", ""))
    separator = "\n" if kind in ("rich_text", "rich_text_list") else ""
    return separator.join(fallback(e) for e in block.get("elements", []))


def render_markdown(source):
    tree = SyntaxTreeNode(PARSER.parse(source))
    blocks = [block for node in tree.children for block in render_node(node)]
    if not blocks:
        raise ValueError("The Markdown code block is empty.")
    if len(blocks) > 50:
        raise ValueError("Rendered message exceeds Slack's 50-block limit.")
    # Accessibility/notification fallback, not a copy of the Markdown source.
    summary = "\n\n".join(fallback(block) for block in blocks)
    summary = summary.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return summary, blocks
