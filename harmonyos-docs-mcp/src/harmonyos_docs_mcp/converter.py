"""HTML to Markdown converter with optional pandoc fallback."""

from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import asdict, dataclass
from html import unescape
from urllib.parse import urljoin

from bs4 import BeautifulSoup, NavigableString, Tag

from .config import DOC_BASE


@dataclass
class CodeBlock:
    """A code block extracted from a document."""

    index: int
    language: str
    code: str


@dataclass
class ImageRef:
    """An image extracted from a document."""

    index: int
    url: str
    alt: str
    title: str


@dataclass
class LinkRef:
    """A link extracted from a document."""

    index: int
    url: str
    text: str


@dataclass
class DocumentAssets:
    """Structured assets extracted from a document."""

    code_blocks: list[CodeBlock]
    images: list[ImageRef]
    links: list[LinkRef]

    def to_dict(self) -> dict:
        return {
            "code_blocks": [asdict(block) for block in self.code_blocks],
            "images": [asdict(image) for image in self.images],
            "links": [asdict(link) for link in self.links],
        }


def html_to_markdown(html: str) -> str:
    """Convert HTML to Markdown.

    Tries pandoc first (if available on PATH), falls back to BeautifulSoup.
    """
    if shutil.which("pandoc"):
        result = _convert_pandoc(html)
        if result is not None:
            return result
    return _convert_bs4(html)


