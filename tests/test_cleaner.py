from app.ingestion.cleaner import clean_text


def test_alert_title_and_body_preserved() -> None:
    text = '{{% alert title="Warning" color="warning" %}}\nBe careful here.\n{{% /alert %}}'
    assert clean_text(text) == "**Warning**\n\nBe careful here."
    print("[PASS] 1. Alert title and body are preserved")


def test_details_summary_and_body_preserved() -> None:
    text = '{{% details summary="More info" %}}\nHidden details here.\n{{% /details %}}'
    assert clean_text(text) == "**More info**\n\nHidden details here."
    print("[PASS] 2. Details summary and body are preserved")


def test_nested_card_inside_cardpane() -> None:
    text = (
        "{{< cardpane >}}\n"
        '{{< card header="Card One" >}}\n'
        "First card body.\n"
        "{{< /card >}}\n\n"
        '{{< card header="Card Two" >}}\n'
        "Second card body.\n"
        "{{< /card >}}\n"
        "{{< /cardpane >}}"
    )
    expected = "Card One\n\nFirst card body.\n\nCard Two\n\nSecond card body."
    assert clean_text(text) == expected
    print("[PASS] 3. Nested card inside cardpane works")


def test_label_becomes_name() -> None:
    text = 'Apply {{< label name="bug" >}} and {{% label name="documentation" %}}.'
    assert clean_text(text) == "Apply bug and documentation."
    print("[PASS] 4. label becomes its name")


def test_shortcodes_inside_fenced_code_blocks_unchanged() -> None:
    text = (
        "Example:\n\n"
        "```markdown\n"
        '{{% alert title="Demo" %}}\n'
        "Inside code block\n"
        "{{% /alert %}}\n"
        '{{< label name="keep-me" >}}\n'
        "```"
    )
    cleaned = clean_text(text)
    assert '{{% alert title="Demo" %}}' in cleaned
    assert "{{% /alert %}}" in cleaned
    assert '{{< label name="keep-me" >}}' in cleaned
    print("[PASS] 5. Shortcodes inside fenced code blocks remain unchanged")


def test_unknown_shortcodes_unchanged() -> None:
    text = 'See {{< custom-widget id="42" >}} and {{% ref "other.md" %}}.'
    assert clean_text(text) == text
    print("[PASS] 6. Unknown shortcodes remain unchanged")


def test_unclosed_block_shortcode_keeps_content() -> None:
    text = 'Before\n{{% alert title="Oops" %}}\nImportant content after unclosed tag.'
    cleaned = clean_text(text)
    assert '{{% alert title="Oops" %}}' in cleaned
    assert "Important content after unclosed tag." in cleaned
    print("[PASS] 7. Unclosed block shortcodes don't lose content")


def main() -> None:
    test_alert_title_and_body_preserved()
    test_details_summary_and_body_preserved()
    test_nested_card_inside_cardpane()
    test_label_becomes_name()
    test_shortcodes_inside_fenced_code_blocks_unchanged()
    test_unknown_shortcodes_unchanged()
    test_unclosed_block_shortcode_keeps_content()


if __name__ == "__main__":
    main()
