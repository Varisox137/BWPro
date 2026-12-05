"""本地卡组存储：本地数据目录 ~/.bwpro/ 下的 decks.json。

格式（v3，不向前兼容——旧版本文件视为格式异常，提示并删除）：
    {"version": 3,
     "decks": [[is_standard, {"name": str, "groups": groups, "env": int|null}], ...]}
其中 groups 为 db/deckcode.py 的分组结构 [[shiki_id, [card_id, ...]], ...]；
env 为该卡组的构筑环境（平衡性版本日期 YYYYMMDD，null = 最新数据），构筑/校验
均按 db.at_date(env) 解析（db/versioning.py）；is_standard 默认表示"是否满足天梯组卡
规则"，加载/保存按调用方指定规则与卡牌数据库（含环境）重新校验；rules=None 时
仅校验当前环境可用性与卡牌归属（规则/数据变更后标记自动刷新）。

文件数据不符合应有格式：提示"本地卡组文件异常"并删除该文件（返回空列表）。
保存为原子写入；文件/目录不存在时自动创建。

旧路径 ~/.bwp.decks.json 读取时一次性自动迁移：新文件不存在且旧文件存在时，
复制到新路径后删除旧文件（迁移失败仅提示并回退旧路径，不阻塞读写）。
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

from db import deckcode
from db.deck import STANDARD_RULES, DeckRules, standard_rules_for, validate_deck
from db.schema import check_version_date

DATA_DIR = Path.home() / ".bwpro"
PATH = DATA_DIR / "decks.json"
LEGACY_PATH = Path.home() / ".bwp.decks.json"


def _migrate_legacy(path: Path) -> Path:
    """旧路径一次性迁移：新文件不存在且旧文件存在时，复制后删旧。

    仅对默认路径生效（测试传入的显式路径不触发）；返回实际应读写的路径
    （迁移失败时回退旧路径，仅提示，不抛异常）。
    """
    if path != PATH or path.exists() or not LEGACY_PATH.exists():
        return path
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(LEGACY_PATH, path)
        LEGACY_PATH.unlink()
    except OSError as e:
        print(f"本地卡组文件迁移失败（{e}），仍使用旧文件：{LEGACY_PATH}")
        return LEGACY_PATH
    return path


def _valid_groups(g) -> bool:
    return (isinstance(g, list) and bool(g) and all(
        isinstance(item, list) and len(item) == 2
        and isinstance(item[0], int)
        and isinstance(item[1], list)
        and all(isinstance(x, int) for x in item[1])
        for item in g))


def check_deck(db, groups: list, rules: DeckRules = STANDARD_RULES,
               env: int | None = None) -> bool:
    """按条目 env 解析数据并校验；默认 STANDARD_RULES 表示按各条目环境生成标准规则，
    显式传入规则对象则原样使用（调用方可据此强制当前对局环境的规则）。"""
    ids = [sid for sid, _ in groups]
    cards = [cid for _, cs in groups for cid in cs]
    edb = db.at_date(env) if env else db
    if rules is STANDARD_RULES:
        rules = standard_rules_for(env)
    if rules is None:
        try:
            deckcode.available_deck_from_code(edb, deckcode.encode_deck(groups))
        except ValueError:
            return False
        return True
    return not validate_deck(edb, ids, cards, rules)


def entry_deck(entry: dict) -> tuple[list[int], list[int]]:
    """条目 → (式神 ids, 卡牌 ids)。"""
    groups = entry["groups"]
    return [sid for sid, _ in groups], [cid for _, cs in groups for cid in cs]


def entry_code(entry: dict) -> str:
    """条目 → 卡组码（导出/分享/联机提交用）。"""
    return deckcode.encode_deck(entry["groups"])


def load_decks(db, path: Path = PATH,
               rules: DeckRules = STANDARD_RULES) -> list[dict]:
    """读取全部本地卡组并按当前规则重新校验 is_standard。

    文件不存在返回 []；数据格式不符：提示"本地卡组文件异常"并删除该文件。
    返回条目：{"name": str, "groups": [...], "standard": bool}。
    """
    path = _migrate_legacy(path)
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    except OSError as e:
        print(f"本地卡组文件异常（{e}），已删除：{path}")
        _delete(path)
        return []
    try:
        payload = json.loads(raw)
        if not isinstance(payload, dict) or payload.get("version") != 3:
            raise TypeError("文件版本不是 v3")
        decks_raw = payload["decks"]
        if not isinstance(decks_raw, list):
            raise TypeError("decks 不是列表")
        entries = []
        for item in decks_raw:
            standard_flag, d = item
            if not isinstance(standard_flag, bool) or not isinstance(d, dict):
                raise TypeError("条目结构非法")
            name, groups = d["name"], d["groups"]
            env = d.get("env")
            if env is not None:
                check_version_date(env)  # 非法环境日期 = 文件异常
            if not isinstance(name, str) or not _valid_groups(groups):
                raise TypeError("条目结构非法")
            entries.append({"name": name, "groups": groups, "env": env,
                            "standard": check_deck(db, groups, rules, env)})
    except Exception:
        print(f"本地卡组文件异常，已删除：{path}")
        _delete(path)
        return []
    return entries


def save_decks(db, decks: list[dict], path: Path = PATH,
               rules: DeckRules = STANDARD_RULES) -> None:
    """保存全部本地卡组（v3 格式，含各卡组环境 env）：写入前按当前规则与各卡组
    环境重新校验 is_standard；原子写入（先写临时文件再替换）；文件/目录不存在时
    自动创建。"""
    payload = json.dumps({
        "version": 3,
        "decks": [[check_deck(db, e["groups"], rules, e.get("env")),
                   {"name": e["name"], "groups": e["groups"],
                    "env": e.get("env")}] for e in decks],
    }, ensure_ascii=False, indent=1)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(payload, encoding="utf-8")
    os.replace(tmp, path)


def _delete(path: Path) -> None:
    try:
        path.unlink()
    except OSError:
        pass
