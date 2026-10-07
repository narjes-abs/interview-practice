"""Read a JSON object out of a model reply that may wrap it in prose or code fences."""

import json
import re

_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


class JSONOutputError(ValueError):
    pass


def parse_json_object(text: str) -> dict:
    candidates = [m.group(1) for m in _FENCE.finditer(text)] + [text]
    for candidate in candidates:
        start, end = candidate.find("{"), candidate.rfind("}")
        if start == -1 or end <= start:
            continue
        try:
            value = json.loads(candidate[start : end + 1])
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            return value
    raise JSONOutputError(f"No JSON object found in model reply: {text[:200]!r}")


def clamp_int(value: object, low: int, high: int, default: int) -> int:
    """A model's number, rounded and kept between `low` and `high`; `default` if it is not one."""
    try:
        return max(low, min(high, int(round(float(value)))))
    except (TypeError, ValueError, OverflowError):  # OverflowError: the JSON literal Infinity
        return default


def string_list(value: object, limit: int) -> list[str]:
    """A model's list of texts: stripped, empty ones dropped, at most `limit`; [] if not a list."""
    if not isinstance(value, list):
        return []
    return [str(item).strip() for item in value if str(item).strip()][:limit]
