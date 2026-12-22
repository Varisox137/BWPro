"""式神录与构筑选择器共用的全内容描述筛选。"""
from __future__ import annotations

import re

from client.gui.mechanisms import card_mechanisms


def description_text(db, sid: int) -> str:
    """当前环境内该式神、所属/协战卡、衍生实体及专属机制的描述语料。"""
    definitions = [db.shikigami[sid]]
    definitions += [card for card in db.cards.values()
                    if sid in (card.shikigami, card.shikigami2)]
    definitions += [entity for entity in db.shikigami.values()
                    if entity.kind != "shikigami" and entity.id // 100 == sid]
    texts = []
    for definition in definitions:
        if definition.unreleased:
            continue
        if definition.text:
            texts.append(definition.text)
        texts.extend(item["text"] for item in card_mechanisms(definition, db=db)
                     if item.get("text"))
    return "\n".join(texts)


def description_matches(db, sid: int, query: str, pattern=None) -> bool:
    """query 为空恒真；pattern 由调用方用 re.compile 预编译并处理异常。"""
    if not query:
        return True
    text = description_text(db, sid)
    return (pattern.search(text) is not None if pattern is not None
            else query.casefold() in text.casefold())


def compile_description_regex(query: str, enabled: bool):
    """仅在启用且非空时编译；无效正则抛 re.error 由界面保留当前结果。"""
    return re.compile(query) if enabled and query else None
