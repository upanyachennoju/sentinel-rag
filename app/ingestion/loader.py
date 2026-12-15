from pathlib import Path
import frontmatter
from dataclasses import dataclass
from typing import Any, Iterator
import hashlib
from .cleaner import clean_text


@dataclass
class RawDocument:
    path: str
    title: str
    metadata: dict
    body: str
    content_hash: str


def parse_frontmatter(text: str) -> tuple[dict, Any]:
    post = frontmatter.loads(text)
    return post.metadata, post.content


def discover_markdown_files(root: Path):
    return root.rglob("*.md")


def load_markdown_file(path: Path) -> RawDocument | None:
    text = path.read_text(encoding="utf-8")

    metadata, content = parse_frontmatter(text)
    cleaned_body = clean_text(content)

    return RawDocument(
        path=str(path),
        title=metadata.get("title", path.stem),
        metadata=metadata,
        body=cleaned_body,
        content_hash=hashlib.sha256(text.encode("utf-8")).hexdigest(),
    )


def iter_handbook(root: Path) -> Iterator[RawDocument]:
    for file_path in discover_markdown_files(root):
        if not file_path.is_file():
            continue
        doc = load_markdown_file(file_path)
        if doc is not None:
            yield doc
