"""构建 BWPro Windows 独立 onedir GUI，打包 ZIP 并执行离屏冒烟测试。

用法（Windows Git Bash）：
    PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe scripts/build_exe.py
    # 仅构建，不运行产物：
    PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe scripts/build_exe.py --no-smoke
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from client.gui.portrait import bwpdiy_code_root  # noqa: E402
from core.version import VERSION  # noqa: E402

EXE_NAME = f"BWPro-v{VERSION}"


def _prune_releases(releases: Path, keep: Path) -> None:
    """仅保留本次 ZIP 与校验；其他版本和游离 SHA-256 全部清理。"""
    checksum = keep.with_name(keep.name + ".sha256")
    for path in releases.iterdir():
        if path in (keep, checksum):
            continue
        if re.fullmatch(r"BWPro-v\d+\.\d+\.\d+\.(?:exe|zip)", path.name) \
                or path.suffix == ".sha256":
            path.unlink(missing_ok=True)


def _add_data(source: Path, destination: str) -> list[str]:
    return ["--add-data", f"{source}{os.pathsep}{destination}"]


# BWPDIY 渲染目录 + GUI 直接读取的目录；packs/ref、PSD 等开发素材不入包。
_ASSET_DIRS = (
    "animations", "assault", "badges", "cardbacks", "dice", "portraits", "factions",
    "fonts", "frames", "icons", "levels", "mech", "misc", "numbers", "rarity",
    "signs", "stats", "turn_buttons",
)


def _runtime_assets():
    yield ROOT / "assets" / "app_icon.ico"
    for directory in _ASSET_DIRS:
        for path in sorted((ROOT / "assets" / directory).rglob("*")):
            if not path.is_file():
                continue
            # 无名卡背不参与选择；骰子与 misc 仅保留当前实际使用的命名资源。
            if directory == "cardbacks" and re.fullmatch(r"[0-9a-fA-F]{6,}", path.stem):
                continue
            if directory == "dice" and not path.stem.startswith("black_"):
                continue
            if directory == "misc" and path.name != "unyielding.png":
                continue
            yield path


def _datas_args() -> list[str]:
    """内嵌运行素材、正式 yaml、标准卡图与默认布局；不含开发素材或 DIY 内容。"""
    args: list[str] = []
    for path in _runtime_assets():
        args += _add_data(path, str(path.relative_to(ROOT).parent))
    for directory, suffixes in ((ROOT / "db", {".yaml"}),
                                (ROOT / "library", {".png", ".yaml"})):
        for path in sorted(directory.rglob("*")):
            if path.is_file() and path.suffix.lower() in suffixes:
                args += _add_data(path, str(path.relative_to(ROOT).parent))
    code_root = bwpdiy_code_root(ROOT)
    default_layout = code_root / "bwpdiy" / "render" / "default_layout.json"
    args += _add_data(default_layout, "bwpdiy/render")
    args += _add_data(ROOT / "diy" / "DIY指南.md", "diy")
    return args


def _build() -> Path:
    import PyInstaller.__main__

    code_root = bwpdiy_code_root(ROOT)
    args = [
        str(ROOT / "scripts" / "gui_launcher.py"),
        "--name", EXE_NAME,
        "--onedir",
        "--windowed",
        "--icon", str(ROOT / "assets" / "app_icon.ico"),
        "--noconfirm",
        "--clean",
        "--paths", str(ROOT),
        "--paths", str(code_root),
        "--collect-submodules", "bwpdiy",
        "--distpath", str(ROOT / "dist"),
        "--workpath", str(ROOT / "build"),
        "--specpath", str(ROOT / "build"),
    ]
    args += _datas_args()
    PyInstaller.__main__.run(args)
    return ROOT / "dist" / EXE_NAME / f"{EXE_NAME}.exe"


def _archive_release(executable: Path, destination: Path) -> None:
    """ZIP 保留 onedir 顶层目录，解包后可直接运行其中的主体 EXE。"""
    with zipfile.ZipFile(
            destination, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(executable.parent.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(executable.parent.parent))


def _smoke_test(executable: Path) -> None:
    smoke_home = ROOT / "build" / "smoke_home"
    smoke_home.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update({
        "QT_QPA_PLATFORM": "offscreen",
        "HOME": str(smoke_home),
        "USERPROFILE": str(smoke_home),
        "PYTHONIOENCODING": "utf-8",
    })
    command = [str(executable), "--smoke-test"]
    cache_dir = smoke_home / ".bwpro" / "cardart"
    subprocess.run(command, cwd=smoke_home, env=env, check=True, timeout=180)
    first_pngs = set(cache_dir.glob("*.png"))
    subprocess.run(command, cwd=smoke_home, env=env, check=True, timeout=180)
    second_pngs = set(cache_dir.glob("*.png"))
    added = second_pngs - first_pngs
    assert not added, f"第二次启动新增卡图缓存：{sorted(path.name for path in added)}"
    manifest = json.loads((cache_dir / "manifest.json").read_text(encoding="utf-8"))
    stats = manifest["stats"]
    assert stats["total"] > 0 and stats["failed"] == 0, stats
    assert stats["skipped"] == stats["total"], stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-smoke", action="store_true", help="构建后不运行离屏冒烟测试")
    options = parser.parse_args(argv)
    built = _build()
    releases = ROOT / "releases"
    releases.mkdir(exist_ok=True)
    destination = releases / f"{EXE_NAME}.zip"
    _archive_release(built, destination)
    digest = hashlib.sha256(destination.read_bytes()).hexdigest()
    checksum = destination.with_name(destination.name + ".sha256")
    checksum.write_text(f"{digest}  {destination.name}\n", encoding="utf-8", newline="\n")
    _prune_releases(releases, destination)
    if not options.no_smoke:
        _smoke_test(built)
    print(f"已输出：{destination}（{destination.stat().st_size / 1024 / 1024:.1f} MB）")
    print(f"SHA-256：{checksum}")
    if not options.no_smoke:
        print("离屏冒烟测试：通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
