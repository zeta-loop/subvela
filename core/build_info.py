"""Runtime metadata injected into packaged SubVela builds."""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
import sys

from core.paths import get_asset_path


DEFAULT_FEEDBACK_ENDPOINT = "https://formspree.io/f/mpqypgzw"


@dataclass(frozen=True)
class BuildInfo:
    channel: str = "development"
    version: str = "development"
    feedback_endpoint: str = DEFAULT_FEEDBACK_ENDPOINT

    @property
    def is_official(self) -> bool:
        return self.channel == "official" and bool(getattr(sys, "frozen", False))


def load_build_info() -> BuildInfo:
    data: dict = {}
    try:
        with open(get_asset_path("build_info.json"), "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError, TypeError):
        pass

    # Environment overrides make local UI testing possible without making
    # source runs behave like official distributions.
    endpoint = (
        os.getenv("SUBVELA_FEEDBACK_ENDPOINT", "").strip()
        or str(data.get("feedback_endpoint", "")).strip()
        or DEFAULT_FEEDBACK_ENDPOINT
    )
    return BuildInfo(
        channel=str(data.get("channel", "development")).strip().lower() or "development",
        version=str(data.get("version", "development")).strip() or "development",
        feedback_endpoint=endpoint,
    )


def automatic_feedback_enabled(build_info: BuildInfo) -> bool:
    return (
        build_info.is_official
        and bool(build_info.feedback_endpoint)
        and "--dev" not in sys.argv
    )
