"""从运行时注册表与数据模型生成 DIY 能力目录。"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import tomllib

from core import actions, events, registry, targets
from db.schema import (
    CardDef,
    EffectBlock,
    InvocationDef,
    PlayMethod,
    ShikigamiDef,
    Step,
    TargetSpec,
)


def _engine_version() -> str:
    pyproject = Path(__file__).resolve().parent.parent / "pyproject.toml"
    with pyproject.open("rb") as stream:
        return tomllib.load(stream)["project"]["version"]


def build_catalog() -> dict:
    models = (
        TargetSpec,
        Step,
        EffectBlock,
        PlayMethod,
        CardDef,
        ShikigamiDef,
        InvocationDef,
    )
    return {
        "engine_version": _engine_version(),
        "actions": sorted(actions.ACTIONS),
        "events": sorted(events.CORE_EVENTS),
        "pools": sorted(targets.POOLS),
        "conditions": sorted(registry.CONDITIONS),
        "condition_keys": sorted(registry.CONDITION_KEYS),
        "conditional_keyword_keys": sorted(registry.CONDITIONAL_KEYWORD_KEYS),
        "target_extra_keys": sorted(registry.TARGET_EXTRA_KEYS),
        "dynamic_value_keys": sorted(registry.DYNAMIC_VALUE_KEYS),
        "count_value_keys": sorted(registry.COUNT_VALUE_KEYS),
        "stat_auras": sorted(registry.STAT_AURAS),
        "trigger_scopes": ["game", "hand", "deck"],
        "ext_keys": {
            key: {"host": host, "clear": clear}
            for key, (host, clear) in sorted(registry.EXT_KEYS.items())
        },
        "models": {model.__name__: model.model_json_schema() for model in models},
    }


def write_catalog(path: Path) -> None:
    content = json.dumps(build_catalog(), ensure_ascii=False, indent=2) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def check_catalog(path: Path) -> bool:
    try:
        current = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return False
    return current == build_catalog()


def main() -> int:
    parser = argparse.ArgumentParser(description="生成或检查 DIY 能力目录")
    output = parser.add_mutually_exclusive_group(required=True)
    output.add_argument("--output", type=Path, help="写入 UTF-8 JSON 目录")
    output.add_argument("--check", type=Path, help="检查目录是否为当前内容")
    args = parser.parse_args()
    if args.output is not None:
        write_catalog(args.output)
        return 0
    return 0 if check_catalog(args.check) else 1


if __name__ == "__main__":
    raise SystemExit(main())
