"""Windows 独立 exe 构建的资源收集契约。"""
import importlib
import os
from pathlib import Path

import pytest


def test_exe_data_include_only_standalone_runtime_resources():
    build = importlib.import_module("scripts.build_exe")
    args = build._datas_args()
    values = [args[index + 1] for index, arg in enumerate(args) if arg == "--add-data"]
    sources = [Path(value.split(os.pathsep, 1)[0]) for value in values]
    assets = build.ROOT / "assets"

    assert assets / "levels" / "base.png" in sources
    assert assets / "animations" / "won.png" in sources
    assert assets / "cardbacks" / "月明风清.png" in sources
    assert assets / "turn_buttons" / "01cdff18.png" in sources
    assert assets / "dice" / "black_1.png" in sources
    assert assets / "misc" / "unyielding.png" in sources
    assert assets / "portraits" / "portrait_highlight.png" in sources
    assert not any(assets / "duo" in path.parents for path in sources)
    assert assets / "app_icon.ico" in sources
    assert any(path.parent == assets / "fonts" for path in sources)
    assert any(build.ROOT / "db" in path.parents and path.suffix == ".yaml"
               for path in sources)
    assert not any(build.ROOT / "db" in path.parents and path.suffix == ".py"
                   for path in sources)
    assert not any(build.ROOT / "diy" / "content" in path.parents
                   for path in sources)
    assert any(build.ROOT / "library" in path.parents for path in sources)
    assert build.ROOT / "diy" / "DIY指南.md" in sources
    code_root = build.bwpdiy_code_root(build.ROOT)
    assert code_root / "bwpdiy" / "render" / "default_layout.json" in sources

    excluded = (
        assets / "layout.json", assets / "app_icon.png",
        assets / "packs" / "经典.png", assets / "ref" / "爆能使用.png",
        assets / "协战牌模板.psd",
        assets / "百闻牌DIY模板整合（更新战力、乏力标识）BY 鹿倉暦.psd",
        assets / "cardbacks" / "f8694068.png",
        assets / "dice" / "golden_1.png", assets / "misc" / "shop.png",
    )
    assert all(path not in sources for path in excluded)


def test_exe_build_uses_local_application_icon(monkeypatch):
    build = importlib.import_module("scripts.build_exe")
    import PyInstaller.__main__

    calls = []
    monkeypatch.setattr(PyInstaller.__main__, "run", calls.append)
    build._build()

    args = calls[0]
    assert "--onedir" in args
    assert "--onefile" not in args
    assert "--icon" in args
    icon = Path(args[args.index("--icon") + 1])
    assert icon == build.ROOT / "assets" / "app_icon.ico"
    assert icon.is_file()


@pytest.mark.parametrize(("second_start_adds_png", "skipped"), [
    (False, 1),
    (True, 1),
    (False, 0),
])
def test_exe_smoke_requires_cache_reuse_and_skipped_manifest(
        tmp_path, monkeypatch, second_start_adds_png, skipped):
    import json
    import subprocess
    build = importlib.import_module("scripts.build_exe")
    monkeypatch.setattr(build, "ROOT", tmp_path)
    runs = []

    def run(command, cwd, env, check, timeout):
        assert check is True and timeout == 180
        runs.append((command, cwd, env["HOME"], env["USERPROFILE"]))
        cache = Path(env["HOME"]) / ".bwpro" / "cardart"
        cache.mkdir(parents=True, exist_ok=True)
        if len(runs) == 1:
            (cache / "card.png").write_bytes(b"png")
        elif second_start_adds_png:
            (cache / "second.png").write_bytes(b"png")
        (cache / "manifest.json").write_text(json.dumps({
            "stats": {"total": 1, "succeeded": 1, "failed": 0, "skipped": skipped},
        }), encoding="utf-8")

    monkeypatch.setattr(subprocess, "run", run)
    if second_start_adds_png or not skipped:
        with pytest.raises(AssertionError):
            build._smoke_test(tmp_path / "BWPro.exe")
    else:
        build._smoke_test(tmp_path / "BWPro.exe")

    assert len(runs) == 2
    assert runs[0] == runs[1]


def test_exe_smoke_requires_libyaml(monkeypatch):
    import yaml
    from scripts import gui_launcher

    monkeypatch.setattr(yaml, "__with_libyaml__", False)
    monkeypatch.setattr(
        "PySide6.QtWidgets.QApplication",
        lambda *_args: pytest.fail("libyaml 检查应先于 GUI 初始化"))
    with pytest.raises(AssertionError, match="libyaml"):
        gui_launcher._smoke_test()


