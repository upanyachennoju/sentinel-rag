
import re
from typing import Callable

# Matches Hugo shortcode tags.
TAG_RE = re.compile(
    r'\{\{([<%])\s*(/?)\s*([\w-]+)(.*?)\s*[>%]\}\}',
    re.DOTALL,
)

# Protect fenced code blocks.
FENCED_CODE_RE = re.compile(
    r'(```.*?```|~~~.*?~~~)',
    re.DOTALL,
)

# Extracts quoted shortcode attributes.
ATTRIBUTE_RE = re.compile(
    r'''([\w-]+)\s*=\s*(["'])(.*?)\2''',
    re.DOTALL,
)

BLOCK_SHORTCODES = {
    "alert", "details", "note",
    "card", "cardpane", "panel",
}

def parse_attributes(raw: str) -> dict:
    return {
        match.group(1): match.group(3)
        for match in ATTRIBUTE_RE.finditer(raw)
    }


def render_shortcode(name: str, attributes: dict, body: str) -> str:
    body = body.strip()

    if name == "alert":
        title = attributes.get("title", "")
        return f"**{title}**\n\n{body}" if title else body

    if name == "details":
        summary = attributes.get("summary", "")
        return f"**{summary}**\n\n{body}" if summary else body

    if name == "note":
        return body

    if name in {"card", "panel"}:
        header = attributes.get("header", "")
        return f"{header}\n\n{body}" if header else body

    if name == "cardpane":
        return body

    return body


def transform_shortcodes(text: str) -> str:
    root = []
    stack = []

    def current():
        return stack[-1]["body"] if stack else root

    position = 0

    for match in TAG_RE.finditer(text):
        current().append(text[position:match.start()])

        delimiter, closing, name, raw_attributes = match.groups()
        token = match.group(0)

        if name not in BLOCK_SHORTCODES:
            attributes = parse_attributes(raw_attributes)

            if not closing and name == "label":
                current().append(attributes.get("name", token))
            elif not closing and name in {"ref", "a"}:
                current().append(token)
            else:
                current().append(token)

        elif closing:
            if stack and stack[-1]["name"] == name:
                node = stack.pop()
                rendered = render_shortcode(
                    node["name"],
                    node["attributes"],
                    "".join(node["body"]),
                )
                current().append(rendered)
            else:
                current().append(token)

        else:
            stack.append({
                "name": name,
                "attributes": parse_attributes(raw_attributes),
                "body": [],
                "delimiter": delimiter,
                "opening": token,
            })

        position = match.end()

    current().append(text[position:])

    # Preserve unmatched opening tags rather than losing content.
    while stack:
        node = stack.pop()
        rendered = (
            node["opening"]
            + "".join(node["body"])
        )
        current().append(rendered)

    return "".join(root)


def apply_outside_code_blocks(
    text: str,
    transform: Callable[[str], str],
) -> str:
    parts = FENCED_CODE_RE.split(text)

    return "".join(
        part if i % 2 else transform(part)
        for i, part in enumerate(parts)
    )


def normalize_whitespace(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+$", "", text, flags=re.MULTILINE)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def clean_text(text: str) -> str:
    text = apply_outside_code_blocks(text, transform_shortcodes)
    return normalize_whitespace(text)
