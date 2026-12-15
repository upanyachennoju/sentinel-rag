from app.ingestion.chunker import ChunkData, generate_chunks
from app.ingestion.loader import RawDocument


def _make_doc(
    body: str,
    path: str = "external/handbook/sample.md",
    title: str = "Sample Doc",
    metadata: dict | None = None,
) -> RawDocument:
    return RawDocument(
        path=path,
        title=title,
        metadata=metadata if metadata is not None else {"title": title, "department": "engineering"},
        body=body,
        content_hash="abc123",
    )


def test_splits_by_h1_h2_h3() -> None:
    body = (
        "# Top Heading\n\nIntro text.\n\n"
        "## Section One\n\nSection one text.\n\n"
        "### Subsection A\n\nSubsection A text.\n"
    )
    chunks = generate_chunks(_make_doc(body))
    assert len(chunks) == 3
    assert "Intro text." in chunks[0].text
    assert "Section one text." in chunks[1].text
    assert "Subsection A text." in chunks[2].text
    assert [c.chunk_index for c in chunks] == [0, 1, 2]
    print("[PASS] 1. Splits content by H1, H2, H3")


def test_preserves_heading_metadata() -> None:
    body = (
        "# Top Heading\n\nIntro.\n\n"
        "## Section One\n\nDetails.\n\n"
        "### Subsection A\n\nDeep details.\n"
    )
    chunks = generate_chunks(_make_doc(body))
    assert chunks[0].heading_path == ["Top Heading"]
    assert chunks[1].heading_path == ["Top Heading", "Section One"]
    assert chunks[2].heading_path == ["Top Heading", "Section One", "Subsection A"]
    print("[PASS] 2. Preserves heading metadata")


def test_splits_oversized_sections() -> None:
    long_para = " ".join(f"word{i}" for i in range(200))
    body = f"# Big Section\n\n{long_para}"
    chunks = generate_chunks(_make_doc(body), chunk_size=120, overlap=20)
    assert len(chunks) > 1
    assert all(len(c.text) <= 120 for c in chunks)
    assert all(c.heading_path == ["Big Section"] for c in chunks)
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))
    print("[PASS] 3. Splits oversized sections")


def test_maintains_chunk_overlap() -> None:
    tokens = [f"tok{i:03d}" for i in range(60)]
    body = " ".join(tokens)
    chunks = generate_chunks(_make_doc(body), chunk_size=100, overlap=25)
    assert len(chunks) >= 2
    tail = chunks[0].text[-20:]
    assert any(word in chunks[1].text for word in tail.split())
    print("[PASS] 4. Maintains chunk overlap")


def test_handles_documents_without_headings() -> None:
    body = "First paragraph without any headings.\n\nSecond paragraph also plain."
    chunks = generate_chunks(_make_doc(body))
    assert len(chunks) == 1
    assert chunks[0].heading_path == []
    assert "First paragraph without any headings." in chunks[0].text
    print("[PASS] 5. Handles documents without headings")


def test_handles_empty_documents() -> None:
    assert generate_chunks(_make_doc("")) == []
    assert generate_chunks(_make_doc("   \n\t\n  ")) == []
    print("[PASS] 6. Handles empty documents")


def test_preserves_source_metadata() -> None:
    meta = {"title": "Security Policy", "department": "security", "access_level": "internal"}
    doc = _make_doc(
        "# Policy\n\nKeep secrets safe.",
        path="external/handbook/security/policy.md",
        title="Security Policy",
        metadata=meta,
    )
    chunks = generate_chunks(doc)
    assert len(chunks) == 1
    chunk = chunks[0]
    assert isinstance(chunk, ChunkData)
    assert chunk.source_path == "external/handbook/security/policy.md"
    assert chunk.title == "Security Policy"
    assert chunk.metadata == meta
    print("[PASS] 7. Preserves source metadata (path, title, etc.)")


def main() -> None:
    test_splits_by_h1_h2_h3()
    test_preserves_heading_metadata()
    test_splits_oversized_sections()
    test_maintains_chunk_overlap()
    test_handles_documents_without_headings()
    test_handles_empty_documents()
    test_preserves_source_metadata()


if __name__ == "__main__":
    main()
