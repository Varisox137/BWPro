import json
import subprocess
import sys

import pytest
import yaml


def _invalid_card_schema(package):
    from diy.sync import read_package_data

    files = dict(package["files"])
    name = next(name for name in files if name.startswith("01_test/")
                and name != "01_test/shiki.yaml")
    card = yaml.safe_load(files[name])
    del card["versions"]["history"][0]["effects"]
    files[name] = yaml.safe_dump(card, allow_unicode=True, sort_keys=False)
    return read_package_data(files)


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


def test_doctor_path_validation_returns_package_counts(tmp_path):
    from diy.doctor import validate_path_isolated
    from tests.test_diy_sync import make_package, write_package

    pack_dir = write_package(tmp_path, make_package(211, cards=True))
    assert validate_path_isolated(pack_dir) == {
        "pack_id": 211,
        "shikigami": 1,
        "cards": 8,
    }


def test_doctor_path_failure_does_not_pollute_parent_registries(tmp_path):
    from core.actions import ACTIONS
    from core.events import EVENT_TIMING
    from diy.doctor import validate_path_isolated
    from tests.test_diy_sync import make_package, write_package

    package = make_package(212, cards=True, event="diy_doctor_probe")
    pack_dir = write_package(tmp_path, package)
    (pack_dir / "mechanisms.py").write_text(
        "from core.actions import register_action\n"
        "def _probe(game, ctx, *, targets):\n"
        "    return None\n"
        "register_action('diy_doctor_action_probe', _probe)\n",
        encoding="utf-8",
    )
    write_package(tmp_path, _invalid_card_schema(package))

    with pytest.raises(ValueError):
        validate_path_isolated(pack_dir)
    assert "diy_doctor_probe" not in EVENT_TIMING
    assert "diy_doctor_action_probe" not in ACTIONS


def test_doctor_protocol_validation_returns_package_counts():
    from core.events import EVENT_TIMING
    from diy.doctor import validate_package_isolated
    from tests.test_diy_sync import make_package

    package = make_package(213, cards=True, event="diy_doctor_protocol_probe")
    assert validate_package_isolated(package) == {
        "pack_id": 213,
        "shikigami": 1,
        "cards": 8,
    }
    assert "diy_doctor_protocol_probe" not in EVENT_TIMING


def test_doctor_protocol_validation_rejects_invalid_schema():
    from core.events import EVENT_TIMING
    from diy.doctor import validate_package_isolated
    from tests.test_diy_sync import make_package

    package = _invalid_card_schema(make_package(
        214, cards=True, event="diy_doctor_invalid_protocol_probe"))
    with pytest.raises(ValueError):
        validate_package_isolated(package)
    assert "diy_doctor_invalid_protocol_probe" not in EVENT_TIMING


