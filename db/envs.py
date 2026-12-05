"""对局环境（平衡性版本日期）的别名注册表与输入解析。

标准环境 = 最新一次平衡性调整或新卡加入的日期（代码中 env_date=None，
resolve_latest）。自由环境以 8 位日期（YYYYMMDD）或 6 位日期（YYMMDD，
按 20YY 展开）指定，常用环境可登记短别名：

    经典 = 公测 = 20191212        # 公测开服数据
    不夜之火 = 20200327           # 不夜之火版本（第三次平衡性调整 + 新包）
    月夜幻响 = 20200624           # 月夜幻响版本（平衡性调整 + 新包预留）
    沧海刀鸣 = 20200928           # 沧海刀鸣版本（平衡性调整 + 新包）
    吉运缘结 = 20201224           # 吉运缘结初始环境（新包已落地；别名保留 20201224）
    四相琉璃 = 20210330           # 四相琉璃版本（派系显示与两派构筑限制起点）

联机房间（server/room.py）与卡组构筑（client/deckbuilder.py）的环境输入
统一经 parse_env_input 解析、显示统一经 env_label。
"""
from __future__ import annotations

from db.schema import check_version_date

# 环境别名 → 日期（登记即生效，输入大小写不敏感。
# 同一日期可登记多个别名，env_label 显示取先登记者）
ENV_ALIASES: dict[str, int] = {
    "经典": 20191212,
    "公测": 20191212,
    "不夜之火": 20200327,
    "月夜幻响": 20200624,
    "沧海刀鸣": 20200928,
    "吉运缘结": 20201224,
    "四相琉璃": 20210330,
}

# 派系分界：原版游戏"式神派系"概念与标准卡组两派限制均自四相琉璃版本
# （20210330）引入；此前环境不显示派系，也不限制卡组派系数量。
# 数据层 faction 字段与引擎实体属性始终保留。
FACTION_MIN_DATE = 20210330


def available_env_dates(db) -> list[int]:
    """汇总别名与全部版本快照日期，供 GUI 环境选择器使用。"""
    dates = set(ENV_ALIASES.values())
    for raw in list(db.raw_cards.values()) + list(db.raw_shikigami.values()):
        for snapshot in raw.get("versions", {}).get("history", []):
            date = snapshot.get("date")
            if isinstance(date, int):
                dates.add(date)
    return sorted(dates)


def show_faction(date: int | None) -> bool:
    """该环境日期下是否显示式神派系：None（最新数据）或 >= 分界日期显示。"""
    return date is None or date >= FACTION_MIN_DATE


def parse_env_input(text: str) -> int | None:
    """解析环境输入：空串 → None（标准环境/最新）；别名（大小写不敏感）→
    对应日期；8 位数字（YYYYMMDD）或 6 位数字（YYMMDD，按 20YY 展开）→
    校验为合法日期。其余抛 ValueError。"""
    line = text.strip()
    if not line:
        return None
    alias = ENV_ALIASES.get(line.upper())
    if alias is not None:
        return alias
    if line.isdigit() and len(line) == 6:
        line = "20" + line
    try:
        return check_version_date(int(line))
    except ValueError:
        raise ValueError(
            "环境须为环境别名或合法日期（YYYYMMDD / YYMMDD）"
        ) from None


def env_label(date: int | None) -> str:
    """环境显示名：None → 标准(最新)；命中别名 → 经典(20191212)；否则日期串。"""
    if date is None:
        return "标准(最新)"
    for alias, d in ENV_ALIASES.items():
        if d == date:
            return f"{alias}({date})"
    return str(date)
