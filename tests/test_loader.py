from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory

from app.ingestion.loader import RawDocument, iter_handbook, load_markdown_file

HANDBOOK_PATH = Path("external/handbook")
MAX_FILES = 5


def test_handbook_sample() -> None:
    docs = list(islice(iter_handbook(HANDBOOK_PATH), MAX_FILES))
    print(f"Loaded {len(docs)} documents from {HANDBOOK_PATH}\n")

    for doc in docs:
        assert isinstance(doc, RawDocument)
        assert doc.path
        assert doc.title
        assert isinstance(doc.metadata, dict)
        assert doc.content_hash
        print(f"- {doc.path}")
        print(f"  title: {doc.title}")
        print(f"  metadata keys: {list(doc.metadata.keys())}")
        print(f"  body chars: {len(doc.body)}")
        print(f"  hash: {doc.content_hash[:12]}...")


def test_edge_cases() -> None:
    with TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)

        # 1. File with missing frontmatter
        no_fm = tmp_dir / "no_frontmatter.md"
        no_fm.write_text("# Heading\n\nJust body content.\n", encoding="utf-8")
        doc = load_markdown_file(no_fm)
        assert doc.metadata == {}
        assert doc.title == "no_frontmatter"
        assert "Just body content." in doc.body
        print("\n[PASS] missing frontmatter")

        # 2. File with frontmatter but missing title
        no_title = tmp_dir / "no_title.md"
        no_title.write_text(
            "---\ndescription: Sample doc\n---\n\nBody text.\n",
            encoding="utf-8",
        )
        doc = load_markdown_file(no_title)
        assert doc.metadata == {"description": "Sample doc"}
        assert doc.title == "no_title"
        assert doc.body.strip() == "Body text."
        print("[PASS] missing title")

        # 3. Empty Markdown file
        empty = tmp_dir / "empty.md"
        empty.write_text("", encoding="utf-8")
        doc = load_markdown_file(empty)
        assert doc is not None
        assert doc.metadata == {}
        assert doc.title == "empty"
        assert doc.body == ""
        assert doc.content_hash
        print("[PASS] empty markdown file")

        # 4. File containing tables and lists
        rich = tmp_dir / "tables_and_lists.md"
        rich_body = (
            "## Items\n\n"
            "- Item one\n"
            "- Item two\n"
            "  - Nested item\n\n"
            "1. First\n"
            "2. Second\n\n"
            "| Name | Role |\n"
            "| --- | --- |\n"
            "| Alice | Engineer |\n"
            "| Bob | Analyst |\n"
        )
        rich.write_text(f"---\ntitle: Rich Doc\n---\n\n{rich_body}", encoding="utf-8")
        doc = load_markdown_file(rich)
        assert doc.title == "Rich Doc"
        assert "- Item one" in doc.body
        assert "1. First" in doc.body
        assert "| Alice | Engineer |" in doc.body
        print("[PASS] tables and lists")


def main() -> None:
    test_handbook_sample()
    test_edge_cases()


if __name__ == "__main__":
    main()
