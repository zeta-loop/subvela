"""Local feedback eligibility and explicit feedback submission."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from urllib import error, request
from urllib.parse import urlencode

from core.build_info import BuildInfo
from core.config import load_config, save_config


FEEDBACK_PAGE_URL = "https://www.subvela.app/#feedback"
DEFER_DAYS = 30


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat()


def _parse_iso(value: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None


def record_app_open() -> None:
    config = load_config()
    config["feedback_app_open_count"] = int(config.get("feedback_app_open_count", 0)) + 1
    save_config(config)


def record_output_completion(output_type: str, now: datetime | None = None) -> bool:
    """Record a completed user job and return whether an auto prompt is due."""
    if output_type not in {"subtitle_export", "video_burn"}:
        raise ValueError(f"Unsupported feedback output type: {output_type}")

    config = load_config()
    counter = (
        "feedback_subtitle_export_count"
        if output_type == "subtitle_export"
        else "feedback_video_burn_count"
    )
    points = 1 if output_type == "subtitle_export" else 2
    config[counter] = int(config.get(counter, 0)) + 1
    config["feedback_completion_points"] = int(config.get("feedback_completion_points", 0)) + points
    save_config(config)
    return should_prompt(config, now=now)


def should_prompt(config: dict, now: datetime | None = None) -> bool:
    if config.get("feedback_prompt_disabled") or config.get("feedback_submitted"):
        return False

    current = now or _now()
    next_allowed = _parse_iso(config.get("feedback_next_prompt_at", ""))
    if next_allowed and current < next_allowed:
        return False

    opens = int(config.get("feedback_app_open_count", 0))
    points = int(config.get("feedback_completion_points", 0))
    return (opens >= 2 and points >= 3) or (opens >= 8 and points >= 1)


def mark_prompted(trigger: str, now: datetime | None = None) -> None:
    config = load_config()
    prompted_at = now or _now()
    config["feedback_last_prompted_at"] = _iso(prompted_at)
    config["feedback_next_prompt_at"] = _iso(prompted_at + timedelta(days=DEFER_DAYS))
    config["feedback_last_trigger"] = trigger
    save_config(config)


def defer_automatic_prompt(now: datetime | None = None) -> None:
    config = load_config()
    config["feedback_next_prompt_at"] = _iso((now or _now()) + timedelta(days=DEFER_DAYS))
    save_config(config)


def disable_automatic_prompts() -> None:
    config = load_config()
    config["feedback_prompt_disabled"] = True
    save_config(config)


def mark_feedback_submitted(now: datetime | None = None) -> None:
    config = load_config()
    config["feedback_submitted"] = True
    config["feedback_submitted_at"] = _iso(now or _now())
    save_config(config)


def submit_feedback(
    build_info: BuildInfo,
    *,
    rating: int,
    message: str,
    email: str,
    trigger: str,
    timeout: float = 12.0,
) -> None:
    if not build_info.feedback_endpoint:
        raise RuntimeError("Feedback submission is not configured for this build.")
    if not 1 <= int(rating) <= 5:
        raise ValueError("Rating must be between 1 and 5.")

    payload = {
        "source": "desktop",
        "rating": int(rating),
        "message": message.strip()[:4000],
        "email": email.strip()[:320],
        "trigger": trigger,
        "app_version": build_info.version,
    }
    body = urlencode(payload).encode("utf-8")
    req = request.Request(
        build_info.feedback_endpoint,
        data=body,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
            "User-Agent": f"SubVela/{build_info.version}",
        },
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=timeout) as response:
            status = getattr(response, "status", 200)
            if not 200 <= status < 300:
                raise RuntimeError(f"Feedback service returned HTTP {status}.")
    except error.HTTPError as exc:
        raise RuntimeError(f"Feedback service returned HTTP {exc.code}.") from exc
    except error.URLError as exc:
        raise RuntimeError("Could not reach the feedback service.") from exc
