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


def test_catalog_reads_registries_at_call_time(monkeypatch):
    from core.actions import ACTIONS
    from diy.catalog import build_catalog

    monkeypatch.setitem(ACTIONS, "diy_catalog_probe", lambda: None)
    assert "diy_catalog_probe" in build_catalog()["actions"]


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
