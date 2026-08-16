"""Geometry helpers for mixing CustomTkinter and native Tk widgets."""


def native_pane_extent(measured_extent: int, widget_scaling: float) -> int:
    """Convert a scaled CustomTkinter measurement to native Tk coordinates."""
    if widget_scaling <= 0:
        widget_scaling = 1.0
    return max(1, round(measured_extent / widget_scaling))
