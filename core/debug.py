"""调试指令注册表。

调试指令通过 Game.apply 的 cmd dict 入口调用，op 以 "debug_" 开头。
设计目标：
- 可扩展：新增命令只需用 @debug_command 注册一个函数。
- 与正常指令协议隔离，便于服务端后续按环境启用/禁用。
- 本地调试/测试默认启用；authoritative 服务器应避免向客户端暴露这些 op。

注意：调试指令会绕过部分游戏规则（费用、等级、合法性检查等），仅用于开发、测试与复现。
"""
from __future__ import annotations

from typing import Any, Callable

from core.model import CardInstance, ExecContext, PlayerState, Ref, ShikigamiState

DEBUG_COMMANDS: dict[str, Callable] = {}


def debug_command(name: str) -> Callable:
    """注册一个调试指令。"""
    def deco(fn: Callable) -> Callable:
        DEBUG_COMMANDS[name] = fn
        return fn
    return deco


@debug_command("give_card")
def cmd_give_card(game, ctx, *, player: int, card_id: int, zone: str = "hand", count: int = 1) -> None:
    """生成 count 张 card_id 到 player 的指定区域（zone 不存在则创建）。"""
    if not (0 <= player < len(game.state.players)):
        raise ValueError(f"玩家下标越界: {player}")
    if card_id not in game.db.cards:
        raise ValueError(f"卡牌 id 不存在: {card_id}")
    p = game.state.players[player]
    for _ in range(count):
        card = CardInstance(uid=game.state.next_uid, id=card_id)
        game.state.next_uid += 1
        game.move_card(p, card, zone)
    game._log(f"[调试] 给 {p.name} 的 {zone} 生成了 {count} 张 {game.db.cards[card_id].name}")


@debug_command("set_stat")
def cmd_set_stat(game, ctx, *, target: dict, key: str, value: Any) -> None:
    """直接修改实体属性。

    target: {player, shikigami?} 的字典，会被解析为 Ref。
    key 支持：
      - 牌手：health, max_health, orb, shield, defeated
      - 式神：health, max_health, base_power, perm_power, temp_power, shield,
              level, defeated, despawned, revive_countdown
    value 类型需与字段匹配（bool 用于 defeated/despawned）。
    """
    ref = Ref(**target)
    p = game.state.players[ref.player]
    if ref.shikigami is None:
        _set_player_stat(p, key, value)
    else:
        s = p.shikigami[ref.shikigami]
        _set_shikigami_stat(s, key, value)
    game._log(f"[调试] 设置 {ref} 的 {key} = {value}")


def _set_player_stat(p: PlayerState, key: str, value: Any) -> None:
    allowed = {"health", "max_health", "orb", "shield", "defeated"}
    if key not in allowed:
        raise ValueError(f"牌手不支持修改的属性: {key}（支持: {allowed}）")
    if key == "defeated" and not isinstance(value, bool):
        raise ValueError("defeated 必须是 bool")
    setattr(p, key, value)


def _set_shikigami_stat(s: ShikigamiState, key: str, value: Any) -> None:
    allowed = {
        "health", "max_health", "base_power", "perm_power", "temp_power",
        "shield", "level", "defeated", "despawned", "revive_countdown",
    }
    if key not in allowed:
        raise ValueError(f"式神不支持修改的属性: {key}（支持: {allowed}）")
    if key in ("defeated", "despawned") and not isinstance(value, bool):
        raise ValueError(f"{key} 必须是 bool")
    setattr(s, key, value)


