"""Read defaults from the packaged example and overlay a private user config."""

import json
import os
import re
import string
from datetime import timedelta
from pathlib import Path

EXAMPLE = Path(__file__).resolve().parent.parent / "config.example.json"
MODES = ("hybrid", "latest", "keywords", "first", "template", "original")
REDACTION = ("minimal", "strict", "off")
FIELDS = {"topic", "anchor", "keywords", "date", "time", "repo", "pr", "icon"}


def _unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON field")
    return result


def parse_json(data):
    """Never resolve conflicting permissions or decisions by field order."""
    return json.loads(data, object_pairs_hook=_unique_fields)


def home():
    path = Path(os.environ.get("HOUSEKEEPER_HOME") or Path.home() / ".config" / "codex-housekeeper")
    if not path.is_absolute():
        raise ValueError("HOUSEKEEPER_HOME must be absolute")
    return path


def duration(value):
    if value == "preserve":
        return None
    match = re.fullmatch(r"([1-9][0-9]{0,3})(h|d)", str(value))
    if not match:
        raise ValueError("Expected a duration such as 24h, 7d or preserve")
    return timedelta(hours=int(match[1]) * (24 if match[2] == "d" else 1))


def validate_template(template):
    fields = set()
    if not isinstance(template, str) or not template.isprintable() or len(template) > 180:
        raise ValueError("Invalid title template")
    for _, name, spec, converter in string.Formatter().parse(template):
        if name is None:
            continue
        if name not in FIELDS or spec or converter:
            raise ValueError("Unknown or formatted template field")
        fields.add(name)
    if not fields.intersection({"topic", "keywords", "anchor"}):
        raise ValueError("Include a topic, keywords or anchor in the template")
    return fields


def config(overrides=None):
    defaults = parse_json(EXAMPLE.read_text(encoding="utf-8"))
    if overrides is None:
        path = home() / "config.json"
        overrides = parse_json(path.read_text(encoding="utf-8-sig")) if path.exists() else {}
    if not isinstance(overrides, dict) or overrides.keys() - defaults.keys():
        raise ValueError("Invalid configuration section")
    for section, values in overrides.items():
        if not isinstance(values, dict) or values.keys() - defaults[section].keys():
            raise ValueError(f"Unknown option in {section}")
        defaults[section].update(values)
    opts = defaults["naming"]
    if opts["redaction"] not in REDACTION:
        raise ValueError("naming.redaction must be minimal, strict or off")
    if opts["engine"] not in ("deepseek", "supplied") or opts["mode"] not in MODES:
        raise ValueError("Unknown naming engine or mode")
    if not isinstance(opts["model"], str) or not re.fullmatch(r"deepseek-[a-z0-9.-]{1,55}", opts["model"]):
        raise ValueError("Invalid DeepSeek model")
    if type(opts["protect_recognizable"]) is not bool:
        raise ValueError("protect_recognizable must be a boolean")
    if not isinstance(opts["icon"], str) or len(opts["icon"]) > 12 or not opts["icon"].isprintable():
        raise ValueError("Invalid icon")
    for key, lo, hi in [("recent_turns", 1, 20), ("max_title_chars", 16, 100),
                        ("max_context_chars", 256, 100000), ("timeout_seconds", 1, 120),
                        ("min_new_turns", 1, 100), ("cooldown_hours", 0, 8760)]:
        if type(opts[key]) is not int or not lo <= opts[key] <= hi:
            raise ValueError(f"{key} must be an integer in {lo}..{hi}")
    fields = validate_template(opts["template"])
    if opts["mode"] == "template" and "icon" in fields and not opts["icon"].strip():
        raise ValueError("The selected template requires a nonblank icon")
    archive = defaults["archive"]
    if archive["dependency_policy"] not in ("strict", "balanced", "off"):
        raise ValueError("archive.dependency_policy must be strict, balanced or off")
    for timer in ("merged", "inactive"):
        duration(archive[timer])
    for option in ("protect_unread", "protect_pinned"):
        if type(archive[option]) is not bool:
            raise ValueError(f"archive.{option} must be a boolean")
    return defaults
