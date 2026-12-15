from dataclasses import dataclass, field
from langchain_core.documents import Document
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

from app.ingestion.loader import RawDocument


@dataclass
class ChunkData:
    text: str
    heading_path: list[str]
    chunk_index: int
    token_count: int
    source_path: str = ""
    title: str = ""
    metadata: dict = field(default_factory=dict)


def split_by_headings(body: str) -> list[Document]:
    if not body.strip():
        return []

    headers_to_split_on = [
        ("#", "h1"),
        ("##", "h2"),
        ("###", "h3"),
    ]
    splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=headers_to_split_on,
        strip_headers=False,
    )
    return splitter.split_text(body)


def split_by_size(section: Document, chunk_size: int, overlap: int) -> list[str]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=overlap,
        separators=["\n\n", "\n", " ", ""],
    )
    return splitter.split_text(section.page_content)


def generate_chunks(
    document: RawDocument,
    chunk_size: int = 500,
    overlap: int = 50,
) -> list[ChunkData]:
    header_splits = split_by_headings(document.body)

    final_chunks: list[ChunkData] = []
    for section in header_splits:
        heading_path = [
            section.metadata[key]
            for key in ("h1", "h2", "h3")
            if key in section.metadata
        ]
        chunks = split_by_size(section, chunk_size=chunk_size, overlap=overlap)
        for chunk in chunks:
            final_chunks.append(
                ChunkData(
                    text=chunk,
                    heading_path=heading_path,
                    chunk_index=len(final_chunks),
                    token_count=len(chunk),
                    source_path=document.path,
                    title=document.title,
                    metadata=dict(document.metadata),
                )
            )

    return final_chunks
