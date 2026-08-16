"""Small, testable helpers for player volume presentation."""


def displayed_volume(volume: int | float, muted: bool) -> int:
    if muted:
        return 0
    return max(0, min(100, int(volume)))
