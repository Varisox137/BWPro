"""项目内安全 YAML 解析；有 libyaml 时使用等价的 C 实现。"""
from __future__ import annotations

import yaml

from db.schema import FACTION_COLORS

FACTION_CODE_TO_NAME = {code: name for name, code in FACTION_COLORS.items()}


def _normalize_faction_codes(value, *, text_field=False, faction_field=False):
    """仅派系语义的值做映射，避免 frame_variant 等非派系颜色代码被误改。"""
    if isinstance(value, dict):
        return {key: _normalize_faction_codes(
            child,
            text_field=text_field or key in ("text", "description"),
            faction_field=faction_field or key == "new" or key == "old"
            or key == "faction" or key.endswith("_faction"))
            for key, child in value.items()}
    if isinstance(value, list):
        return [_normalize_faction_codes(
            child, text_field=text_field, faction_field=faction_field)
            for child in value]
    if isinstance(value, str) and not text_field:
        if faction_field:
            return FACTION_CODE_TO_NAME.get(value, value)
        if value.startswith("faction_override:"):
            prefix, code = value.split(":", 1)
            return f"{prefix}:{FACTION_CODE_TO_NAME.get(code, code)}"
    return value


def safe_load(stream):
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    return _normalize_faction_codes(yaml.load(stream, Loader=loader))