def test_exe_version_uses_shared_runtime_constant():
    build = importlib.import_module("scripts.build_exe")
    from core.version import VERSION

    assert build.VERSION == VERSION == "0.8.0"
    assert build.EXE_NAME == "BWPro-v0.8.0"


def test_launcher_dispatches_apply_update_before_gui(monkeypatch):
    import client.update
    from scripts import gui_launcher

    calls = []
    monkeypatch.setattr(
        client.update, "apply_update_command", lambda args: calls.append(args) or 0)
    monkeypatch.setattr(
        gui_launcher.sys, "argv",
        ["BWPro.exe", "--apply-update", "12", "target", "new", "abc"])
    monkeypatch.setattr(
        gui_launcher, "_smoke_test", lambda: pytest.fail("更新模式不得进入 GUI 冒烟"))

    assert gui_launcher.main() == 0
    assert calls == [["12", "target", "new", "abc"]]


def test_launcher_passes_hidden_cleanup_to_normal_gui_startup(monkeypatch, tmp_path):
    import client.gui.app
    from scripts import gui_launcher

    updater_dir = tmp_path / "bwpro-update-test"
    calls = []
    monkeypatch.setattr(
        gui_launcher.sys, "argv",
        ["BWPro.exe", "--cleanup-update", "88", str(updater_dir)])
    monkeypatch.setattr(
        client.gui.app, "main", lambda *, cleanup=None: calls.append(cleanup) or 0)
    monkeypatch.setattr(
        gui_launcher, "_smoke_test", lambda: pytest.fail("清理参数不得进入 GUI 冒烟"))

    assert gui_launcher.main() == 0
    assert calls == [(88, updater_dir)]


def test_exe_prunes_releases_before_smoke_failure(tmp_path, monkeypatch):
    build = importlib.import_module("scripts.build_exe")
    built = tmp_path / "dist" / "BWPro-v0.3.5" / "BWPro-v0.3.5.exe"
    built.parent.mkdir(parents=True)
    built.write_bytes(b"new")
    internal = built.parent / "_internal" / "assets" / "base.png"
    internal.parent.mkdir(parents=True)
    internal.write_bytes(b"asset")
    old = tmp_path / "releases" / "BWPro-v0.3.4.exe"
    old.parent.mkdir()
    old.write_bytes(b"old")
    old.with_name(old.name + ".sha256").write_text("old", encoding="utf-8")
    monkeypatch.setattr(build, "ROOT", tmp_path)
    monkeypatch.setattr(build, "EXE_NAME", "BWPro-v0.3.5")
    monkeypatch.setattr(build, "_build", lambda: built)

    def fail_smoke(_executable):
        raise RuntimeError("smoke failed")

    monkeypatch.setattr(build, "_smoke_test", fail_smoke)
    with pytest.raises(RuntimeError, match="smoke failed"):
        build.main([])

    assert not old.exists()
    assert not old.with_name(old.name + ".sha256").exists()
    import zipfile

    released = tmp_path / "releases" / "BWPro-v0.3.5.zip"
    assert released.is_file()
    with zipfile.ZipFile(released) as archive:
        assert set(archive.namelist()) == {
            "BWPro-v0.3.5/BWPro-v0.3.5.exe",
            "BWPro-v0.3.5/_internal/assets/base.png",
        }
    assert released.with_name(released.name + ".sha256").is_file()


def test_prune_releases_keeps_only_current_zip_and_checksum(tmp_path):
    build = importlib.import_module("scripts.build_exe")
    keep = tmp_path / "BWPro-v0.6.0.zip"
    keep.write_bytes(b"current")
    keep.with_name(keep.name + ".sha256").write_text("current", encoding="utf-8")
    for name in ("BWPro-v0.5.0.zip", "BWPro-v0.5.1.zip",
                 "BWPro-v0.6.0.exe", "BWPro-v0.4.1.exe"):
        (tmp_path / name).write_bytes(b"old")
    for name in ("BWPro-v0.5.0.zip.sha256", "BWPro-v0.6.0.exe.sha256",
                 "orphan.sha256"):
        (tmp_path / name).write_text("old", encoding="utf-8")
    unrelated = tmp_path / "notes.txt"
    unrelated.write_text("保留", encoding="utf-8")

    build._prune_releases(tmp_path, keep)

    assert {path.name for path in tmp_path.iterdir()} == {
        keep.name, keep.name + ".sha256", "notes.txt"}
    assert unrelated.read_text(encoding="utf-8") == "保留"
