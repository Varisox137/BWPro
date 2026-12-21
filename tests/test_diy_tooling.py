import json
import subprocess
import sys


def test_catalog_tracks_runtime_registries():
    from core.actions import ACTIONS
    from core.events import CORE_EVENTS
    from diy.catalog import build_catalog
    catalog = build_catalog()
    assert set(catalog["actions"]) == set(ACTIONS)
    assert set(catalog["events"]) == set(CORE_EVENTS)
    assert catalog["trigger_scopes"] == ["game", "hand", "deck"]
    assert "trigger_scope" in catalog["models"]["EffectBlock"]["properties"]


def test_catalog_sorts_registries_and_exports_schemas():
    from core import registry, targets
    from core.actions import ACTIONS
    from core.events import CORE_EVENTS
    from diy.catalog import build_catalog

    catalog = build_catalog()
    registries = {
        "actions": ACTIONS,
        "events": CORE_EVENTS,
        "pools": targets.POOLS,
        "conditions": registry.CONDITIONS,
        "condition_keys": registry.CONDITION_KEYS,
        "conditional_keyword_keys": registry.CONDITIONAL_KEYWORD_KEYS,
        "target_extra_keys": registry.TARGET_EXTRA_KEYS,
        "dynamic_value_keys": registry.DYNAMIC_VALUE_KEYS,
        "count_value_keys": registry.COUNT_VALUE_KEYS,
        "stat_auras": registry.STAT_AURAS,
    }
    for key, values in registries.items():
        assert catalog[key] == sorted(values)

    assert isinstance(catalog["engine_version"], str)
    assert catalog["engine_version"]
    assert catalog["ext_keys"]["spell_echo"] == {
        "host": "shikigami",
        "clear": "own_turn_start",
    }
    assert set(catalog["models"]) == {
        "TargetSpec",
        "Step",
        "EffectBlock",
        "PlayMethod",
        "CardDef",
        "ShikigamiDef",
        "InvocationDef",
    }


def test_catalog_exports_current_model_schemas():
    from db import schema
    from diy.catalog import build_catalog

    models = {
        "TargetSpec": schema.TargetSpec,
        "Step": schema.Step,
        "EffectBlock": schema.EffectBlock,
        "PlayMethod": schema.PlayMethod,
        "CardDef": schema.CardDef,
        "ShikigamiDef": schema.ShikigamiDef,
        "InvocationDef": schema.InvocationDef,
    }
    catalog = build_catalog()
    for name, model in models.items():
        assert catalog["models"][name] == model.model_json_schema()


def test_catalog_reads_registries_at_call_time(monkeypatch):
    from core import actions, events, registry, targets
    from diy.catalog import build_catalog

    registries = {
        "actions": (actions, "ACTIONS"),
        "events": (events, "CORE_EVENTS"),
        "pools": (targets, "POOLS"),
        "conditions": (registry, "CONDITIONS"),
        "condition_keys": (registry, "CONDITION_KEYS"),
        "conditional_keyword_keys": (registry, "CONDITIONAL_KEYWORD_KEYS"),
        "target_extra_keys": (registry, "TARGET_EXTRA_KEYS"),
        "dynamic_value_keys": (registry, "DYNAMIC_VALUE_KEYS"),
        "count_value_keys": (registry, "COUNT_VALUE_KEYS"),
        "stat_auras": (registry, "STAT_AURAS"),
        "ext_keys": (registry, "EXT_KEYS"),
    }
    probes = {}
    for key, (owner, attribute) in registries.items():
        probe = f"diy_catalog_{key}_probe"
        probes[key] = probe
        values = getattr(owner, attribute)
        if isinstance(values, dict):
            value = ("player", "never") if key == "ext_keys" else None
            monkeypatch.setattr(owner, attribute, {**values, probe: value})
        else:
            monkeypatch.setattr(owner, attribute, values | {probe})

    catalog = build_catalog()
    for key, probe in probes.items():
        assert probe in catalog[key]
    assert catalog["ext_keys"]["diy_catalog_ext_keys_probe"] == {
        "host": "player",
        "clear": "never",
    }


def test_catalog_write_creates_parent_directories(tmp_path):
    from diy.catalog import check_catalog, write_catalog

    path = tmp_path / "nested" / "catalogs" / "catalog.json"
    write_catalog(path)
    assert check_catalog(path)


def test_catalog_check_rejects_invalid_utf8(tmp_path):
    from diy.catalog import check_catalog

    path = tmp_path / "catalog.json"
    path.write_bytes(b"\xff\xfe")
    assert not check_catalog(path)


def test_catalog_write_and_check_detect_stale_content(tmp_path):
    from diy.catalog import check_catalog, write_catalog

    path = tmp_path / "catalog.json"
    write_catalog(path)
    assert check_catalog(path)

    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["actions"][0] = "diy_catalog_stale_probe"
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    assert not check_catalog(path)


def test_catalog_cli_output_and_check_exit_codes(tmp_path):
    path = tmp_path / "catalog.json"
    output = subprocess.run(
        [sys.executable, "-m", "diy.catalog", "--output", str(path)],
        capture_output=True,
        text=True,
    )
    assert output.returncode == 0, output.stderr
    assert json.loads(path.read_text(encoding="utf-8"))["trigger_scopes"] == [
        "game",
        "hand",
        "deck",
    ]

    current = subprocess.run(
        [sys.executable, "-m", "diy.catalog", "--check", str(path)],
        capture_output=True,
        text=True,
    )
    assert current.returncode == 0, current.stderr

    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["events"][0] = "diy_catalog_stale_probe"
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    stale = subprocess.run(
        [sys.executable, "-m", "diy.catalog", "--check", str(path)],
        capture_output=True,
        text=True,
    )
    assert stale.returncode != 0
