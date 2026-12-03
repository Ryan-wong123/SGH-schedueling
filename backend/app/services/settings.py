from __future__ import annotations

import json
from typing import Any, Dict, Optional

from app.models.allocation import ASSESSMENT_TYPES, SchedulerSettings
from app.utils.errors import AppError

MAX_LIMIT = 20


def _read_limit(data: Dict[str, Any], key: str, default: int) -> int:
    value = data.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int):
        raise AppError(f"Setting '{key}' must be a whole number.")
    if value < 1 or value > MAX_LIMIT:
        raise AppError(f"Setting '{key}' must be between 1 and {MAX_LIMIT}.")
    return value


def _read_flag(data: Dict[str, Any], key: str, default: bool) -> bool:
    value = data.get(key, default)
    if not isinstance(value, bool):
        raise AppError(f"Setting '{key}' must be true or false.")
    return value


def parse_settings(raw: Optional[str]) -> SchedulerSettings:
    """Build settings from the optional JSON form field; missing keys keep the defaults."""
    if raw is None or not raw.strip():
        return SchedulerSettings()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise AppError("Scheduler settings are not valid JSON.") from exc
    if not isinstance(data, dict):
        raise AppError("Scheduler settings must be a JSON object.")

    defaults = SchedulerSettings()
    enabled = data.get("enabledAssessmentTypes", list(ASSESSMENT_TYPES))
    if not isinstance(enabled, list) or not all(isinstance(item, str) for item in enabled):
        raise AppError("Setting 'enabledAssessmentTypes' must be a list of assessment names.")
    unknown = sorted(set(enabled) - set(ASSESSMENT_TYPES))
    if unknown:
        raise AppError(f"Unknown assessment type in settings: {', '.join(unknown)}.")
    if not enabled:
        raise AppError("Enable at least one assessment type.")

    return SchedulerSettings(
        full_day_limit=_read_limit(data, "fullDayLimit", defaults.full_day_limit),
        half_day_limit=_read_limit(data, "halfDayLimit", defaults.half_day_limit),
        minicex_limit=_read_limit(data, "minicexLimit", defaults.minicex_limit),
        half_day_no_mixing=_read_flag(data, "halfDayNoMixing", defaults.half_day_no_mixing),
        avoid_past_assessors=_read_flag(data, "avoidPastAssessors", defaults.avoid_past_assessors),
        minimize_assessors=_read_flag(data, "minimizeAssessors", defaults.minimize_assessors),
        enabled_assessment_types=frozenset(enabled),
    )
