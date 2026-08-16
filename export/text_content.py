"""Shared subtitle text selection for export formats."""

VALID_TEXT_MODES = {"original", "bilingual", "translated"}


def get_entry_texts(entry, mode: str) -> list[str]:
    if mode not in VALID_TEXT_MODES:
        raise ValueError(f"Unsupported subtitle text mode: {mode}")

    original = (getattr(entry, "original_text", "") or "").strip()
    translated = (getattr(entry, "translated_text", "") or "").strip()
    if mode == "translated":
        return [translated] if translated else []
    if mode == "bilingual":
        return [text for text in (original, translated) if text]
    return [original] if original else []