def _convert_pandoc(html: str) -> str | None:
    """Use pandoc for high-quality HTML -> GFM conversion."""
    proc = subprocess.run(
        ["pandoc", "-f", "html", "-t", "gfm", "--wrap=none"],
        input=html.encode("utf-8"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if proc.returncode == 0:
        return proc.stdout.decode("utf-8", errors="ignore").strip()
    return None


def _inline_text(node: Tag) -> str:
    """Render a node's children as inline Markdown text."""
    parts: list[str] = []
    for child in node.children:
        if isinstance(child, NavigableString):
            parts.append(str(child))
        elif isinstance(child, Tag):
            name = child.name or ""
            if name in ("code",):
                parts.append(f"`{child.get_text()}`")
            elif name in ("strong", "b"):
                parts.append(f"**{_inline_text(child)}**")
            elif name in ("em", "i"):
                parts.append(f"*{_inline_text(child)}*")
            elif name == "a":
                href = child.get("href") or ""
                text = _inline_text(child)
                parts.append(f"[{text}]({href})" if href else text)
            elif name == "img":
                src = child.get("src") or ""
                alt = child.get("alt") or ""
                parts.append(f"![{alt}]({src})" if src else "")
            elif name == "br":
                parts.append("  \n")
            else:
                parts.append(_inline_text(child))
    return "".join(parts)


def _render_table(table: Tag) -> str:
    """Convert an HTML <table> to GFM pipe-table Markdown."""
    rows: list[list[str]] = []
    is_header_row: list[bool] = []

    for tr in table.find_all("tr"):
        cells: list[str] = []
        has_th = False
        for cell in tr.find_all(["th", "td"]):
            if cell.name == "th":
                has_th = True
            cells.append(_inline_text(cell).strip().replace("|", "\\|").replace("\n", " "))
        if cells:
            rows.append(cells)
            is_header_row.append(has_th)

    if not rows:
        return ""

    # Normalise column count
    col_count = max(len(r) for r in rows)
    padded = [r + [""] * (col_count - len(r)) for r in rows]

    lines: list[str] = []
    # First row is always treated as header in GFM
    lines.append("| " + " | ".join(padded[0]) + " |")
    lines.append("| " + " | ".join(["---"] * col_count) + " |")
    for row in padded[1:]:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def _render_list(node: Tag, depth: int = 0) -> list[str]:
    """Render <ul>/<ol> to Markdown bullet/numbered list lines."""
    lines: list[str] = []
    ordered = node.name == "ol"
    idx = 1
    for child in node.children:
        if not isinstance(child, Tag) or child.name != "li":
            continue
        prefix = f"{idx}." if ordered else "-"
        indent = "  " * depth
        # Separate nested lists from inline content
        inline_parts: list[str] = []
        nested_blocks: list[str] = []
        for sub in child.children:
            if isinstance(sub, Tag) and sub.name in ("ul", "ol"):
                nested_blocks.extend(_render_list(sub, depth + 1))
            elif isinstance(sub, NavigableString):
                inline_parts.append(str(sub))
            elif isinstance(sub, Tag):
                inline_parts.append(_inline_text(sub))
        text = "".join(inline_parts).strip()
        if text:
            lines.append(f"{indent}{prefix} {text}")
        elif not nested_blocks:
            lines.append(f"{indent}{prefix}")
        lines.extend(nested_blocks)
        idx += 1
    return lines


def _convert_bs4(html: str) -> str:
    """Use BeautifulSoup for HTML -> Markdown conversion."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "aside"]):
        tag.decompose()

    lines: list[str] = []

    def walk(node: Tag) -> None:
        name = node.name or ""

        # Headings
        if re.match(r"^h[1-6]$", name):
            level = int(name[1])
            lines.append("#" * level + " " + _inline_text(node).strip())
            lines.append("")
            return

        # Paragraphs
        if name == "p":
            text = _inline_text(node).strip()
            if text:
                lines.append(text)
                lines.append("")
            return

        # Code blocks — preserve language hint
        if name == "pre":
            code_tag = node.find("code")
            lang = ""
            if isinstance(code_tag, Tag):
                cls = " ".join(code_tag.get("class") or [])
                m = re.search(r"language-(\S+)", cls)
                if m:
                    lang = m.group(1)
                text = code_tag.get_text()
            else:
                text = node.get_text()
            lines.append(f"```{lang}")
            lines.append(text.rstrip())
            lines.append("```")
            lines.append("")
            return

        # Images
        if name == "img":
            src = node.get("src") or ""
            alt = node.get("alt") or ""
            if src:
                lines.append(f"![{alt}]({src})")
                lines.append("")
            return

        # Tables
        if name == "table":
            table_md = _render_table(node)
            if table_md:
                lines.append(table_md)
                lines.append("")
            return

        # Lists
        if name in ("ul", "ol"):
            lines.extend(_render_list(node, depth=0))
            lines.append("")
            return

        # Horizontal rule
        if name == "hr":
            lines.append("---")
            lines.append("")
            return

        # Blockquote
        if name == "blockquote":
            inner = _convert_bs4(str(node)).strip()
            for bline in inner.splitlines():
                lines.append("> " + bline)
            lines.append("")
            return

        # Recurse into containers
        if name in ("div", "section", "article", "main", "body", "html", "[document]", "span"):
            for child in node.children:
                if isinstance(child, Tag):
                    walk(child)
                elif isinstance(child, NavigableString):
                    t = str(child).strip()
                    if t:
                        lines.append(t)
            return

        # Default: render inline text for unknown containers
        text = _inline_text(node).strip()
        if text:
            lines.append(text)
            lines.append("")

    for child in soup.children:
        if isinstance(child, Tag):
            walk(child)

    # Collapse runs of blank lines to a single blank
    cleaned: list[str] = []
    for line in lines:
        if line == "" and cleaned and cleaned[-1] == "":
            continue
        cleaned.append(line)
    return "\n".join(cleaned).strip() + "\n"


def _absolute_url(url: str) -> str:
    """Resolve Huawei relative and protocol-relative URLs."""
    if url.startswith("//"):
        return "https:" + url
    return urljoin(DOC_BASE, url)


def _code_language(code_tag: Tag | None) -> str:
    if code_tag is None:
        return ""
    classes = " ".join(code_tag.get("class") or [])
    match = re.search(r"(?:language|lang)-([\w#+.-]+)", classes)
    if match:
        return match.group(1)
    data_lang = code_tag.get("data-language") or code_tag.get("lang") or ""
    return str(data_lang)


def extract_code_blocks(html: str) -> list[CodeBlock]:
    """Return code blocks found in ``pre`` and standalone code containers."""
    soup = BeautifulSoup(html, "html.parser")
    blocks: list[CodeBlock] = []
    seen: set[str] = set()

    for pre in soup.find_all("pre"):
        code_tag = pre.find("code")
        text = (code_tag.get_text("\n") if isinstance(code_tag, Tag) else pre.get_text("\n")).strip()
        if not text or text in seen:
            continue
        seen.add(text)
        blocks.append(CodeBlock(index=len(blocks), language=_code_language(code_tag), code=text))

    # Some Huawei pages use div/table wrappers rather than semantic <pre>.
    for node in soup.find_all(["code", "textarea"]):
        if node.find_parent("pre"):
            continue
        text = node.get_text("\n").strip()
        if "\n" not in text or len(text) < 20 or text in seen:
            continue
        seen.add(text)
        blocks.append(CodeBlock(index=len(blocks), language=_code_language(node), code=text))

    return blocks


def extract_images(html: str) -> list[str]:
    """Return a deduplicated list of image URLs found in the HTML."""
    return [image.url for image in extract_image_refs(html)]


def extract_image_refs(html: str) -> list[ImageRef]:
    """Return deduplicated image references with alt/title metadata."""
    soup = BeautifulSoup(html, "html.parser")
    seen: set[str] = set()
    images: list[ImageRef] = []
    for img in soup.find_all("img"):
        src = (img.get("src") or img.get("data-src") or "").strip()
        if src and src not in seen:
            seen.add(src)
            images.append(
                ImageRef(
                    index=len(images),
                    url=_absolute_url(src),
                    alt=(img.get("alt") or "").strip(),
                    title=(img.get("title") or "").strip(),
                )
            )
    return images


def extract_links(html: str) -> list[LinkRef]:
    """Return deduplicated links with display text."""
    soup = BeautifulSoup(html, "html.parser")
    seen: set[str] = set()
    links: list[LinkRef] = []
    for tag in soup.find_all("a"):
        href = (tag.get("href") or "").strip()
        if not href or href.startswith("#") or href.startswith("javascript:"):
            continue
        url = _absolute_url(href)
        key = f"{url}\n{tag.get_text(' ', strip=True)}"
        if key in seen:
            continue
        seen.add(key)
        links.append(LinkRef(index=len(links), url=url, text=tag.get_text(" ", strip=True)))
    return links


def extract_assets(html: str) -> DocumentAssets:
    """Return code blocks, images, and links from a document HTML payload."""
    return DocumentAssets(
        code_blocks=extract_code_blocks(html),
        images=extract_image_refs(html),
        links=extract_links(html),
    )


def render_document(slug: str, value: dict, markdown_body: str) -> str:
    """Assemble a full Markdown document with metadata header.

    Args:
        slug: The document slug.
        value: The raw API ``value`` dict (for title, dates, etc.).
        markdown_body: The converted Markdown content.

    Returns:
        Complete document string with metadata.
    """
    title = value.get("title") or slug
    updated = value.get("updatedDate") or ""
    file_name = value.get("fileName") or slug
    catalog = value.get("catalogName") or ""
    nav = value.get("navigationAddress") or ""
    source = (
        f"https://developer.huawei.com/consumer/cn/doc/{catalog}/{file_name}"
        if catalog
        else ""
    )

    lines = [f"# {title}", "", f"- slug: `{slug}`"]
    if updated:
        lines.append(f"- updatedDate: `{updated}`")
    if source:
        lines.append(f"- source: {source}")
    if nav:
        lines.append(f"- navigationAddress: `{nav}`")
    if catalog:
        lines.append(f"- category: `{catalog}`")
    lines.extend(["", markdown_body, ""])
    return "\n".join(lines)
