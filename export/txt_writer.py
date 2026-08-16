from export.text_content import get_entry_texts


def write_txt(entries, output_path: str, text_mode: str = "original"):
    blocks = []
    for entry in entries:
        texts = get_entry_texts(entry, text_mode)
        if texts:
            blocks.append("\n".join(texts))

    with open(output_path, "w", encoding="utf-8") as handle:
        handle.write("\n\n".join(blocks))
        if blocks:
            handle.write("\n")
