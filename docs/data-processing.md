Cleaning:

The data is in the form of markdown files.
It uses Hugo format for markdown files, which means it has frontmatter at the top of the file.

We need to remove all the frontmatter and the shortcodes from the markdown files.

Frontmatter format:

---

---

Shortcodes format:

{{< shortcode >}}
{{< /shortcode >}}

As the shortcodes might contain important information inside of them, we won't be completely removing the shortcodes and instead keep the content inside of them. The shortcodes will be converted to markdown format.

Implemented a generalized Hugo shortcode cleaning pipeline for preprocessing GitLab Handbook Markdown documents before chunking.

Features implemented:

    Nested shortcode parsing: Uses a stack-based approach to identify and process supported block shortcodes.

    Attribute extraction: Extracts quoted shortcode attributes such as title, summary, header, and name.

    Specialized rendering:

        alert: Preserves title and body.
        details: Preserves summary and body.
        note: Preserves body.
        card, panel: Preserves headers and body.
        cardpane: Preserves inner content.
        label: Converts the shortcode into its label name.
        ref, a: Preserves unresolved references.

    Code block protection: Prevents shortcode transformations inside fenced code blocks.

    Whitespace normalization: Standardizes line endings, removes trailing whitespace, and collapses excessive blank lines.

Integration: clean_text() is called by the Markdown loader after frontmatter extraction, producing cleaned document bodies while retaining the original content hash.

Limitations: Supports selected Hugo shortcodes rather than the complete Hugo syntax. Additional shortcode types and malformed nesting require testing.


Chunking:
used markdown header splitter and recursive character text splitter

Metadata:
The markdown files have frontmatter at the top of the file which contains metadata about the document.
We have extracted the metadata and stored it in the ChunkData object.