@debug_command("play_card")
def cmd_play_card(game, ctx, *, player: int, uid: int, target: dict | None = None,
                  play_method: str | None = None) -> None:
    """强制模拟一次主动使用牌：跳过费用、等级、目标合法性检查。

    卡牌必须存在于玩家的某个区域中（可用 debug_give_card 生成）。
    若指定 play_method，则使用该方式的效果块；否则使用卡牌基础效果。
    """
    if not (0 <= player < len(game.state.players)):
        raise ValueError(f"玩家下标越界: {player}")
    p = game.state.players[player]
    card = next((c for zone in p.zones.values() for c in zone if c.uid == uid), None)
    if card is None:
        raise ValueError(f"玩家 {player} 各区域中找不到 uid={uid} 的卡牌")
    cdef = game.db.cards[card.id]
    method = None
    if play_method is not None:
        method = next((m for m in game._card_methods(p, cdef) if m.id == play_method),
                      None)  # 含光环授予方式（御馔津符咒爆能）
        if method is None:
            raise ValueError(f"卡牌 {cdef.name} 没有使用方式 {play_method}")

    # 确定 source：中立牌无来源，否则按所属式神查找局内下标
    si: int | None = None
    if cdef.shikigami is not None:
        si = game._find_shikigami(p, cdef.shikigami)
    source = Ref(player=player, shikigami=si) if si is not None else None

    chosen: list[Ref] = [Ref(**target)] if target else []
    game.move_card(p, card, "graveyard")
    how = f"（{method.text or method.id}）" if method else ""
    game._log(f"[调试] {p.name} 强制使用【{cdef.name}】{how}")
    block = method.effects if (method and method.effects is not None) else cdef.effects

    game._resolve_block(block, ExecContext(controller=player, source=source, card=card, chosen=chosen))
    game.emit("on_card_played", player=player, uid=uid)


@debug_command("assault")
def cmd_assault(game, ctx, *, player: int, index: int) -> None:
    """强制模拟一次出击：跳过鬼火、出击次数、0 级等检查，走完整战斗流程。"""
    if not (0 <= player < len(game.state.players)):
        raise ValueError(f"玩家下标越界: {player}")
    p = game.state.players[player]
    if not (0 <= index < len(p.shikigami)):
        raise ValueError(f"式神下标越界: {index}")
    s = p.shikigami[index]
    game._log(f"[调试] {p.name} 强制让 {game.db.shikigami[s.id].name} 出击")
    game._resolve_combat(Ref(player=player, shikigami=index), s)


@debug_command("grant_keyword")
def cmd_grant_keyword(game, ctx, *, target: dict, keyword: str,
                      cls: str | None = None, remove: bool = False) -> None:
    """授予/移除式神一个关键字实例（cls: one_shot/continuous/perm，缺省按天然类别）。"""
    ref = Ref(**target)
    if ref.shikigami is None:
        raise ValueError("grant_keyword 的目标必须是式神")
    s = game.state.players[ref.player].shikigami[ref.shikigami]
    name = game.db.shikigami[s.id].name
    if remove:
        game._remove_keyword(s, keyword, cls)
        game._log(f"[调试] 移除了 {name} 的关键字 {keyword}")
    else:
        actual = game._grant_keyword(s, keyword, cls)
        game._log(f"[调试] 给 {name} 授予了关键字 {keyword}（{actual}）")


@debug_command("move")
def cmd_move(game, ctx, *, player: int, index: int) -> None:
    """强制移动式神（测试用）：从准备区移入战斗区，或使战斗区召唤物离场。

    普通式神从战斗区主动退回准备区的规则待"移动事件"落地；
    当前仅支持进入战斗区与召唤物离场。
    """
    if not (0 <= player < len(game.state.players)):
        raise ValueError(f"玩家下标越界: {player}")
    p = game.state.players[player]
    if not (0 <= index < len(p.shikigami)):
        raise ValueError(f"式神下标越界: {index}")
    s = p.shikigami[index]
    if p.combat_index == index:
        if s.home_slot is None:
            game._retreat(p, index)
        else:
            raise ValueError("debug_move 暂不支持普通式神从战斗区主动退回")
    else:
        game._enter_combat(p, index)
    game._log(f"[调试] {p.name} 移动了 {game.db.shikigami[s.id].name}")


@debug_command("draw")
def cmd_draw(game, ctx, *, player: int, count: int = 1) -> None:
    """强制抽牌：不经过回合开始阶段，也不判负（牌库为空时只抽剩余牌）。"""
    if not (0 <= player < len(game.state.players)):
        raise ValueError(f"玩家下标越界: {player}")
    p = game.state.players[player]
    actual = min(count, len(p.deck))
    for _ in range(actual):
        game.move_card(p, p.deck[0], "hand")
    game._log(f"[调试] {p.name} 强制抽了 {actual} 张牌")
    game.emit("on_draw", player=player, count=actual)


