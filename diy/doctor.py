"""在独立子进程中校验 DIY 包，隔离可信扩展的注册副作用。"""
from __future__ import annotations

import argparse
import contextlib
import json
from pathlib import Path
import subprocess
import sys


def _worker_command() -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable, "--diy-doctor-worker"]
    return [sys.executable, "-m", "diy.doctor", "--worker"]


def _run_isolated(request: dict) -> dict:
    try:
        completed = subprocess.run(
            _worker_command(),
            input=json.dumps(request),
            capture_output=True,
            text=True,
            timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ValueError(f"DIY 校验子进程失败：{error}") from error
    try:
        result = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        detail = completed.stderr.strip() or completed.stdout.strip()
        raise ValueError(f"DIY 校验子进程输出非法：{detail}") from error
    if not isinstance(result, dict):
        raise ValueError("DIY 校验子进程结果结构非法")
    if completed.returncode != 0:
        detail = result.get("error") or completed.stderr.strip() or "未知错误"
        raise ValueError(f"DIY 包校验失败：{detail}")
    return result


def validate_path_isolated(path: Path) -> dict:
    return _run_isolated({"path": str(Path(path))})


def validate_package_isolated(package: dict, *, root: Path | str | None = None) -> dict:
    request = {"package": package}
    if root is not None:
        request["root"] = str(Path(root))
    return _run_isolated(request)


def _result(pack_id: int, database) -> dict:
    return {
        "pack_id": pack_id,
        "shikigami": len(database.shikigami),
        "cards": len(database.cards),
    }


def _validate_path(path: Path) -> dict:
    from db.loader import CardDatabase
    from diy.runtime import _merge, _register_extensions
    from diy.sync import read_package

    package = read_package(path)
    _register_extensions(path)
    database = CardDatabase.load(path)
    _merge([CardDatabase.load(), database])
    return _result(package["pack_id"], database)


def _validate_package(package: dict, root: Path | None = None) -> dict:
    from core.events import CORE_EVENTS, EVENT_TIMING
    from diy.runtime import _merge, load_database
    from diy.store import downloaded_versions
    from diy.sync import (
        database_from_package,
        read_package,
        validate_capabilities,
        validate_package,
    )

    package = validate_package(package)
    databases = [load_database(include_downloaded=False)]
    trusted_events = set(CORE_EVENTS) | set(EVENT_TIMING)
    for path in downloaded_versions(root=root):
        existing = read_package(path)
        if existing["pack_id"] == package["pack_id"]:
            continue
        validate_capabilities(existing, trusted_events=trusted_events)
        databases.append(database_from_package(existing))
    validate_capabilities(package, trusted_events=trusted_events)
    database = database_from_package(package)
    databases.append(database)
    _merge(databases)
    return _result(package["pack_id"], database)


def _worker_main() -> int:
    protocol = sys.stdout
    try:
        with contextlib.redirect_stdout(sys.stderr):
            request = json.load(sys.stdin)
            if not isinstance(request, dict):
                raise ValueError("DIY 校验请求须为 JSON 对象")
            if set(request) == {"path"}:
                result = _validate_path(Path(request["path"]))
            elif set(request) == {"package"}:
                result = _validate_package(request["package"])
            elif set(request) == {"package", "root"}:
                result = _validate_package(request["package"], Path(request["root"]))
            else:
                raise ValueError("DIY 校验请求须且只须包含 path 或 package")
    except Exception as error:
        print(json.dumps({"error": str(error)}), file=protocol)
        return 1
    print(json.dumps(result), file=protocol)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="在隔离子进程中校验 DIY 内容包")
    parser.add_argument("path", nargs="?", type=Path, help="DIY 包目录")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        if args.path is not None:
            parser.error("--worker 不接受包目录参数")
        return _worker_main()
    if args.path is None:
        parser.error("缺少 DIY 包目录")
    try:
        result = validate_path_isolated(args.path)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    print(f"DIY 包 {result['pack_id']} 校验通过："
          f"{result['shikigami']} 个式神，{result['cards']} 张卡牌")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