def test_doctor_cli_reports_success_and_failure(tmp_path):
    from tests.test_diy_sync import make_package, write_package

    package = make_package(215, cards=True)
    pack_dir = write_package(tmp_path, package)
    success = subprocess.run(
        [sys.executable, "-m", "diy.doctor", str(pack_dir)],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert success.returncode == 0, success.stderr
    assert "215" in success.stdout
    assert "1" in success.stdout
    assert "8" in success.stdout

    write_package(tmp_path, _invalid_card_schema(package))
    failure = subprocess.run(
        [sys.executable, "-m", "diy.doctor", str(pack_dir)],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert failure.returncode != 0
    assert "effects" in failure.stderr
    assert failure.stderr.count("DIY 包校验失败：") == 1


def test_doctor_worker_redirects_validation_stdout(tmp_path):
    from tests.test_diy_sync import make_package, write_package

    pack_dir = write_package(tmp_path, make_package(216, cards=True))
    (pack_dir / "mechanisms.py").write_text(
        "print('diy_doctor_stdout_probe')\n", encoding="utf-8")
    completed = subprocess.run(
        [sys.executable, "-m", "diy.doctor", "--worker"],
        input=json.dumps({"path": str(pack_dir)}),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert completed.returncode == 0, completed.stderr
    assert json.loads(completed.stdout) == {
        "pack_id": 216,
        "shikigami": 1,
        "cards": 8,
    }
    assert "diy_doctor_stdout_probe" in completed.stderr


def test_import_package_rejects_invalid_package_without_writing(tmp_path):
    from diy.store import import_package
    from tests.test_diy_sync import make_package

    package = _invalid_card_schema(make_package(217, cards=True))
    source = tmp_path / "invalid.json"
    source.write_text(json.dumps(package, ensure_ascii=False), encoding="utf-8")
    root = tmp_path / "downloads"

    with pytest.raises(ValueError, match="effects"):
        import_package(source, root=root)
    assert not root.exists()


def test_import_package_failure_preserves_existing_version(tmp_path):
    from diy.store import downloaded_versions, import_package
    from diy.sync import read_package
    from tests.test_diy_sync import make_package

    package = make_package(218, cards=True)
    source = tmp_path / "valid.json"
    source.write_text(json.dumps(package, ensure_ascii=False), encoding="utf-8")
    root = tmp_path / "downloads"
    imported = import_package(source, root=root)

    invalid = _invalid_card_schema(make_package(218, cards=True, name="非法新版"))
    invalid_source = tmp_path / "invalid.json"
    invalid_source.write_text(json.dumps(invalid, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ValueError, match="effects"):
        import_package(invalid_source, root=root)

    assert downloaded_versions(root=root) == [imported]
    assert read_package(imported) == package
    assert len(list((root / "218").glob("*/.download.json"))) == 1


def test_import_package_does_not_execute_or_store_python(tmp_path):
    from diy.store import downloaded_versions, import_package
    from tests.test_diy_sync import make_package, write_package

    pack_dir = write_package(tmp_path / "source", make_package(219, cards=True))
    marker = tmp_path / "python-executed"
    (pack_dir / "mechanisms.py").write_text(
        "from pathlib import Path\n"
        f"Path({str(marker)!r}).write_text('bad')\n",
        encoding="utf-8",
    )
    root = tmp_path / "downloads"
    imported = import_package(pack_dir, root=root)

    assert not marker.exists()
    assert not list(imported.rglob("*.py"))
    assert downloaded_versions(root=root) == [imported]


@pytest.mark.parametrize("frozen", [False, True])
def test_doctor_worker_command_matches_runtime(monkeypatch, frozen):
    from diy import doctor

    commands = []
    monkeypatch.setattr(doctor.sys, "executable", "BWPro.exe")
    monkeypatch.setattr(doctor.sys, "frozen", frozen, raising=False)

    def run(command, **kwargs):
        commands.append(command)
        return subprocess.CompletedProcess(command, 0, stdout=json.dumps({
            "pack_id": 1, "shikigami": 0, "cards": 0,
        }), stderr="")

    monkeypatch.setattr(doctor.subprocess, "run", run)
    doctor.validate_package_isolated({})

    suffix = (["--diy-doctor-worker"] if frozen
              else ["-m", "diy.doctor", "--worker"])
    assert commands == [["BWPro.exe", *suffix]]


def test_launcher_dispatches_diy_doctor_before_gui(monkeypatch):
    import client.gui.app
    import diy.doctor
    from scripts import gui_launcher

    calls = []
    monkeypatch.setattr(
        gui_launcher.sys, "argv", ["BWPro.exe", "--diy-doctor-worker"])
    monkeypatch.setattr(
        diy.doctor, "_worker_main", lambda: calls.append("worker") or 0)
    monkeypatch.setattr(
        client.gui.app, "main",
        lambda **kwargs: pytest.fail("DIY worker 不得初始化 GUI"))

    assert gui_launcher.main() == 0
    assert calls == ["worker"]


def test_import_package_rejects_conflict_with_own_content(tmp_path, monkeypatch):
    from pathlib import Path

    from core.actions import ACTIONS
    from diy.store import import_package
    from tests.test_diy_sync import make_package, write_package

    shared_id = 130001
    home = Path.home()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    own_root = home / ".bwpro" / "diy" / "own"
    own_dir = write_package(
        own_root, make_package(220, shiki_id=shared_id, cards=True))
    (own_dir / "mechanisms.py").write_text(
        "from core.actions import register_action\n"
        "def _probe(game, ctx, *, targets):\n"
        "    return None\n"
        "register_action('diy_doctor_own_probe', _probe)\n",
        encoding="utf-8",
    )
    candidate = make_package(221, shiki_id=shared_id, cards=True)
    source = tmp_path / "candidate.json"
    source.write_text(json.dumps(candidate, ensure_ascii=False), encoding="utf-8")
    root = tmp_path / "downloads"

    with pytest.raises(ValueError, match=str(shared_id)):
        import_package(source, root=root)
    assert not root.exists()
    assert "diy_doctor_own_probe" not in ACTIONS


def test_import_package_rejects_conflict_with_existing_download(tmp_path):
    from diy.store import downloaded_versions, import_package
    from tests.test_diy_sync import make_package

    shared_id = 130101
    existing = make_package(222, shiki_id=shared_id, cards=True)
    existing_source = tmp_path / "existing.json"
    existing_source.write_text(json.dumps(existing, ensure_ascii=False), encoding="utf-8")
    root = tmp_path / "downloads"
    imported = import_package(existing_source, root=root)

    candidate = make_package(223, shiki_id=shared_id, cards=True)
    candidate_source = tmp_path / "candidate.json"
    candidate_source.write_text(json.dumps(candidate, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ValueError, match=str(shared_id)):
        import_package(candidate_source, root=root)

    assert downloaded_versions(root=root) == [imported]
    assert not (root / "223").exists()
