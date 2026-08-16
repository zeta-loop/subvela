from export.text_content import get_entry_texts


def format_srt_time(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds % 1) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(entries, output_path: str, bilingual: bool = False, text_mode: str | None = None):
    mode = text_mode or ("bilingual" if bilingual else "original")
    lines = []
    output_index = 0
    for entry in entries:
        texts = get_entry_texts(entry, mode)
        if not texts:
            continue
        output_index += 1
        lines.append(str(output_index))
        lines.append(f"{format_srt_time(entry.start)} --> {format_srt_time(entry.end)}")
        lines.extend(texts)
        lines.append("")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