@debug_command("set_turn")
def cmd_set_turn(game, ctx, *, active: int | None = None, turn: int | None = None) -> None:
    """直接设置当前回合方与/或半回合计数（用于测试回合边界）。"""
    if active is not None:
        if active not in (0, 1):
            raise ValueError("active 必须是 0 或 1")
        game.state.active = active
    if turn is not None:
        game.state.turn = turn
    game._log(f"[调试] 设置 active={game.state.active}, turn={game.state.turn}")


@debug_command("skip_upgrade")
def cmd_skip_upgrade(game, ctx) -> None:
    """调试：跳过当前升级阶段（仅用于测试）。"""
    from core.engine import IllegalAction

    if game.state.phase != "upgrade":
        raise IllegalAction("当前不在升级阶段")
    game.state.phase = "battle"
    game._log("[调试] 跳过升级阶段")


# ---------- 运维调试控制台的文本指令解析（不含交互循环） ----------

DEBUG_HELP = """调试指令：give_card / set_stat / grant / ungrant / play_card / assault /
  draw / set_turn / set_rng_seed（仅未开局）；target 代码 s/e + 0（牌手）或 1 基座次序号。"""


def parse_ref(code: str, active: int) -> Ref:
    """把 s/e 前缀与 1 基座次代码解析为引擎 Ref。"""
    code = code.strip().lower()
    if code[0] == "e":
        player, rest = 1 - active, code[1:]
    elif code[0] == "s":
        player, rest = active, code[1:]
    else:
        raise ValueError(f"目标代码须以 s（己方）或 e（敌方）开头：{code!r}")
    if rest == "0":
        return Ref(player=player)
    return Ref(player=player, shikigami=int(rest) - 1)


def _parse_value(s: str) -> bool | int | str:
    sl = s.lower()
    if sl == "true":
        return True
    if sl == "false":
        return False
    try:
        return int(s)
    except ValueError:
        return s


def run_debug(game, args: list[str]) -> dict:
    """把运维控制台的 debug 文本参数解析为 engine 可执行的 cmd dict。"""
    if not args or args[0] in ("help", "h"):
        print(DEBUG_HELP)
        return {}
    sub = args[0].lower()
    rest = args[1:]

    def need(n: int) -> None:
        if len(rest) < n:
            raise ValueError(f"{sub} 需要至少 {n} 个参数")

    if sub == "set_rng_seed":
        need(1)
        return {"op": "debug_set_rng_seed", "args": {"seed": int(rest[0])}}
    if sub == "give_card":
        need(2)
        return {"op": "debug_give_card", "args": {
            "player": int(rest[0]), "card_id": int(rest[1]),
            "zone": rest[2] if len(rest) > 2 else "hand",
            "count": int(rest[3]) if len(rest) > 3 else 1,
        }}
    if sub == "set_stat":
        need(3)
        return {"op": "debug_set_stat", "args": {
            "target": parse_ref(rest[0], game.state.active).model_dump(),
            "key": rest[1], "value": _parse_value(rest[2]),
        }}
    if sub == "play_card":
        need(2)
        return {"op": "debug_play_card", "args": {
            "player": int(rest[0]), "uid": int(rest[1]),
            "target": parse_ref(rest[2], int(rest[0])).model_dump() if len(rest) > 2 else None,
            "play_method": rest[3] if len(rest) > 3 else None,
        }}
    if sub == "assault":
        need(2)
        return {"op": "debug_assault",
                "args": {"player": int(rest[0]), "index": int(rest[1])}}
    if sub in ("grant", "ungrant"):
        need(2)
        args_out: dict = {
            "target": parse_ref(rest[0], game.state.active).model_dump(),
            "keyword": rest[1],
        }
        if sub == "grant" and len(rest) > 2:
            args_out["cls"] = rest[2]
        if sub == "ungrant":
            args_out["remove"] = True
        return {"op": "debug_grant_keyword", "args": args_out}
    if sub == "draw":
        need(1)
        return {"op": "debug_draw", "args": {
            "player": int(rest[0]), "count": int(rest[1]) if len(rest) > 1 else 1,
        }}
    if sub == "set_turn":
        args_out: dict = {}
        if len(rest) > 0:
            args_out["active"] = int(rest[0])
        if len(rest) > 1:
            args_out["turn"] = int(rest[1])
        return {"op": "debug_set_turn", "args": args_out}
    raise ValueError(f"未知调试子命令: {sub}")
