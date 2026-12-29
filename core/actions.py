"""原子动作（Action）注册表：卡牌效果的唯一执行原语。

每张卡牌的效果 = 若干 Action 的有序组合（见 db.schema.EffectBlock）。
新增动作 = 用 @action 注册一个函数，引擎主循环无需改动；
自定义卡牌 DSL（diy/）将来也只允许编译到这张注册表内的原语。

函数签名：fn(game, ctx, *, targets: list[Ref], **params)
- game:    core.engine.Game（可用 game.state / game.emit / game.deal_to_*）
- ctx:     core.engine.ExecContext（controller / source / card / event / chosen）
- targets: 本步已解析的目标列表（无目标则为空列表）
- params:  YAML 中该 step 的其余字段（如 amount、count）
"""
from __future__ import annotations

from dataclasses import replace as replace_context
from typing import Callable

from core import targets as target_rules
from core.model import CardInstance, ExecContext, PlayerState, Ref, ShikigamiState

ACTIONS: dict[str, Callable] = {}


def register_action(name: str, fn: Callable) -> Callable:
    existing = ACTIONS.get(name)
    if existing is not None and existing is not fn:
        raise ValueError(f"动作注册名冲突: {name}")
    ACTIONS[name] = fn
    return fn


def action(name: str) -> Callable:
    def deco(fn: Callable) -> Callable:
        return register_action(name, fn)

    return deco


def _luck_amount(game, ctx, amount: int, amount_ctx: str | None,
                 amount_ext: str | None, amount_ext_source: str | None) -> int:
    """伤害类 op 的数值扩展（契约 §3.4，只增不改）：
    - amount_ctx：<ctx变量>：累加效果上下文变量（luck_roll 写入的 luck_dice，骰子炸弹）；
    - amount_ext：<key>：累加 ext 计数——默认读来源式神所属牌手 ext（谁还不听话
      dice_six_count）；amount_ext_source="shikigami" 改读来源式神 ext（聚气
      yaohu_dmg_bonus）。
    """
    if amount_ctx is not None:
        amount += int((ctx.memo or {}).get(amount_ctx, 0))
    if amount_ext is not None:
        holder: dict | None = None
        if amount_ext_source == "shikigami" and ctx.source is not None \
                and ctx.source.shikigami is not None:
            holder = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami].ext
        if holder is None:
            pi = ctx.source.player if ctx.source is not None else ctx.controller
            holder = game.state.players[pi].ext
        amount += int(holder.get(amount_ext, 0))
    return amount


def _target_amount(game, raw: dict, ref: Ref) -> int:
    """逐目标动态数值求值（amount={"health_of"/"half_health_of"/"power_of": "target"}）：
    按目标角色当前生命/力量求值——"一半"向下取整；power_of 仅式神目标有效（牌手
    无力量，计 0；和气满满"减少等同此时力量的力量"，全卡盘点(12)）；静态 base 不
    受 per 倍率影响（口径同 Game._step_amount；凋零之森"对他所有角色造成等同于他
    自身一半生命的伤害"）。"""
    pl = game.state.players[ref.player]
    holder = pl.shikigami[ref.shikigami] if ref.shikigami is not None else pl
    dyn = 0
    if raw.get("health_of") == "target":
        dyn += holder.health
    if raw.get("half_health_of") == "target":
        dyn += holder.health // 2
    if raw.get("power_of") == "target":
        dyn += holder.eff_power if ref.shikigami is not None else 0
    return int(raw.get("base", 0)) + dyn * int(raw.get("per", 1))


@action("damage")

def damage(game, ctx, *, targets: list[Ref], amount: int | dict = 0,
           piercing: bool | None = None, amount_ctx: str | None = None,
           amount_ext: str | None = None, amount_ext_source: str | None = None,
           allow_defeated: bool = False, repeat_on_kill: int = 0,
           insert: dict | None = None, parallel: bool = False) -> None:
    """对目标（式神或牌手）造成 amount 点伤害；护甲优先吸收。

    实例修饰 damage_boost（鎏金幻羽给手牌黄金羽的"伤害+1"）在卡牌效果伤害上累加。
    贯通：piercing 显式指定优先（牌面明确"贯通伤害"的卡牌效果）；实例修饰
    effect_piercing 供条件装配显式赋予该卡牌效果贯通。缺省时仅当伤害来自式神能力
    且来源式神具有贯通才继承——卡牌效果伤害不因式神持有贯通而贯通
    （terminology.md「贯通」）。
    amount_ctx / amount_ext / amount_ext_source：数值扩展（契约 §3.4，见 _luck_amount）。
    amount 为字典（{"health_of"/"half_health_of": "target"}）时是逐目标动态数值
    （_run_step 直通，见 _target_amount；此通道不叠加 damage_boost/光环平坦加成）。
    allow_defeated=True（卡牌文本自带的"无论是否气绝"授权——绚烂之舞类）：气绝
    （未离场、等级 ≥1）的式神目标不再被伤害管线拦截，改为使其气绝倒计时 +1——
    不再视为伤害（无扣减/事件/气绝判定）。
    伪关键字通道（来源式神持 damage_defeated_countdown——觉醒·樱花妖）：按**结算时**
    能力在场判定（来源气绝/离场即不转化——维护者答复(3)），且仅对**敌方**气绝
    式神转化（"可以对敌方气绝式神造成伤害"）。
    repeat_on_kill=n：本步结算后若有目标因本步伤害新气绝，则对原目标列表整体
    重复，至多 n 次（樱吹雪"若击杀式神，重复此效果一次"；已气绝者被管线拦截
    或经转化通道，天然收敛）。
    insert={"condition": …, "steps": [...]}：伤害插入帧（裁决(7)(9)——风神一扇
    "在该伤害的'造成伤害后'立即插入移动受伤式神"/引燃"在该伤害的'造成/受到伤害后'
    立即插入对牌手伤害"）：本步结算期间压栈，伤害事件"造成/受到伤害后"（扣减生命
    后、伤害后延时批次发出前）逐事件判定 condition 并立即插入执行 steps（帧上下文
    携带本步来源/卡牌/选择目标——context 目标键 victim/victim_player 与
    victim_is_chosen/victim_dying 条件键可用）；帧生效期间的气绝事件延后到下一次
    队列排水后统一生成（插入的移动/伤害触发的延时能力先于气绝结算）。
    parallel=True（群鸦乱舞"对所有敌方式神造成1点伤害……恢复等量生命"、羽刃暴风/
    淬毒并行口径，裁决 2(1)）：
    全部目标的伤害事件进**同一队列**并行结算（同 random_damage 非 sequential 通道），
    气绝统一在队列清空后生成；逐目标的即时时机不再互相穿插。repeat_on_kill
    按整波新击杀决定是否重复，每波伤害与倒计时转化共用动画组。
    与转移类效果的互动（裁决 2(1)）：即使被转移到的实际承伤者在本波结算中已濒死，
    剩余原受伤者的伤害仍被转移（自身不受伤），转移新事件因承伤者状态异常在管线
    入口拦截终止（engine._spawn_redirect 定案备注）。
    并行中途转队列：来源持伤害转化能力（清姬 damage_to_fragile——伤害事件变为
    获得破甲事件）时不进并行通道，回退逐目标依次队列结算。
    """
    static = not isinstance(amount, dict)
    if static:
        amount = _luck_amount(game, ctx, amount, amount_ctx, amount_ext, amount_ext_source)
    if ctx.card is not None and static:
        amount += int(ctx.card.mods.get("damage_boost", 0))
        # 卡牌光环伤害加成（寒冬之心"本局游戏你所有'雪球'的伤害+1"；可叠加）
        cdef = game.db.cards[ctx.card.id]
        amount += sum(int(a.get("damage_boost", 0))
                      for a in game._match_auras(
                          game.state.players[ctx.controller], cdef, ctx.card))
    if piercing is None and ctx.card is not None and ctx.card.mods.get("effect_piercing"):
        piercing = True
    pierce = piercing if piercing is not None else game._ability_piercing(ctx)
    spell = game._spell_damage(ctx)  # 法术伤害标记（庇佑判定用，答复(7)）
    src = (game.state.players[ctx.source.player].shikigami[ctx.source.shikigami]
           if ctx.source is not None and ctx.source.shikigami is not None else None)
    kw_convert = src is not None and src.in_play and (
        game._has_keyword(src, "damage_defeated_countdown"))
    total = 0
    if insert:
        # 伤害插入帧压栈（本步全部伤害队列生效；引擎 _run_damage_inserts 消费）
        from db.schema import Step as _Step
        game._damage_insert_frames.append({
            "condition": insert.get("condition"),
            "steps": [_Step.model_validate(st) for st in insert.get("steps", [])],
            "controller": ctx.controller, "source": ctx.source,
            "chosen": list(ctx.chosen or ()), "card": ctx.card,
        })
    try:
        # 裁决 2(1) 并行中途转队列：来源持伤害转化能力（清姬先天
        # damage_to_fragile——伤害事件变为获得破甲事件）时不进并行通道，
        # 回退逐目标依次队列结算
        kw_to_fragile = src is not None and src.in_play and (
            game._has_keyword(src, "damage_to_fragile"))
        if parallel and not kw_to_fragile:
            # 并行伤害：每波全部目标同一队列结算（气绝在队列清空后统一生成）；
            # repeat_on_kill 按整波是否有新气绝决定是否再来一波，倒计时转化与伤害同组。
            from core.engine import _DamageEvent  # 避免模块顶层循环引用
            for _pass in range(1 + int(repeat_on_kill)):
                events: list = []
                visual_group = id(events) if len(targets) > 1 else None
                alive = [ref for ref in targets if ref.shikigami is not None
                         and not game.state.players[ref.player].shikigami[ref.shikigami].defeated]
                for ref in targets:
                    amt = amount if static else _target_amount(game, amount, ref)
                    if ref.shikigami is None:
                        events.append(_DamageEvent(source=ctx.source, victim=ref, amount=amt,
                                                   kind="effect", piercing=pierce, spell=spell,
                                                   card=ctx.card))
                        continue
                    s = game.state.players[ref.player].shikigami[ref.shikigami]
                    if s.defeated:
                        if not s.despawned and s.level >= 1 and (
                                allow_defeated
                                or (kw_convert and ref.player != ctx.controller)):
                            s.revive_countdown += 1
                            game._visual_countdown(
                                ref, revive_pending=s.revive_countdown <= 0, group=visual_group)
                            game._settle(f"【倒计时】{game.db.shikigami[s.id].name} 气绝倒计时 +1"
                                         f"（现 {s.revive_countdown}，伤害转化）")
                        continue
                    events.append(_DamageEvent(source=ctx.source, victim=ref, amount=amt,
                                               kind="effect", piercing=pierce, spell=spell,
                                               card=ctx.card))
                if events:
                    # 并行波次先处理式神、再处理牌手，避免牌手受伤先扣幻境耐久而
                    # 抢掉同波式神伤害的代受条件（竹取物语×月坠）。
                    events.sort(key=lambda ev: ev.victim.shikigami is None)
                    total += game._run_damage_queue(events, visual_group=visual_group)
                if not any(game.state.players[ref.player].shikigami[ref.shikigami].defeated
                           for ref in alive):
                    break
        else:
            for _pass in range(1 + int(repeat_on_kill)):  # 首波 + 至多 repeat_on_kill 次重复
                killed = False
                for ref in targets:
                    amt = amount if static else _target_amount(game, amount, ref)
                    if ref.shikigami is None:
                        total += game.deal_to_player(ref.player, amt, ctx.source, spell=spell,
                                                     card=ctx.card)
                        continue
                    s = game.state.players[ref.player].shikigami[ref.shikigami]
                    if s.defeated:
                        if not s.despawned and s.level >= 1 and (
                                allow_defeated
                                or (kw_convert and ref.player != ctx.controller)):
                            # 对气绝式神的伤害转化：气绝倒计时 +1（觉醒·樱花妖，仅敌方目标；
                            # 不再视为伤害）
                            s.revive_countdown += 1
                            game._visual_countdown(ref, revive_pending=s.revive_countdown <= 0)
                            game._settle(f"【倒计时】{game.db.shikigami[s.id].name} 气绝倒计时 +1"
                                         f"（现 {s.revive_countdown}，伤害转化）")
                        continue  # 气绝目标不进伤害管线（未授权时拦截空过），也不计新击杀
                    total += game.deal_to_shikigami(ref, amt, ctx.source, piercing=pierce,
                                                    spell=spell, card=ctx.card)
                    if repeat_on_kill and s.defeated:
                        killed = True  # 本步造成新气绝（deal 内同队列已结算气绝事件）
                if not killed:
                    break
    finally:
        if insert:
            game._damage_insert_frames.pop()
    if ctx.memo is not None:
        # 记录本步伤害的受伤者（式神），供同块后续 step 以 context 目标引用
        ctx.memo["last_damage_victims"] = [r for r in targets if r.shikigami is not None]
        # 记录本步实际造成的伤害合计（扣减生命口径），供同块后续 step 以 {"memo": key}
        # 动态数值引用（巨浪"每造成 1 点伤害，海坊主便恢复 1 生命"）
        ctx.memo["last_damage_total"] = total


@action("heal")

def heal(game, ctx, *, targets: list[Ref], amount: int = 0, full: bool = False,
         allow_defeated: bool = False, repeat_on_revive: int = 0,
         parallel: bool = False, overheal_power: int = 0,
         overheal_shield: int = 0) -> None:
    """恢复生命（走 Game.heal 治疗事件流程）：治疗量 = min(amount, 已损失生命)，
    0 终止；濒死/气绝（未在场）式神与气绝牌手不受治疗。
    结算后把本步治疗目标写入块内暂存 ctx.memo["last_heal_targets"]（供佛光
    "为其操控者的所有角色"以 side_of_last_heal 池引用）。

    allow_defeated=True（卡牌文本自带的"无论是否气绝"授权——弥生之舞类）：气绝
    （未离场、等级 ≥1）的式神目标不再被治疗管线拦截，改为使其气绝倒计时 -1；
    减到 ≤0 立即复活（走 _revive 复活流程，reason="effect"）。
    伪关键字通道（来源式神持 heal_defeated_countdown——樱花妖基础/觉醒共用）：
    按**结算时**能力在场判定（来源气绝/离场即不转化——维护者答复(3)"若樱花妖
    能力离场，则无法对己方气绝式神造成恢复并改为减少倒计时"），且仅对**己方**
    气绝式神转化（"可以为己方气绝式神恢复生命"）。
    repeat_on_revive=n：本步结算后若有目标因本步转化而复活，则对原目标列表
    整体重复，至多 n 次（樱吹雪"若复活式神，重复此效果一次"）。
    parallel=True（佛光第二段"为其操控者的所有角色恢复3点生命"并行治疗口径，
    裁决 2(1)）：全部目标的治疗事件进同一并行通道（engine._run_heal_queue
    两阶段——治疗前批次全部发出后再统一应用）；被转化为非治疗事件的目标
    （法界唯心：治疗转延时伤害）不再并行，衍生伤害经队列依次结算。
    repeat_on_revive 按整波复活决定是否重复，治疗与倒计时转化共用动画组。"""
    src = (game.state.players[ctx.source.player].shikigami[ctx.source.shikigami]
           if ctx.source is not None and ctx.source.shikigami is not None else None)
    kw_convert = src is not None and src.in_play and (
        game._has_keyword(src, "heal_defeated_countdown"))
    if parallel:
        # 每波治疗/恢复转化同组；repeat_on_revive 按整波是否发生复活决定下一波。
        for _pass in range(1 + int(repeat_on_revive)):
            items: list = []
            visual_group = id(items) if len(targets) > 1 else None
            revived = False
            for ref in targets:
                if ref.shikigami is not None:
                    pl = game.state.players[ref.player]
                    s = pl.shikigami[ref.shikigami]
                    if s.defeated and not s.despawned and s.level >= 1 and (
                            allow_defeated
                            or (kw_convert and ref.player == ctx.controller)):
                        # 对气绝式神的恢复转化：气绝倒计时 -1（非治疗事件，不进并行队列）
                        s.revive_countdown -= 1
                        game._visual_countdown(
                            ref, revive_pending=s.revive_countdown <= 0, group=visual_group)
                        game._settle(f"【倒计时】{game.db.shikigami[s.id].name} 气绝倒计时 -1"
                                     f"（现 {s.revive_countdown}，恢复转化）")
                        if s.revive_countdown <= 0:
                            game._revive(pl, ref.player, ref.shikigami,
                                         source=ctx.source, reason="effect")
                            revived = True
                        continue
                amt = amount
                if full:
                    pl = game.state.players[ref.player]
                    holder = pl.shikigami[ref.shikigami] if ref.shikigami is not None else pl
                    amt = holder.max_health - holder.health
                items.append((ref, amt, ctx.source, "heal"))
            game._run_heal_queue(items, visual_group=visual_group,
                                 overheal_power=overheal_power,
                                 overheal_shield=overheal_shield)
            if not revived:
                break
        if ctx.memo is not None:
            ctx.memo["last_heal_targets"] = list(targets)
        return
    for _pass in range(1 + int(repeat_on_revive)):  # 首波 + 至多 repeat_on_revive 次重复
        revived = False
        for ref in targets:
            if ref.shikigami is not None:
                pl = game.state.players[ref.player]
                s = pl.shikigami[ref.shikigami]
                if s.defeated and not s.despawned and s.level >= 1 and (
                        allow_defeated
                        or (kw_convert and ref.player == ctx.controller)):
                    # 对气绝式神的恢复转化：气绝倒计时 -1（樱花妖，仅己方目标；
                    # 不再视为治疗，不发出治疗事件）；减到 ≤0 立即复活
                    s.revive_countdown -= 1
                    game._visual_countdown(ref, revive_pending=s.revive_countdown <= 0)
                    game._settle(f"【倒计时】{game.db.shikigami[s.id].name} 气绝倒计时 -1"
                                 f"（现 {s.revive_countdown}，恢复转化）")
                    if s.revive_countdown <= 0:
                        game._revive(pl, ref.player, ref.shikigami,
                                     source=ctx.source, reason="effect")
                        revived = True
                    continue
            amt = amount
            if full:
                # 恢复至满：逐目标按其缺失生命（沐浴阳光"恢复所有生命"）
                pl = game.state.players[ref.player]
                holder = pl.shikigami[ref.shikigami] if ref.shikigami is not None else pl
                amt = holder.max_health - holder.health
            game.heal(ref, amt, ctx.source, reason="heal",
                      overheal_power=overheal_power, overheal_shield=overheal_shield)
        if not revived:
            break
    if ctx.memo is not None:
        ctx.memo["last_heal_targets"] = list(targets)


@action("convert_heal_to_damage")

def convert_heal_to_damage(game, ctx, *, targets: list[Ref]) -> None:
    """治疗反转（法界唯心，裁决(10)）：挂 on_before_heal（即时）——把事件可变治疗量
    置 0，并按原治疗量入队一个延时伤害事件（同来源、目标=原治疗目标，kind=effect；
    暴击仅战斗伤害生效，转化伤害不翻倍）。本 op 只读事件 payload，不使用 targets。"""
    ev = ctx.event or {}
    box = ev.get("heal")
    if not isinstance(box, dict):
        return
    amount = int(box.get("amount") or 0)
    box["amount"] = 0
    if amount > 0 and ev.get("target") is not None:
        game._queue_heal_reversal_damage(ev["target"], amount, ev.get("source"))


@action("draw")
def draw(game, ctx, *, targets: list[Ref], count: int | dict = 1,
         side: str | None = None, invocation: str | None = None) -> None:
    """抽牌（targets 忽略）：默认效果归属玩家抽 count 张。牌库抽空判负。

    count 支持 {"memo": key}：读块内暂存 ctx.memo[key]（射怪鸟事"弃多少抽多少"，与
    discard 写入的 discarded_count 组合）；{"hand_to": n}：抽至手牌 n 张（福满乾坤
    "抽手牌直至十张"）；{"faction_count": {"scope": "any"|"friendly"}}：按双方/己方
    未气绝式神的派系种数抽牌。side="self"/"opponent"：改由指定方抽牌（福满乾坤依次对双方）。
    invocation 指定时逐次从结附该灵咒的牌中随机抽一张；无候选则跳过，不判空库。
    """
    pi = ctx.controller if side in (None, "self") else 1 - ctx.controller
    p = game.state.players[pi]
    if isinstance(count, dict):
        if count.get("hand_to") is not None:
            n = max(0, int(count["hand_to"]) - len(p.hand))
        elif count.get("faction_count") is not None:
            spec = count["faction_count"] or {}
            n = target_rules.faction_count(game, pi, spec.get("scope", "friendly"))
        else:
            n = int((ctx.memo or {}).get(count.get("memo"), 0))
    else:
        n = int(count)
    if invocation is not None:
        for _ in range(n):
            pool = [c for c in p.deck
                    if any(e["name"] == invocation for e in c.invocations)]
            if not pool:
                break
            card = game.rng.choice(pool)
            p.deck.remove(card)
            p.deck.insert(0, card)
            game.draw_cards(pi, 1)
        return
    game.draw_cards(pi, n)


@action("draw_move")
def draw_move(game, ctx, *, targets: list[Ref]) -> None:
    """抽牌移动待结算项（引擎内部 op，数据不直接使用；targets 忽略）。

    抽牌事件流程（尾递归结构，docs/rules.md 第十九章）按延时通道挂起到所属
    抽牌事件单元的"牌库顶 1 张移至手牌"移动事件：牌在抽牌事件生成时已离库绑定
    （ctx.card，移动结算前处悬置态），当前单元经 `_drain_horizon` 通过 move_card
    完整流程入手（from_zone="deck"、reason="draw"——爆牌上限检查与结附灵咒
    "抽到触发"同路径；灵咒触发记同单元 draw_unit），结算完后才递归下一张。
    """
    if ctx.card is None:
        return
    p = game.state.players[ctx.controller]
    game.move_card(p, ctx.card, "hand", from_zone="deck", reason="draw",
                   invocation_horizon=int((ctx.event or {}).get("draw_unit", 0)))
    if ctx.card in p.hand:
        p.ext["last_drawn_card"] = ctx.card


def _effect_source(game, ctx) -> dict[str, str]:
    """详情显示用的效果来源名称与原文（不泄露额外运行时信息）。"""
    if ctx.card is not None:
        cdef = game.db.cards[ctx.card.id]
        awaken_stats = (cdef.subtype == "awaken"
                        and (getattr(ctx.block, "visual", None) == "awaken"))
        return {"source_name": cdef.name,
                "text": "" if awaken_stats else cdef.text or "（无效果文本）"}
    if ctx.source is not None and ctx.source.shikigami is not None:
        shiki = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami]
        block = getattr(ctx, "block", None)
        if shiki.form is not None:
            form = game.db.cards[shiki.form.id]
            if any(block is ability for ability in form.abilities):
                return {"source_name": form.name, "text": form.text or "（无能力文本）"}
        if shiki.awakened is not None:
            awaken = game.db.cards[shiki.awakened]
            return {"source_name": awaken.name, "text": awaken.text or "（无能力文本）"}
        definition = game.db.shikigami[shiki.id]
        return {"source_name": definition.name, "text": definition.text or "（无能力文本）"}
    return {"source_name": "效果", "text": "（无来源文本）"}


def _record_stat_mod(game, ctx, shiki: ShikigamiState, *, power: int = 0,
                     health: int = 0, perm: bool = False, scope: str | None = None) -> None:
    if not power and not health:
        return
    shiki.stat_mods.append({
        "power": int(power), "health": int(health), "perm": bool(perm),
        "scope": "perm" if perm else (scope or "temp"),
        **_effect_source(game, ctx),
    })


@action("buff_power")
def buff_power(game, ctx, *, targets: list[Ref], amount: int | dict = 0, perm: bool = False,
               scope: str | None = None, amount_ctx: str | None = None,
               amount_ext: str | None = None, amount_ext_source: str | None = None,
               amount_sign: int = 1) -> None:
    """力量增益：perm=True 为永久修正（复活保留），否则为临时修正（气绝时清除）。

    已气绝式神不能获得非永久增益，但可以获得永久增益（"已气绝状态"定案）；
    0 级未在场/已离场式神不受影响。
    scope="turn"：临时增益记账到 ext["turn_power"]，己方回合开始时清除
    （武士之笛/鼓舞类"本回合"增益；与 perm 互斥，数据侧只对临时增益使用）。
    scope="half_turn"：临时增益记账到 ext["turn_power_any"]，任一回合开始时清除
    （净琉璃御前基础/觉醒"本回合"增益，双方各自的回合独立计算）。
    scope="battle"：临时增减记账到引擎 _battle_temp_power，当前战斗终止点核销
    （和气满满"失败则本次战斗力量减少等同此时力量"，全卡盘点(12)）。
    amount 为字典（{"power_of": "target"}）时是逐目标动态数值（_run_step 直通，
    见 _target_amount；不叠加 _luck_amount 扩展）。
    amount_ctx / amount_ext / amount_ext_source：数值扩展（见 _luck_amount；
    来打我呀/萌即正义增强按 dice_six_count 增减）；amount_sign=-1 转为 debuff。
    """
    per_target = isinstance(amount, dict)
    if not per_target:
        amount = _luck_amount(game, ctx, amount, amount_ctx, amount_ext,
                              amount_ext_source) * int(amount_sign)
    for ref in targets:
        if ref.shikigami is not None:
            s = game.state.players[ref.player].shikigami[ref.shikigami]
            if not s.in_play and (s.despawned or not s.defeated or not perm):
                continue
            amt = (_target_amount(game, amount, ref) * int(amount_sign)
                   if per_target else amount)
            if perm:
                s.perm_power += amt
            else:
                s.temp_power += amt
                if scope == "turn":
                    s.ext["turn_power"] = s.ext.get("turn_power", 0) + amt
                elif scope == "half_turn":
                    s.ext["turn_power_any"] = s.ext.get("turn_power_any", 0) + amt
                elif scope == "battle" and game._battle_stack:
                    bid = game._battle_stack[-1]
                    game._battle_temp_power.setdefault(bid, []).append((ref, amt))
            _record_stat_mod(game, ctx, s, power=amt, perm=perm, scope=scope)
            game._record_max_power(s)
            game._settle(f"【力量】{game.db.shikigami[s.id].name} "
                         f"{'永久' if perm else '临时'}力量 {amt:+d}（现 {s.eff_power}）")
            game._visual_stat(ref)
    game._refresh_stat_auras()  # 生命/力量变化后立即重算覆写类动态光环


@action("buff_health")
def buff_health(game, ctx, *, targets: list[Ref], amount: int, perm: bool = False,
                amount_ctx: str | None = None, amount_ext: str | None = None,
                amount_ext_source: str | None = None, amount_sign: int = 1) -> None:
    """生命上限增益：perm=True 为永久修正（复活保留），否则为临时修正（气绝时清除）。

    已气绝式神不能获得非永久增益，但可以获得永久增益（当前生命不随之上调，
    复活时按新上限回满）；0 级未在场/已离场式神不受影响。
    上限上调伴随的当前生命等量增加是直改而非治疗：不走 heal 事件、不触发
    "恢复生命时"类能力（维护者确认：古尘之壁"获得x生命"不算治疗）。
    上限下调（负值，墨笔夺魂"降低生命"）：同步钳当前生命到新上限；上限降至
    不大于 0 时目标气绝（维护者定案）。
    amount_ctx / amount_ext / amount_ext_source / amount_sign：数值扩展（同 buff_power）。
    """
    amount = _luck_amount(game, ctx, amount, amount_ctx, amount_ext,
                          amount_ext_source) * int(amount_sign)
    for ref in targets:
        if ref.shikigami is not None:
            s = game.state.players[ref.player].shikigami[ref.shikigami]
            if not s.in_play and (s.despawned or not s.defeated or not perm):
                continue
            if perm:
                s.perm_health += amount
                if not s.defeated and amount > 0:
                    s.health += amount
            else:
                s.temp_health += amount
                # 临时增加上限时，当前生命同步增加等量数值（不超过新上限）
                if amount > 0:
                    s.health = min(s.max_health, s.health + amount)
            if amount < 0 and not s.defeated:
                s.health = min(s.health, s.max_health)  # 上限降低钳当前生命
                if s.max_health <= 0:
                    s.health = 0
                    game.check_defeated(ref, source=ctx.source, reason="消灭")
                    continue
            _record_stat_mod(game, ctx, s, health=amount, perm=perm)
            game._settle(f"【生命】{game.db.shikigami[s.id].name} "
                         f"{'永久' if perm else '临时'}生命上限 {amount:+d}"
                         f"（现 {s.health}/{s.max_health}）")
            game._visual_stat(ref)
    game._refresh_stat_auras()  # 永久/临时生命变化也即时刷新“力量等于生命”等光环


@action("gain_shield")
def gain_shield(game, ctx, *, targets: list[Ref], amount: int, kind: str = "shield",
                no_extract: bool = False) -> None:
    """获得/失去护甲或破甲（式神与牌手均可；docs/rules.md 第六章）。

    kind="shield"（缺省）：amount > 0 获得护甲 / < 0 失去护甲（旧用法 {amount: n} 等价
    kind=shield 获得，向后兼容）；kind="fragile"：amount > 0 获得破甲 / < 0 失去破甲。
    获得先抵消反向值再盈余同向；减少只能扣已有的同向值。0 级未在场式神不能获得
    护甲/破甲/增益。护甲/破甲变化按即时时机发出 on_shield_changed 事件（payload 带 kind）。
    no_extract=True：战斗牌中该步不提取为战斗牌护甲前置结算，按步骤顺序执行
    （醉酒当歌"先自伤 3 再获得等量护甲"——前置结算会被自己的自伤消耗）。
    实例修饰 shield_boost（妖怪屋·灵力[增强]"此牌效果+1"）在获得量（amount > 0，
    护甲/破甲同）上累加——与 damage 读 damage_boost 同通道。
    """
    if amount > 0 and ctx.card is not None:
        amount += int(ctx.card.mods.get("shield_boost", 0))
    for ref in targets:
        if ref.shikigami is None:
            game._change_shield(ref, amount, "gain_shield", kind=kind, source=ctx.source)
        else:
            s = game.state.players[ref.player].shikigami[ref.shikigami]
            if s.in_play:
                game._change_shield(ref, amount, "gain_shield", kind=kind, source=ctx.source)


@action("summon")
def summon(game, ctx, *, targets: list[Ref], shikigami: int, orb_cost: int = 0,
           inherit_stats: bool = False, energy_ratio: float | None = None,
           stats_memo: str | None = None) -> None:
    """为效果归属玩家召唤一个召唤物（定义须 kind=summon）。

    召唤物的生成视作其移动进入战斗区（但不视为从准备区离开）；
    若战斗区已有驻留者，其退回准备区（召唤物则直接离场）。
    进场派系 = 召唤效果来源式神的永久派系（perm_faction；无来源式神时回退 def faction）。
    orb_cost>0（坐下 20200227"额外消耗1点鬼火，召唤'番茄'"）：效果内嵌费用——
    控制者剩余鬼火不足则本步空过（召唤失败，其余步骤照常），足够则先付再召。
    召唤物为新进场者：entry_order 取本队当前最大值 +1（排本队最后——答复(2)）；
    加入队伍后立即经 _register_shikigami_triggers 登记自身能力，再进入战斗区。
    inherit_stats：复制来源当前身材（来源已气绝则改复制基础+永久口径），并照搬
    有符号护甲/破甲；来源眩晕时召唤物获得"来源解除眩晕时移除"的持续眩晕
    （on_stun_released 挂点——烟烟罗的分身，全卡盘点(9)）。
    stats_memo：召唤物基础力量/生命覆写为块内暂存 ctx.memo[key] 的数值
    （妖怪屋的醒转"使其力量和生命等同于被移除的护甲或破甲"——基础值口径，
    维护者定案：复活后按该基础值保留，非一次性增益）。
    """
    d = game.db.shikigami[shikigami]
    p = game.state.players[ctx.controller]
    src: ShikigamiState | None = None
    if ctx.source is not None and ctx.source.shikigami is not None:
        src = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami]
    faction = src.perm_faction if src is not None else d.faction
    if orb_cost:
        if p.orb < orb_cost:
            game._log(f"{p.name} 鬼火不足，召唤失败")
            return
        old = p.orb
        p.orb -= orb_cost
        game.emit("on_orb_changed", player=ctx.controller, old=old, new=p.orb,
                  reason="summon_orb_cost")
    if game._combat_zone_locked(ctx.controller):
        # 尘缚之阵：兵俑在战斗区且己方战斗区有式神时，召唤召唤物的效果无效
        game._log(f"{p.name} 的召唤效果被尘缚之阵无效化")
        return
    s = ShikigamiState(
        id=shikigami, kind="summon", faction=faction, perm_faction=faction, level=1,
        home_slot=None,
        entry_order=max((x.entry_order for x in p.shikigami), default=0) + 1,  # 新进场排最后
        base_power=d.power, base_health=d.health, health=d.health,
        perm_keywords=list(d.keywords))  # 先天关键字（充能/迅捷等）按永久类别入列（同 build_player）
    if src is not None:
        if inherit_stats:
            # 复制来源当前全部身材（维护者定案：当前力量含临时/光环增益、当前生命上限、
            # 当前生命值含受伤不满）——以一次性永久修正落到实例（静态基值，
            # 不进 dyn 缓存通道，召唤物自身的动态光环重算不丢失继承部分）
            if src.defeated:
                # 进场时来源已气绝（全卡盘点(9)）：改为复制其基础+永久的力量/生命
                # （当前生命为 0 不照抄——按该口径的生命上限满值进场）
                s.perm_power = (src.base_power + src.perm_power) - s.base_power
                s.perm_health = (src.base_health + src.perm_health) - s.base_health
                s.health = s.max_health
            else:
                s.perm_power = src.eff_power - s.base_power
                s.perm_health = src.max_health - s.base_health
                s.health = min(src.health, s.max_health)
            # 护甲/破甲照搬（有符号直赋，不发 on_shield_changed——非"获得/失去"；
            # 来源已气绝时其护甲随气绝清零，复制到 0 天然一致）
            s.shield = src.shield
            if src.stuns:
                # 眩晕状态等同（全卡盘点(9) 备注）：分身获得持续眩晕，解除条件 =
                # 来源式神解除眩晕（on_stun_released 发点：回合结束批次/持续眩晕
                # until_event 解除；来源气绝清除眩晕不算"解除"，分身保持眩晕）
                s.stuns.append({"kind": "lasting", "until": None,
                                "until_event": ["on_stun_released"],
                                "watch": [ctx.source.player, ctx.source.shikigami],
                                "watch_id": src.id})
                game._log(f"{d.name} 同步了 {game.db.shikigami[src.id].name} 的眩晕状态")
        if energy_ratio is not None:
            s.energy = int(src.energy * energy_ratio)  # 能量按比例复制（向下取整）
    if stats_memo is not None:
        # 基础身材覆写（妖怪屋的醒转）：读块内暂存的移除量，基础值口径（复活保留）
        v = int((ctx.memo or {}).get(stats_memo, 0))
        s.base_power = v
        s.base_health = v
        s.health = v
    s.ext["max_power"] = s.base_power + s.perm_power  # 力量历史峰值初值（断臂记账）
    p.shikigami.append(s)
    idx = len(p.shikigami) - 1
    game._register_shikigami_triggers(ctx.controller, idx)
    game._log(f"{p.name} 召唤了 {d.name}")
    game._enter_combat(p, idx)  # 召唤即进入战斗区（召唤进场也算移动）
    game.emit("on_summon", shikigami=Ref(player=ctx.controller, shikigami=idx))


@action("emit")
def emit_event(game, ctx, *, targets: list[Ref], event: str, payload: dict | None = None) -> None:
    """触发自定义事件（须在 db/events.yaml 中声明）。DIY 扩展入口。"""
    game.emit(event, controller=ctx.controller, **(payload or {}))


@action("attack_buff")
def attack_buff(game, ctx, *, targets: list[Ref], power: int = 0,
                keywords: list[str] | None = None) -> None:
    """攻击后到期临时强化（起弓/离/无我/势）：立即生效并挂账 attack_buffs。

    在目标式神自身作为攻击者的战斗终止点统一核销（rules.md 第四章战斗步骤"直到攻击后"）；
    持有 keep_attack_buffs（残心）时跳过核销。气绝时随临时修正一并清空。
    power 支持动态数值 dict（{"event": key} 等，经 _run_step 统一流水线求值——
    势"当倒计时减少时获得等量的力量直到下次攻击后"，定案(5)：按原始减少量）。
    """
    for ref in targets:
        if ref.shikigami is None:
            continue
        s = game.state.players[ref.player].shikigami[ref.shikigami]
        entry: dict = {"power": power, "keywords": [], **_effect_source(game, ctx)}
        if power:
            s.temp_power += power
            game._record_max_power(s)
        for kw in keywords or []:
            cls = game._grant_keyword(s, kw)
            entry["keywords"].append((kw, cls))
        s.attack_buffs.append(entry)
        game._log(f"{game.db.shikigami[s.id].name} 获得强化（直到其下一次攻击后）")
        if power:
            game._visual_stat(ref)


@action("keep_shield")
def keep_shield(game, ctx, *, targets: list[Ref]) -> None:
    """目标式神的护甲不再于己方回合开始阶段移除（觉醒·兵俑）。"""
    for ref in targets:
        if ref.shikigami is None:
            continue
        game.state.players[ref.player].shikigami[ref.shikigami].keep_shield = True


@action("keep_fragile")
def keep_fragile(game, ctx, *, targets: list[Ref]) -> None:
    """目标式神的破甲不再于己方回合开始阶段移除（肿胀体质；keep_shield 先例）。
    形态离场时经 _destroy_form 一并解除（"形态在场时"语义）。"""
    for ref in targets:
        if ref.shikigami is None:
            continue
        game.state.players[ref.player].shikigami[ref.shikigami].keep_fragile = True


@action("transfer_fragile")
def transfer_fragile(game, ctx, *, targets: list[Ref]) -> None:
    """破甲转移（腐坏直拳）：来源（式神或牌手）的破甲等量转移给每个目标后来源清零。

    目标为多名时每名各获全量（非分配）；来源无破甲（shield >= 0）为空操作。
    腐坏直拳用法：战斗牌 temp_grants 挂 on_before_assault（确定攻击目标后触发，
    target={kind: context, key: victim}）——战斗牌本身给的破甲也一并转移（定案(3)）。
    """
    if ctx.source is None:
        raise ValueError("transfer_fragile 需要来源（式神或牌手）")
    sp = game.state.players[ctx.source.player]
    holder = (sp.shikigami[ctx.source.shikigami]
              if ctx.source.shikigami is not None else sp)
    if holder.shield >= 0:
        return  # 来源无破甲：空操作
    amount = -holder.shield
    # 来源清零（走失去破甲流程，发 on_shield_changed）
    game._change_shield(ctx.source, holder.shield, "transfer_fragile", kind="fragile")
    for ref in targets:
        game._change_shield(ref, amount, "transfer_fragile", kind="fragile",
                            source=ctx.source)


@action("add_mod")
def add_mod(game, ctx, *, targets: list[Ref], to: str, key: str = "enhance",
            amount: int = 1, cap: int | None = None, require: dict | None = None,
            card_id: int | None = None) -> None:
    """写入修饰（docs/enhance-design.md 写入三目标；targets 忽略）。

    - to=persistent：写入控制者的持久 store（"本局游戏每……"类，跨回合累积，
      打出时装配快照；优先 card_id 参数/ctx.card_id，主动用牌回退来源卡 id）。
    - to=hand：写入控制者手牌中所有同 id 实例的 `card.mods[key]`（按实例隔离，
      之后才抽到的同名复制不受影响）。
    - to=instance：写入来源实例自身 `ctx.card.mods[key]`（实例计数器，如风符·龙的目标数）。
    cap 为累积上限（如"最多+3"）。
    require={"key": k, "ge": n}：条件写入——同一 store 中键 k 的当前值 ≥ n 才执行
    本次写入（吾即正义"使用过 10 次法术则变为"：先计数、再按计数置位 transformed）。
    card_id：写入目标卡牌 id 覆盖（to=persistent/hand 用）——写入与来源卡不同 id
    的修饰（骚声"使手牌中的'灵力'/'灵力之泉'增强等量的效果"）；缺省回退 ctx.card_id。
    """
    p = game.state.players[ctx.controller]
    cid = (int(card_id) if card_id is not None else ctx.card_id
           or (ctx.card.id if ctx.card is not None else None))

    def _bump(store: dict, k: str) -> None:
        if require is not None and store.get(require.get("key"), 0) < require.get("ge", 1):
            return  # 条件写入：计数未达标，跳过
        store[k] = store.get(k, 0) + amount
        if cap is not None:
            store[k] = min(store[k], cap)

    if to == "persistent":
        if cid is None:
            raise ValueError("add_mod(to=persistent) 需要 ctx.card_id（卡牌触发器来源卡）")
        _bump(p.card_mods.setdefault(cid, {}), key)
    elif to == "hand":
        if cid is None:
            raise ValueError("add_mod(to=hand) 需要 ctx.card_id（卡牌触发器来源卡）")
        for c in p.hand:
            if c.id == cid:
                _bump(c.mods, key)
    elif to == "instance":
        if ctx.card is None:
            raise ValueError("add_mod(to=instance) 需要 ctx.card（来源卡牌实例）")
        _bump(ctx.card.mods, key)
    else:
        raise ValueError(f"未知 add_mod 写入目标: {to}")


@action("mod_hand")
def mod_hand(game, ctx, *, targets: list[Ref], tag: str | None = None,
             token: bool | None = None, mods: dict | None = None,
             once_key: str | None = None) -> None:
    """给控制者手牌中符合谓词的卡牌实例写入实例修饰（targets 忽略；鎏金幻羽）。

    谓词：tag=卡牌 tags 含该标记 / token=是否衍生卡（"真黄金羽"= tags 含 golden_feather
    且为 token——金风流羽只在使用时视为黄金羽，不修饰，维护者答复 8）。
    once_key：实例已有该键则跳过（"不可叠加"）。写入键的读取点：
    playable_when_defeated（engine._playable_when_defeated）、damage_boost（damage 动作）、
    revive_haste（engine._apply_revive_haste）。
    """
    p = game.state.players[ctx.controller]
    n = 0
    for c in p.hand:
        cd = game.db.cards[c.id]
        if tag is not None and tag not in cd.tags:
            continue
        if token is not None and cd.token != token:
            continue
        if once_key is not None and c.mods.get(once_key):
            continue  # 不可叠加：已修饰过的实例跳过
        for k, v in (mods or {}).items():
            c.mods[k] = v
        n += 1
    if n:
        # 手牌内部状态变化仅所属方可见（改进②）
        game._log(f"{p.name} 手牌中 {n} 张牌获得了修饰", owner=ctx.controller)


@action("card_aura")
def card_aura(game, ctx, *, targets: list[Ref], shikigami: int | str = "self",
              card_type: str | None = None, card_id: int | None = None,
              tag: str | None = None, level: int | None = None,
              subtype: str | None = None,
              keywords: list[str] | None = None,
              cost_zero: bool = False, power: int = 0, shield: int = 0,
              power_ext: str | None = None, shield_ext: str | None = None,
              damage_boost: int = 0, self_damage_on_play: int = 0,
              grant_method: dict | None = None, response: dict | None = None,
              turn: str | None = None, scope: str = "turn",
              instance: bool = False, require_holder_form: bool = False,
              turn_use_limit: int | None = None) -> None:
    """登记卡牌光环（targets 忽略）：谓词匹配的卡牌获得 keywords / 不耗鬼火 / 数值加成。

    覆盖谓词命中的全部卡牌（任何区域，含之后新生成的）——读取时求值而非写入实例。
    card_id：仅命中该数据 id 的牌（"此牌"类自指光环，伺机）。
    instance=True：进一步仅命中 ctx.card 的 uid，供 hand 作用域逐实例光环使用。
    tag：仅命中 tags 含该标记的牌（寒冬之心"你所有'雪球'"）。
    level：仅命中该使用等级的牌（火照之路"你手牌中的等级为1的牌"）。
    subtype：仅命中该子类型的牌（觉醒·三目"你的委托牌不消耗鬼火"、狐狩界
    "你的符咒牌获得[瞬发]"）。
    grant_method：命中牌获得一个使用方式（方式模板 dict：id/energy_cost/card_type/
    target/power/shield/effects/text；读取点 engine._card_methods——同 id 命中卡牌
    自带方式时键级合并、text 作后缀追加（觉醒·御馔津向真实箭牌追加爆能免疫），无自带
    方式时整段授予，出牌方式合法性/展示同源）。
    power/shield 为战斗牌数值通道（combat_card_stats 读取时叠加到战力/一次性护甲）：
    可叠加——多次授予数值累加（与 keywords 的集合语义不同）。
    power_ext/shield_ext：数值改从控制者 PlayerState.ext[key] 读取（心技一体"本局
    每使用过一张炼磨牌+1/+1"——出牌记账见 _account_card_played，读取时求值）。
    damage_boost：卡牌效果伤害 +N（寒冬之心"本局游戏你所有'雪球'的伤害+1"；
    damage 动作读取时叠加，可叠加）。
    self_damage_on_play：命中牌从手牌使用时其控制者受到 N 点无来源伤害（火照之路
    "使用时你受到1点伤害"；出牌管线使用效果结算后结算）。
    turn："self"/"opponent" 限定回合方，仅己方/敌方回合时光环生效（伺机类）。
    scope 为失效时机："turn" = 所属回合结束清除（"本回合"类）；"form" = 绑定来源式神
    当前结附的形态，形态离场时移除（心技一体；气绝经 _destroy_form 同路径）；
    "ability" = 绑定来源座次的当前能力，能力离场（气绝/变形/离场/觉醒替换）时移除，
    能力进场（on_ability_enter）重新注册（萤草形态牌光环类）；
    "field" = 绑定来源幻境实体，幻境离场时失效（火照之路类——须幻境能力块登记）；
    "game" = 本局游戏有效，不清除（寒冬之心类）；以来源卡名/原文作为展示元数据，
    牌手详情列出这些本局光环。
    require_holder_form：额外要求来源式神当前结附形态才生效（20200327 版萤草
    "若萤草上有形态"）；读取时由 _match_auras 判定，且按持有者随形态离场移除。
    turn_use_limit：本回合同一 card_id/tag 的使用计数达到 N 后光环不再命中，供
    "每回合前 N 张不耗火"类效果复用；计数含从手牌自动使用。
    response：命中手牌获得响应块，响应收集、复查、付火与名额均走正常响应管线。
    shikigami="any"：通配——命中控制者任意式神（含中立）的牌（觉醒·萤草
    "己方式神的形态牌"、爱意绵绵"你手牌所有法术牌"）。
    """
    if turn not in (None, "self", "opponent"):
        raise ValueError(f"未知 card_aura 回合方限定: {turn}")
    if scope not in ("turn", "form", "game", "ability", "field"):
        raise ValueError(f"未知 card_aura 作用域: {scope}")
    if scope == "field" and ctx.field is None:
        raise ValueError("card_aura(scope=field) 须由幻境能力块登记（ctx.field）")
    if instance and ctx.card is None:
        raise ValueError("card_aura(instance=True) 需要来源卡牌实例")
    if shikigami == "self":
        if ctx.source is None or ctx.source.shikigami is None:
            raise ValueError("card_aura(shikigami=self) 需要来源式神")
        sid: int | None = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami].id
    elif shikigami == "any":
        sid = None  # 通配：读取时命中任意所属式神的牌
    else:
        sid = int(shikigami)
    aura = {
        "shikigami": sid, "card_type": card_type, "card_id": card_id,
        "tag": tag,
        "keywords": list(keywords or []), "cost_zero": cost_zero,
        "power": power, "shield": shield, "turn": turn, "scope": scope,
    }
    if ctx.card is not None:
        source = game.db.cards[ctx.card.id]
        aura["source_name"] = source.name
        aura["text"] = source.text
        if instance:
            aura["card_uid"] = ctx.card.uid
    if power_ext is not None:
        aura["power_ext"] = power_ext
    if shield_ext is not None:
        aura["shield_ext"] = shield_ext
    if damage_boost:
        aura["damage_boost"] = int(damage_boost)  # 卡牌效果伤害加成（寒冬之心的雪球）
    if level is not None:
        aura["level"] = int(level)  # 使用等级限定（火照之路"等级为1的牌"）
    if subtype is not None:
        aura["subtype"] = subtype  # 子类型限定（觉醒·三目的"委托牌"）
    if self_damage_on_play:
        aura["self_damage_on_play"] = int(self_damage_on_play)  # 使用时自伤（火照之路）
    if grant_method is not None:
        # 授予使用方式；读取点 engine._card_methods，scope="ability" 随能力离场/觉醒换绑。
        aura["grant_method"] = dict(grant_method)
    if response is not None:
        # 授予响应块；响应收集/复查与卡牌自身响应共用引擎管线。
        aura["response"] = dict(response)
    if require_holder_form:
        aura["require_holder_form"] = True
    if turn_use_limit is not None:
        aura["turn_use_limit"] = int(turn_use_limit)
    if scope == "field":
        aura["field_obj"] = ctx.field  # 绑定来源幻境实体：离场即失效（_match_auras 判定）
    if scope in ("form", "ability") or require_holder_form:
        if ctx.source is None or ctx.source.shikigami is None:
            raise ValueError(f"card_aura(scope={scope}) 需要来源式神")
        aura["holder"] = [ctx.source.player, ctx.source.shikigami]  # 形态/能力离场按持有者移除
    player = game.state.players[ctx.controller]
    player.card_auras.append(aura)
    if scope == "game":
        origin = ctx.card.id if ctx.card is not None else ctx.card_id
        game._register_ability_display(
            player, f"card_aura:{origin}", ctx, stackable=True)
    if response is not None:
        for card in player.hand:
            game._sync_hand_triggers(player, card)
    label = "全体式神" if sid is None else game.db.shikigami[sid].name
    # 卡牌光环作用于控制者的卡牌（手牌/牌库内部状态），仅所属方可见（改进②）
    game._log(f"{label} 的卡牌光环生效（{scope}）", owner=ctx.controller)


@action("snapshot_form")
def snapshot_form(game, ctx, *, targets: list[Ref], power: int = 0,
                  health: int = 0, faction: str | None = None,
                  alive: bool = False, include_defeated: bool = False,
                  copy_keywords: list[str] | None = None,
                  accumulate: bool = False) -> None:
    """形态结附前把实时数值/其他派系式神的关键词固化为当前卡牌实例修饰。

    accumulate=True 时力量/生命在既有实例修饰上累加，不回撤上次快照。"""
    if ctx.card is None or ctx.source is None or ctx.source.shikigami is None:
        raise ValueError("snapshot_form 需要来源式神与当前形态牌实例")
    previous = ctx.card.mods.get("_snapshot_form", {})
    previous_power = 0 if accumulate else int(previous.get("power", 0))
    previous_health = 0 if accumulate else int(previous.get("health", 0))
    ctx.card.mods["form_power_delta"] = (
        int(ctx.card.mods.get("form_power_delta", 0)) - previous_power + int(power))
    ctx.card.mods["form_health_delta"] = (
        int(ctx.card.mods.get("form_health_delta", 0)) - previous_health + int(health))
    if copy_keywords:
        copied = list(ctx.card.mods.get("keywords_add", []))
        for keyword in previous.get("keywords", []):
            if keyword in copied:
                copied.remove(keyword)
        copied = set(copied)
        for si, shiki in enumerate(game.state.players[ctx.controller].shikigami):
            if si == ctx.source.shikigami or shiki.despawned or shiki.level < 1:
                continue
            if faction is not None and shiki.faction != faction:
                continue
            if alive and not shiki.in_play:
                continue
            if not alive and not include_defeated and shiki.defeated:
                continue
            for keyword in copy_keywords:
                if game._has_keyword(shiki, keyword):
                    copied.add(keyword)
        ctx.card.mods["keywords_add"] = sorted(copied)
    snapshot = {"power": int(power), "health": int(health)}
    if copy_keywords:
        snapshot["keywords"] = sorted(copied)
    ctx.card.mods["_snapshot_form"] = snapshot


@action("stat_aura")
def stat_aura(game, ctx, *, targets: list[Ref], kind: str, scope: str = "form",
              ids: list[int] | None = None, power: int = 0, health: int = 0,
              ext: str | None = None, divisor: int = 1,
              name: str | None = None, keywords: list | None = None,
              faction: str | None = None, alive: bool = False,
              min_power: int | None = None, cap: int | None = None,
              once_key: str | None = None, holder: str | None = None) -> None:
    """登记连续型动态身材光环（targets 忽略；闻世/火吻之蛇）——读取时求值的通用修饰：
    不写死数值，由 Game._refresh_stat_auras 在手牌数/破甲变化等读取点重算
    ext["dyn_power"]/["dyn_health"] 缓存通道（eff_power/max_health 读取时叠加）。

    kind="self_hand_count"：持有者每有一张其他手牌 +1/+1（闻世）；
    kind="enemy_fragile_power"：敌方有破甲的式神降低等于其破甲的力量（火吻之蛇）；
    kind="enemy_stunned_exists"：场上有[眩晕]的敌方角色时持有者 +power/+health
    （雪国之子；活局面判定，眩晕全部解除即失去）；
    kind="ext_power"：持有者 +力量 = 控制者 ext[ext] 计数 × power 倍率
    （雪融之时[增强]"本局游戏每有一个敌方角色被[眩晕]便+1力量"——计数引擎记账
    于 PlayerState.ext["enemy_stunned_game"]，光环读取时求值）；
    kind="ids_power"：控制者在场实体中数据 id ∈ ids 者 +power 力量（坐下"番茄永久
    +1 力量"——视作结附牌手的本局永久光环，跨召唤保留，对番茄召唤物 10013199 与
    变形番茄 10013198 都生效；可叠加）。
    kind="energy_power"：持有者每有 divisor 点能量 +power 力量（人多势众"镰鼬每有
    2能量便获得1力量"——能量读持有者 ShikigamiState.energy，读取时求值；divisor
    缺省 1，power 为每组倍率缺省 1）。
    kind="ids_energy_power"：ids 匹配实体每有 divisor 点能量 +power 力量（烟雾缭绕
    "'烟烟罗的分身'每有1能量便获得1力量"——能量读匹配实体自身）。
    kind="field_count_stats"：控制者每有一个幻境，持有者 +power/+health（星辰之境
    [增强]"你每有一个幻境，此牌便获得1力量和1生命"——活局面量，读取时求值）。
    kind="friendly_invocation"：己方在场且结附指定灵咒（name 参数，不限结附来源）
    的式神 +power/+health 并获得 keywords 关键字（薰形态系列；holder="self" 时
    仅光环持有者本人——大快朵颐）。身材进 dyn 缓存通道；关键字由
    _reconcile_invocation_aura_keywords 读取时差额
    授予/撤销，continuous 类：不屈不被消耗移除）。scope=form 绑定来源形态。
    kind="enemy_deck_invocation"：敌方牌库中每有一张结附指定灵咒（name 参数）
    的牌，持有者 +1/+1（支配者"'梦魇'……此牌便获得1力量和1生命"——读取时求值）。
    kind="friendly_other_count"：按 faction/alive/min_power 统计其他己方式神，
    每个使持有者 +power/+health；cap 可把计数封顶（力量阈值存在性用 cap=1）。
    kind="friendly_faction"：来源式神在场时，其他在场同派系己方式神 +power/+health；
    scope=game 跨气绝保留，按来源数据 id 定位当前实体；once_key 防止同一来源重复登记。
    health 增益生效时当前生命同步增加本轮净增量，失效时只失去上限并钳当前生命。
    scope="form"（缺省）：绑定来源式神当前形态，形态离场时移除（气绝经
    _destroy_form 同路径）。登记时持有者当前生命按新上限回满（形态结附生命回满
    在光环登记之前，此处补齐动态上限部分）。
    scope="game"（ids_power/ids_energy_power/friendly_faction 可选）：本局游戏有效，
    不绑定形态、不清除。
    scope="form"（ids_power/ids_energy_power 可选）：绑定来源形态、记 holder，形态离场
    经 _destroy_form 同路径移除（烟雾缭绕）。
    """
    from core.registry import STAT_AURAS
    if kind not in ("self_hand_count", "enemy_fragile_power", "enemy_stunned_exists",
                    "ext_power", "ids_power", "energy_power", "ids_energy_power",
                    "field_count_stats", "friendly_invocation", "enemy_deck_invocation",
                    "friendly_other_count", "friendly_faction") \
            and kind not in STAT_AURAS:
        raise ValueError(f"未知 stat_aura 类型: {kind}")
    if kind in ("ids_power", "ids_energy_power"):
        if scope not in ("game", "form"):
            raise ValueError(f"stat_aura(kind={kind}) 作用域须为 game 或 form")
        if not ids:
            raise ValueError(f"stat_aura(kind={kind}) 需要 ids（匹配的数据 id 列表）")
        entry: dict = {"kind": kind, "scope": scope,
                       "ids": [int(i) for i in ids], "power": int(power)}
        if kind == "ids_energy_power":
            entry["power"] = int(power) or 1  # 每组能量的力量倍率（缺省 1）
            entry["divisor"] = int(divisor)   # 每有 divisor 点能量 +power（读实体自身能量）
        if scope == "form":
            if ctx.source is None or ctx.source.shikigami is None:
                raise ValueError(f"stat_aura(kind={kind}, scope=form) 需要来源式神")
            entry["holder"] = [ctx.source.player, ctx.source.shikigami]  # 形态离场按持有者移除
        p = game.state.players[ctx.controller]
        p.ext.setdefault("stat_auras", []).append(entry)
        if scope == "game":
            origin = ctx.card.id if ctx.card is not None else ctx.card_id
            game._register_ability_display(
                p, f"stat_aura:{origin}:{kind}:{entry['ids']}", ctx, stackable=True)
        game._refresh_stat_auras()
        game._log(f"{p.name} 的召唤物光环生效（{sorted(int(i) for i in ids)} 力量 {int(power):+d}）")
        return
    if kind == "friendly_faction":
        if scope != "game":
            raise ValueError("stat_aura(kind=friendly_faction) 作用域须为 game")
        if faction is None:
            raise ValueError("stat_aura(kind=friendly_faction) 需要 faction")
        if ctx.source is None or ctx.source.shikigami is None:
            raise ValueError("stat_aura(kind=friendly_faction) 需要来源式神")
        p = game.state.players[ctx.controller]
        source_id = p.shikigami[ctx.source.shikigami].id
        auras = p.ext.setdefault("stat_auras", [])
        if once_key is not None and any(
                a.get("once_key") == once_key and a.get("source_id") == source_id for a in auras):
            return
        auras.append({"kind": kind, "scope": scope, "source_id": source_id,
                      "faction": faction, "power": int(power), "health": int(health),
                      "once_key": once_key})
        game._refresh_stat_auras()
        game._log(f"{game.db.shikigami[source_id].name} 的同派系动态光环生效")
        return
    if scope != "form":
        raise ValueError(f"未知 stat_aura 作用域: {scope}")
    if kind == "ext_power" and not ext:
        raise ValueError("stat_aura(kind=ext_power) 需要 ext（控制者 ext 计数键）")
    if kind == "friendly_invocation" and not name:
        raise ValueError("stat_aura(kind=friendly_invocation) 需要 name（灵咒名）")
    if holder not in (None, "self"):
        raise ValueError(f"未知 stat_aura 持有者目标: {holder}")
    if holder is not None and kind != "friendly_invocation":
        raise ValueError("stat_aura holder=self 仅适用于 friendly_invocation")
    if kind == "enemy_deck_invocation" and not name:
        raise ValueError("stat_aura(kind=enemy_deck_invocation) 需要 name（灵咒名）")
    if ctx.source is None or ctx.source.shikigami is None:
        raise ValueError("stat_aura 需要来源式神")
    p = game.state.players[ctx.controller]
    entry: dict = {
        "kind": kind, "scope": scope,
        "holder": [ctx.source.player, ctx.source.shikigami],
    }
    if power:
        entry["power"] = int(power)
    if health:
        entry["health"] = int(health)
    if ext is not None:
        entry["ext"] = ext
    if name is not None:
        entry["name"] = name  # friendly_invocation：灵咒名（不限结附来源）
    if keywords:
        entry["keywords"] = [str(k) for k in keywords]  # friendly_invocation：关键字部分
    if holder == "self":
        entry["holder_self"] = True
    for key, value in (("faction", faction), ("min_power", min_power), ("cap", cap)):
        if value is not None:
            entry[key] = value
    if alive:
        entry["alive"] = True
    if kind == "energy_power":
        entry["power"] = int(power) or 1  # 每组能量的力量倍率（缺省 1）
        entry["divisor"] = int(divisor)   # 每有 divisor 点能量一组（人多势众=2）
    p.ext.setdefault("stat_auras", []).append(entry)
    game._refresh_stat_auras()
    s = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami]
    s.health = s.max_health
    game._log(f"{game.db.shikigami[s.id].name} 的动态光环生效")


@action("mulligan_hand")
def mulligan_hand(game, ctx, *, targets: list[Ref], times: int = 3,
                  shuffle: bool = True, target_side: str = "self",
                  only_revealed: bool = False, auto: bool = False) -> None:
    """战中调度（云游；targets 忽略）：调度控制者手牌至多 times 次——每次先选换出牌，
    再与换入牌交换原位置（_swap_hand_card 核心，与游戏开始阶段调度共用），choose 指令
    作答（uid=手牌；uid 缺省 = 提前结束），至少换一张才在结束后洗牌库。
    通过 pending_choice（kind="mulligan_pick"）挂起，由 choose 指令续跑（deck_top_pick 先例）。

    强索通道（auto=True）：无 pending_choice 交互——对 target_side 所指方（opponent=
    敌方）手牌按入手顺序（hand_seq 升序）取前 times 张候选自动调度（only_revealed=
    True 时仅"已展示"牌为候选）；逐张 _swap_hand_card（展示状态传递见其内），
    有实际调度才洗牌库（rules.md 第二十一章步骤3；候选为空/牌库为空不洗）。
    """
    if auto:
        pi = ctx.controller if target_side == "self" else 1 - ctx.controller
        p = game.state.players[pi]
        cands = sorted(p.hand, key=lambda c: c.hand_seq)
        if only_revealed:
            cands = [c for c in cands if c.mods.get("revealed")]
        swapped = 0
        for c in cands[:max(0, int(times))]:
            if not p.deck:
                break  # 待调度牌库为空：终止调度流程（rules.md 第二十一章步骤1）
            game._swap_hand_card(p, c)
            swapped += 1
        if swapped:
            game._log(f"{p.name} 的 {swapped} 张手牌被强制调度")
            if shuffle:
                game.shuffle_deck(p)
                game._log(f"{p.name} 洗了牌库")
        return
    p = game.state.players[ctx.controller]
    if int(times) <= 0 or not p.hand or not p.deck:
        return
    game.state.pending_choice = {
        "kind": "mulligan_pick", "player": ctx.controller,
        "options": [card.uid for card in p.hand],
        "remaining": int(times), "shuffle": bool(shuffle), "swapped": 0,
    }
    game._log(f"{p.name} 调度手牌（至多 {times} 次）")


@action("reveal")
def reveal(game, ctx, *, targets: list[Ref], mode: str = "event",
           shikigami: int | str | None = None) -> None:
    """展示手牌（"已展示"机制；targets 忽略）：置 CardInstance.mods["revealed"]
    ——本局保持、随实例（回库/墓地不自动清除；调度传递见 _swap_hand_card）。

    mode（作用于敌方手牌）：
    - random：随机一张未展示的手牌（已全部展示则无效果）；
    - shikigami：指定式神（shikigami=<数据 id> 或 "chosen"=卡牌选择目标所指式神）的
      专属牌全部——协战牌未使用时视为同时属于两位所属式神（_card_belongs_to 口径）；
    - all：敌方全部手牌；
    - event（缺省）：触发事件 payload 的 card 实例——入手钩子（on_card_enter_hand）
      挂载"每当一张牌进入敌方手牌时将其展示"类被动用（事件牌已离开手牌时仍置标志，
      随实例）。
    """
    from core.model import CardInstance

    def _show(card) -> None:
        if card.mods.get("revealed"):
            return  # 已展示：幂等
        card.mods["revealed"] = True
        game._log(f"【{game.db.cards[card.id].name}】被展示")

    if mode == "event":
        card = (ctx.event or {}).get("card")
        if isinstance(card, CardInstance):
            _show(card)
        return
    enemy = game.state.players[1 - ctx.controller]
    if mode == "random":
        pool = [c for c in enemy.hand if not c.mods.get("revealed")]
        picks = [game.rng.choice(pool)] if pool else []
    elif mode == "all":
        picks = list(enemy.hand)
    elif mode == "shikigami":
        if shikigami == "chosen":
            chosen = ctx.chosen or []
            if not chosen or chosen[0].shikigami is None:
                return  # 无有效选择目标：空操作
            sid = game._card_owner_sid(
                game.state.players[chosen[0].player].shikigami[chosen[0].shikigami])
        elif shikigami is None:
            raise ValueError("reveal(mode=shikigami) 需要 shikigami 参数（数据 id 或 chosen）")
        else:
            sid = int(shikigami)
        picks = [c for c in enemy.hand
                 if game._card_belongs_to(game.db.cards[c.id], sid)]
    else:
        raise ValueError(f"未知 reveal 模式: {mode}")
    for c in picks:
        _show(c)


@action("change_faction")
def change_faction(game, ctx, *, targets: list[Ref], faction: str | None = None,
                   random_other: bool = False, permanent: bool = False) -> None:
    """改变目标式神当前派系；永久变更同时改写 perm_faction。"""
    from db.schema import FACTIONS

    if (faction is None) == (not random_other):
        raise ValueError("change_faction 须且只须指定 faction 或 random_other=True")
    if faction is not None and faction not in FACTIONS:
        raise ValueError(f"未知派系: {faction}")
    for ref in targets:
        if ref.shikigami is None:
            continue
        s = game.state.players[ref.player].shikigami[ref.shikigami]
        old = s.faction
        new = (game.rng.choice(sorted(FACTIONS - {"无相", old}))
               if random_other else faction)
        if permanent:
            s.perm_faction = new
        if new == old:
            continue
        if s.form is not None:
            game._remove_faction_keyword_grants(s, s.form.uid)
        s.faction = new
        game._visual_stat(ref)
        game._log(f"{game.db.shikigami[s.id].name} 变为【{new}】派系")
        game.state.timeline.append({"k": "v", "v": "faction",
                                    "p": ref.player, "s": ref.shikigami, "new": new})
        game.emit("on_faction_changed", target=ref, old=old, new=new, source=ctx.source)


@action("grant_keyword")
def grant_keyword(game, ctx, *, targets: list[Ref], keyword: str,
                  scope: str | None = None, cls: str | None = None) -> None:
    """授予目标式神一个关键字（按关键字的天然持久性类别入列，见 engine._grant_keyword）。

    scope="battle"：战斗作用域条件授予——绑定当前战斗上下文，战斗终止点按实例移除
    （觉醒·雪童子"与眩晕的式神交战时获得[连击]"：挂 on_before_assault + 条件
    combat_opponent_stunned）；无战斗上下文时回退为常规授予。
    scope="next_battle"：战斗外授予、绑定目标下一次作为攻击者发起的战斗——挂账
    ext["next_battle_keywords"]，战斗开始时经 _resolve_combat 消费（授予并走终止点
    核销通道；气绝清除）。倒计时能力块内无战斗上下文，"本次攻击获得[X]"类用此
    （斩"本次攻击获得[必杀]"——持续到该次战斗事件结束后，含期间插入的嵌套战斗，
    与觉醒·山风"本次战斗免疫战斗伤害"范围一致，维护者改判；无特判通道，统一
    授予关键字实例、外层战斗终止点核销）。
    scope="turn"：当回合结束移除（惊鸿之舞"所有己方式神本回合获得[帷幕]和[不屈]"——
    触发发生在哪方回合就在那方回合结束点移除，引擎 _remove_turn_keyword_grants 按
    授予时回合号比对；一次性关键字（[不屈]）被正常消耗后不到回合结束即已移除）。
    scope="form"：绑定目标当前形态，形态离场按实例移除；cls 可覆盖天然持久性类别。
    scope="faction"：绑定目标当前形态及其当前派系，实际切换派系或形态离场时按来源
    实例移除；一次性关键词被消耗时同步核销来源账本。"""
    for ref in targets:
        if ref.shikigami is None:
            continue
        s = game.state.players[ref.player].shikigami[ref.shikigami]
        if not s.in_play:
            continue
        if scope == "next_battle":
            s.ext.setdefault("next_battle_keywords", []).append({"keyword": keyword})
            game._log(f"{game.db.shikigami[s.id].name} 将在其下一次攻击的战斗中获得关键字")
            continue
        if scope == "form" and s.form is None:
            raise ValueError("grant_keyword(scope=form) 需要目标当前结附形态")
        if scope == "faction" and (s.form is None or ctx.card is None
                                   or ctx.card.uid != s.form.uid):
            raise ValueError("grant_keyword(scope=faction) 需要来源为目标当前结附形态")
        actual_cls = game._grant_keyword(s, keyword, cls)
        instance_index = game._keyword_values(s, actual_cls).count(keyword) - 1
        if scope == "battle" and game._battle_stack:
            bid = game._battle_stack[-1]
            game._battle_grants.setdefault(bid, []).append((ref, keyword, actual_cls))
        if scope == "turn":
            game.state.players[ref.player].ext.setdefault(
                "turn_keyword_grants", []).append(
                {"ref": ref, "keyword": keyword, "cls": actual_cls,
                 "turn": game.state.turn, "index": instance_index})
        if scope == "form":
            s.form.mods.setdefault("granted_keywords", []).append([keyword, actual_cls])
        if scope == "faction":
            s.ext.setdefault("faction_keyword_grants", []).append(
                {"uid": ctx.card.uid, "keyword": keyword, "cls": actual_cls,
                 "index": instance_index})
        game._visual_stat(ref)  # 关键字/边框更新跟随本次效果，而非提前合并到上一帧


@action("remove_keyword")
def remove_keyword(game, ctx, *, targets: list[Ref], keyword: str,
                   cls: str | None = None, all: bool = False) -> None:
    """移除目标式神的关键词实例；all=True 清除全部类别中的全部同名实例。"""
    for ref in targets:
        if ref.shikigami is None:
            continue
        shiki = game.state.players[ref.player].shikigami[ref.shikigami]
        if all:
            game._remove_keyword_all(shiki, keyword)
        else:
            game._remove_keyword(shiki, keyword, cls)


@action("trigger_form_countdown")
def trigger_form_countdown(game, ctx, *, targets: list[Ref]) -> None:
    """触发事件中形态牌的倒计时效果（一目连基础/觉醒能力；targets 忽略）。

    结附中的形态读式神 countdown_block（倒计时框架注册的块）；已离场的形态倒计时
    已清除，回退读卡牌数据的 countdown_effects（同一块）。立即触发只结算倒计时效果
    本身：不改变倒计时值、不重置/移除。无倒计时效果（如风符·瞬）时为空操作。
    """
    card = (ctx.event or {}).get("card")
    if card is None:
        return
    block = None
    if ctx.source is not None and ctx.source.shikigami is not None:
        s = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami]
        if s.form is card and s.countdown_block is not None:
            block = s.countdown_block
    if block is None:
        block = game.db.cards[card.id].countdown_effects
    if block is None:
        return
    game._resolve_block(block, ExecContext(
        controller=ctx.controller, source=ctx.source, card=card, is_ability=True))
    # 形态倒计时效果属形态能力（贯通继承判定）


@action("destroy_form")
def destroy_form(game, ctx, *, targets: list[Ref]) -> None:
    """消灭目标式神当前结附的形态（无形态时为空操作，罡风后续步骤照常）。"""
    for ref in targets:
        if ref.shikigami is None:
            continue
        player = game.state.players[ref.player]
        if player.shikigami[ref.shikigami].form is None:
            continue
        game._destroy_form(player, ref.shikigami, reason="effect")
        game._note_target_removed(ctx.source, ctx.controller, "form", ref)

@action("switch_form")
def switch_form(game, ctx, *, targets: list[Ref], into: int) -> None:
    """把目标式神的当前形态切换为形态牌 into（凭空实例结附，非使用牌）：
    旧形态走 _destroy_form 消灭流程（入墓地、发形态离场事件），新形态走
    _attach_form 结附流程（身材覆盖、生命回满、发结附事件、结附期临时派系
    覆写等同通道）。

    神木诅咒"使一个形态变成'诅咒之木'"（目标取结附着形态的式神，配 TargetSpec
    has_form 过滤）与落英缤纷/晚樱之意"切换为…"（target=self）共用。
    目标未在场/已离场或无形态时为空操作。
    """
    cdef = game.db.cards[int(into)]
    for ref in targets:
        if ref.shikigami is None:
            continue
        pl = game.state.players[ref.player]
        s = pl.shikigami[ref.shikigami]
        if not s.in_play or s.form is None:
            continue
        inst = CardInstance(
            uid=game.state.next_uid, id=cdef.id,
            appearance_source=game._appearance_source_id(ctx))  # 凭空实例（仅载体）
        game.state.next_uid += 1
        game._attach_form(pl, ref.shikigami, inst, cdef)
        game._settle(f"【形态】{game.db.shikigami[s.id].name} 的形态切换为【{cdef.name}】")


@action("destroy")
def destroy(game, ctx, *, targets: list[Ref]) -> None:
    """直接消灭目标（非伤害：生命归零走气绝流程；尘缚之阵的免疫直接消灭在此判定）。
    濒死者不能再次被消灭（早退）。
    目标为牌手时（夺命增强变后"消灭受到判官战斗伤害的角色"）：消灭牌手 = 直接获胜——
    牌手气绝、对局进入待结束（维护者定案）。"""
    for ref in targets:
        if ref.shikigami is None:
            pl = game.state.players[ref.player]
            if pl.defeated:
                continue
            game._log(f"{pl.name} 被直接消灭")
            game._set_pending_end(loser=ref.player, defeat=True)
            continue
        s = game.state.players[ref.player].shikigami[ref.shikigami]
        if not s.in_play or s.dying:
            continue
        if game._direct_destroy_immune(ref.player, ref.shikigami):
            game._log(f"{game.db.shikigami[s.id].name} 免疫了本次消灭")
            continue
        s.health = 0
        game.check_defeated(ref, source=ctx.source, reason="消灭")


@action("random_branch")
def random_branch(game, ctx, *, targets: list[Ref],
                  branches: list | None = None) -> None:
    """随机分支（targets 忽略；惊鸿之舞"每个回合开始时随机触发一个效果"）：
    逐项求值 branch 的 condition（复用条件迷你语言，事件上下文为触发事件；
    缺省/null 恒真），从通过者中均等概率随机选一项并执行其 steps；
    无满足分支则空操作。branches 元素：{"condition": {...}|None, "steps": [Step 字典]}。
    """
    from db.schema import Step
    ok = [b for b in (branches or [])
          if game._match(b.get("condition"), ctx.event or {}, ctx.controller,
                         holder=ctx.source)]
    if not ok:
        return
    chosen = game.rng.choice(ok)
    for st in chosen.get("steps", []):
        game._run_step(Step.model_validate(st), ctx)


@action("basic_boost")
def basic_boost(game, ctx, *, targets: list[Ref], power: int = 0,
                shield: int | dict = 0,
                keyword_random: list | None = None) -> None:
    """鼓舞：登记一笔出击加成（targets 忽略）。下一次出击时全部消耗——
    力量直到该次出击的战斗后，护甲保留；战斗牌不消耗出击加成。
    觉醒·不知火类旗标（inspire_bonus 登记的 PlayerState.ext["boost_flags"]）：
    该玩家的鼓舞数值额外 +power/+shield（可叠加）。
    keyword_random：随机关键字池（惊鸿之舞鼓舞项"和一个随机效果"）——授予时从池中
    均等随机一个存入玩家级关键字槽（ext["boost_keyword"]；槽至多一个，后授予的替换
    已有）；消耗出击加成的攻击中临时授予攻击者、随加成消耗清除（引擎
    _consume_assault_boosts；inspire_bonus 只加算数值，不影响关键字部分）。"""
    p = game.state.players[ctx.controller]
    power += sum(int(e.get("power", 0)) for e in p.ext.get("boost_flags", [])
                 if e.get("kind") == "inspire_bonus")
    shield += sum(int(e.get("shield", 0)) for e in p.ext.get("boost_flags", [])
                  if e.get("kind") == "inspire_bonus")
    p.assault_boosts.append({"power": power, "shield": shield,
                             **_effect_source(game, ctx)})
    if keyword_random:
        kw = game.rng.choice(list(keyword_random))  # 均等随机；槽位替换语义
        p.ext["boost_keyword"] = kw
        game._log(f"{p.name} 的出击加成获得关键字 {kw}")
    game._log(f"{p.name} 获得出击加成（+{power}力量/+{shield}护甲）")


@action("consume_assault_boosts")
def consume_assault_boosts(game, ctx, *, targets: list[Ref]) -> None:
    """消耗己方全部出击加成（鼓舞），作为该战斗牌赋予来源式神的加成
    （targets 忽略；灵矢贯虹羁绊，维护者答复 10：战力/护甲作为此战斗牌赋予的效果
    ——战力持续到本次战斗结束后经 combat_power 核销、护甲保留；鼓舞关键字槽
    （ext["boost_keyword"]，惊鸿之舞）同样转移——临时授予来源式神、经 attack_buffs
    随本次战斗结束移除）。战斗牌本不消耗鼓舞，本步为牌面指定的例外。
    """
    if ctx.source is None or ctx.source.shikigami is None:
        raise ValueError("consume_assault_boosts 需要来源式神")
    p = game.state.players[ctx.controller]
    if not p.assault_boosts and not p.ext.get("boost_keyword"):
        return
    power = sum(int(b.get("power", 0)) for b in p.assault_boosts)
    shield = sum(int(b.get("shield", 0)) for b in p.assault_boosts)
    p.assault_boosts.clear()
    s = p.shikigami[ctx.source.shikigami]
    if power:
        s.combat_power += power
    if shield:
        game._change_shield(ctx.source, shield, "consume_assault_boosts")
    bkw = p.ext.pop("boost_keyword", None)
    if bkw:
        cls = game._grant_keyword(s, bkw)
        s.attack_buffs.append({"power": 0, "keywords": [(bkw, cls)],
                               **_effect_source(game, ctx)})
    game._log(f"{game.db.shikigami[s.id].name} 的鼓舞转化为本次战斗加成"
              f"（+{power}力量/+{shield}护甲）")


@action("defer_steps")
def defer_steps(game, ctx, *, targets: list[Ref], steps: list) -> None:
    """把一组步骤延后到当前结算单元完成后执行；本步条件在登记时求值。

    用于“满足某目标状态时，本牌结算完成后强化并回手”等效果：登记步可先读目标
    破甲等瞬态，延迟步骤不会抢在本牌后续伤害步骤之前。targets 忽略。
    """
    from core.engine import _Pending
    from db.schema import EffectBlock, Step
    block = EffectBlock(steps=[
        step if isinstance(step, Step) else Step.model_validate(step) for step in steps])
    from copy import deepcopy
    deferred_ctx = deepcopy(ctx)
    # 快照目标/事件等结算输入，但卡牌必须保留原实例引用：延迟步骤可能强化并回手
    # “此牌”，深复制出的卡牌不在任何区域，也不能代替原牌结算。
    deferred_ctx.card = ctx.card
    deferred_ctx.memo = {}
    game.queue.append(_Pending(
        block, deferred_ctx,
        horizon=game._horizon_stack[-1] if game._horizon_stack else 0))


@action("generate")
def generate(game, ctx, *, targets: list[Ref], shikigami: int | str = "self",
             card_type: str | None = None, count: int | dict = 1, zone: str = "hand",
             max_level: int | str | None = None, exclude_self: bool = False,
             card_id: int | None = None, card_ids: list[int] | None = None,
             subtype: str | None = None,
             level: int | str | None = None, position: str = "bottom",
             copy_instance: bool = False, damage_boost: int = 0,
             public: bool | None = None) -> None:
    """随机生成符合谓词的卡牌并置入区域（targets 忽略；可重复，杀念/觉醒·一目连）。

    card_id 指定时直接生成该 id 的牌（可生成 token；黄金羽/金风流羽），绕开随机池。
    public=None 时明确 id 的生成结果对敌方公开，随机池结果不公开；可显式覆盖。
    card_ids 指定时从该 id 列表随机一张生成（可生成 token；三目基础能力"随机一张
    今日委托"——每日替换钩子在 _spawn 内单点生效）。
    subtype：限定子类型（"随机获得一张妖琴师觉醒牌"= spell + awaken）。
    max_level="source"：卡牌等级 ≤ 来源式神当前等级（吾即正义"小于等于自身等级"）；
    exclude_self=True：排除来源卡牌同 id（"其他法术牌"）。
    level="shikigami"：卡牌等级 == shikigami 参数所指式神的当前等级（精确匹配；
    醉酒当歌"茨木童子当前等级的战斗牌"）——该式神未出战/未在场为空操作。
    shikigami="friendly_others"：逐各其他己方式神（出战队列中除来源外）各随机
    生成 1 张牌（万象之书"随机将其他己方式神的各一张牌置入手牌"；count 忽略）。
    count 支持动态值：{"memo": key} 读块内暂存（discard 的 discarded_count）；
    {"ext": key, "base": n} 读控制者 PlayerState.ext 计数 + base。
    生成置入手牌统一做持久修饰快照（_materialize——"本局游戏"类增强生成点生效）
    并经 move_card 的手牌上限路径（爆牌）。
    生成替换钩子（gen_replace 登记的 PlayerState.ext["gen_replace"]，觉醒·番茄④）：
    生成的牌是该式神非 to_type 牌时改为随机一张该式神的 to_type 牌（一切经本 op
    的生成路径单点生效）。
    """
    from core.model import CardInstance
    p = game.state.players[ctx.controller]
    if isinstance(count, dict):
        if count.get("memo") is not None:
            n = int((ctx.memo or {}).get(count["memo"], 0))
        elif count.get("ext") is not None:
            n = int(count.get("base", 0)) + int(p.ext.get(count["ext"], 0))
        else:
            n = int(count.get("base", 1))
    else:
        n = int(count)

    def _spawn(cid: int) -> None:
        replaced = False
        if not copy_instance:
            # 今日委托每日替换钩子（tags gen_weekday_quest；db/schema.WEEKDAY_GEN_REPLACE）：
            # 生成的牌是"日常委托"本体时按当日星期替换为对应今日委托牌（周一=55…周日=61）
            if "gen_weekday_quest" in game.db.cards[cid].tags:
                from db.schema import WEEKDAY_GEN_REPLACE
                from datetime import date
                cid = WEEKDAY_GEN_REPLACE[cid][date.today().weekday()]
            hook = p.ext.get("gen_replace")
            if hook is not None:
                cd = game.db.cards[cid]
                if cd.shikigami == hook["shikigami"] and cd.card_type != hook["to_type"]:
                    rep = [c.id for c in game.db.cards.values()
                           if not c.token and not c.unreleased
                           and c.shikigami == hook["shikigami"]
                           and c.card_type == hook["to_type"]]
                    if rep:
                        cid = game.rng.choice(rep)  # 生成替换：非战斗牌改为随机战斗牌
                        replaced = True
        if copy_instance:
            inst = ctx.card.model_copy(deep=True, update={
                "uid": game.state.next_uid, "generated": True, "hand_seq": 0})
        else:
            inst = CardInstance(
            uid=game.state.next_uid, id=cid, generated=True,
            appearance_source=game._appearance_source_id(ctx))
        game.state.next_uid += 1
        if damage_boost:
            inst.mods["damage_boost"] = (int(inst.mods.get("damage_boost", 0))
                                         + int(damage_boost))
        revealed = (card_id is not None and not replaced) if public is None else public
        game.move_card(p, inst, zone, reason="generate", public=bool(revealed))
        if zone == "deck" and position == "random":
            # 置入牌库 = 随机插入（同心协力 20200423 维护者定案：随机位置，不洗牌）
            p.deck.remove(inst)
            p.deck.insert(game.rng.randrange(len(p.deck) + 1), inst)
        if not copy_instance:
            game._materialize(p, inst, game.db.cards[inst.id])  # 生成点统一快照

    if copy_instance:
        if ctx.card is None:
            raise ValueError("generate(copy_instance=True) 需要来源卡牌实例")
        for _ in range(n):
            _spawn(ctx.card.id)
        return
    if card_id is not None:
        for _ in range(n):
            _spawn(int(card_id))
        return
    if card_ids is not None:
        for _ in range(n):
            _spawn(game.rng.choice([int(c) for c in card_ids]))
        return
    if shikigami == "friendly_others":
        if ctx.source is None or ctx.source.shikigami is None:
            raise ValueError("generate(shikigami=friendly_others) 需要来源式神")
        src_owner = game._card_owner_sid(
            game.state.players[ctx.source.player].shikigami[ctx.source.shikigami])
        for s in p.shikigami:
            if s.kind == "summon":
                continue  # 召唤物无专属牌池
            owner = game._card_owner_sid(s)  # 变形/替换/占位中仍视为原式神（裁决(4)）
            if owner == src_owner:
                continue
            pool = [c.id for c in game.db.cards.values()
                    if not c.token and not c.unreleased and c.shikigami == owner
                    and (card_type is None or c.card_type == card_type)]
            if not pool:
                continue
            _spawn(game.rng.choice(pool))
        return
    if shikigami == "self":
        if ctx.source is None or ctx.source.shikigami is None:
            raise ValueError("generate(shikigami=self) 需要来源式神")
        sid = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami].id
    else:
        sid = int(shikigami)
    lv: int | None = None
    if max_level is not None:
        if max_level == "source":
            if ctx.source is None or ctx.source.shikigami is None:
                raise ValueError("generate(max_level=source) 需要来源式神")
            lv = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami].level
        else:
            lv = int(max_level)
    lv_eq: int | None = None
    if level is not None:
        if level == "shikigami":
            idx = game._find_shikigami(p, sid)
            if idx is None or not p.shikigami[idx].in_play:
                return  # 所指式神未出战/未在场：空操作
            lv_eq = p.shikigami[idx].level
        else:
            lv_eq = int(level)
    pool = [c.id for c in game.db.cards.values()
            if not c.token and not c.unreleased and c.shikigami == sid
            and (card_type is None or c.card_type == card_type)
            and (subtype is None or c.subtype == subtype)
            and (lv is None or c.level <= lv)
            and (lv_eq is None or c.level == lv_eq)
            and not (exclude_self and ctx.card is not None and c.id == ctx.card.id)]
    if not pool:
        return
    for _ in range(n):
        _spawn(game.rng.choice(pool))


@action("gen_replace")
def gen_replace(game, ctx, *, targets: list[Ref], shikigami: int | str = "self",
                to_type: str = "combat") -> None:
    """牌手永久生成替换钩子（觉醒·番茄④；targets 忽略）：之后经 generate 生成
    该式神的非 to_type 牌时，改为随机一张该式神的 to_type 牌。

    登记于控制者 PlayerState.ext["gen_replace"]，generate 单点读取（一切生成路径
    生效）；重复登记后者覆盖前者。shikigami="self" 时取来源式神（式神替换物/变形物取
    其 replace_owner/transform_owner 原式神 id——替换/变形后"她的牌"仍指原式神的牌）。
    """
    if shikigami == "self":
        if ctx.source is None or ctx.source.shikigami is None:
            raise ValueError("gen_replace(shikigami=self) 需要来源式神")
        s = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami]
        sid = s.ext.get("replace_owner") or s.transform_owner or s.id
    else:
        sid = int(shikigami)
    p = game.state.players[ctx.controller]
    p.ext["gen_replace"] = {"shikigami": sid, "to_type": to_type}
    game._register_ability_display(p, "gen_replace", ctx, stackable=False)
    game._log(f"{p.name} 获得生成替换能力（{game.db.shikigami[sid].name}的非"
              f"{to_type}牌改为随机{to_type}牌）")


@action("replace_cards")
def replace_cards(game, ctx, *, targets: list[Ref], shikigami: int | str = "self",
                  zones: list[str] = ("hand", "deck"), exclude_type: str = "combat",
                  to_type: str = "combat") -> None:
    """一次性换牌（觉醒·番茄③；targets 忽略）：把控制者 zones 中该式神的所有
    非 exclude_type 牌各随机替换为一张她的 to_type 牌。

    原牌置入墓地；替换牌生成到原所在区域（生成点统一快照 _materialize），
    牌库有替换则洗一次牌库。shikigami="self" 同 gen_replace（替换物/变形物取原式神 id）。
    """
    from core.model import CardInstance
    p = game.state.players[ctx.controller]
    if shikigami == "self":
        if ctx.source is None or ctx.source.shikigami is None:
            raise ValueError("replace_cards(shikigami=self) 需要来源式神")
        s = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami]
        sid = s.ext.get("replace_owner") or s.transform_owner or s.id
    else:
        sid = int(shikigami)
    pool = [c.id for c in game.db.cards.values()
            if not c.token and c.shikigami == sid and c.card_type == to_type]
    if not pool:
        return
    deck_touched = False
    for zone in zones:
        matching = [c for c in p.zones.get(zone, [])
                    if game.db.cards[c.id].shikigami == sid
                    and game.db.cards[c.id].card_type != exclude_type]
        for c in matching:
            game._log(f"{p.name} 的【{game.db.cards[c.id].name}】被替换")
            game.move_card(p, c, "graveyard", reason="effect")
            cid = game.rng.choice(pool)
            inst = CardInstance(uid=game.state.next_uid, id=cid,
                                      appearance_source=c.appearance_source or c.id)
            game.state.next_uid += 1
            game.move_card(p, inst, zone)
            game._materialize(p, inst, game.db.cards[cid])
            game._log(f"替换为【{game.db.cards[cid].name}】")
            deck_touched = deck_touched or zone == "deck"
    if deck_touched:
        game.shuffle_deck(p)
        game._log(f"{p.name} 洗了牌库")


@action("transform_card")
def transform_card(game, ctx, *, targets: list[Ref], card_id: int, into: int,
                   count: int = 1, game_wide: bool = False) -> None:
    """手牌中至多 count 张指定数据 id 的牌原位变成另一张牌（targets 忽略）。

    game_wide=True：本局该同名牌永久变为 into，覆盖当前所有区域与之后生成/移动的
    实例，保留 uid 与实例修饰；调用步骤之后的当前使用事件仍按原 cdef 完成。
    默认手牌替换原牌消失（不入墓地、不触发弃牌），新牌占据原手牌位置。
    """
    from core.model import CardInstance
    p = game.state.players[ctx.controller]
    if game_wide:
        p.ext.setdefault("card_transforms", {})[int(card_id)] = int(into)
        for zone in p.zones.values():
            for inst in zone:
                if inst.id == int(card_id):
                    inst.id = int(into)
                    game._sync_hand_triggers(p, inst)
        game._log(f"本局游戏的【{game.db.cards[int(card_id)].name}】变为"
                  f"【{game.db.cards[int(into)].name}】")
        return
    hand = p.zones.get("hand", [])
    done = 0
    for idx, inst in enumerate(list(hand)):
        if done >= count:
            break
        if inst.id != int(card_id):
            continue
        new = CardInstance(uid=game.state.next_uid, id=int(into),
                                   appearance_source=inst.appearance_source or inst.id)
        game.state.next_uid += 1
        hand[idx] = new
        game._sync_hand_triggers(p, inst)
        game._sync_hand_triggers(p, new)
        game._materialize(p, new, game.db.cards[int(into)])
        done += 1
        game._log(f"{p.name} 手牌中的【{game.db.cards[int(card_id)].name}】"
                  f"变成了【{game.db.cards[int(into)].name}】")


@action("search_deck")
def search_deck(game, ctx, *, targets: list[Ref], shikigami: int | str = "target",
                card_type: str | None = None, max_level: int | str | None = None,
                direct_play_power_ge: int | None = None,
                card_id: int | None = None, pick: str = "random",
                intensity_boost: int = 0) -> None:
    """从控制者牌库检索一张指定式神的牌置入手牌，然后洗牌库（花信风；targets 忽略）。

    pick="random"（缺省）随机选取；pick="choose" 按实例 uid 挂起交互选择，仅一个
    候选也照常选择（五道难题），无候选则空过且不洗牌。
    shikigami="target"（缺省）：按卡牌选择目标（targets[0]）所指式神的数据 id 检索；
    "self"=来源式神；或给出数据 id。仅实际检索到卡牌才洗牌库（未命中不洗——
    维护者定案；检索类效果命中即洗）。
    card_type：限定卡牌主类型（森佑灵引 card_type=form）；max_level="target"：卡牌
    等级 ≤ 选择目标式神当前等级（"不高于该式神等级"）；card_id：按数据 id 精确
    检索（鸿运当头羁绊检索'这把算我赢'）。
    direct_play_power_ge：选择目标式神存活且力量 ≥ 该值时改为直接使用（森佑灵引
    "若该式神力量>=4且存活，改为直接使用"——不耗鬼火、play_from=deck、triggered=auto；
    目前仅支持形态牌直接结附给选择目标）。置入手牌/直接使用前按生成点统一做
    持久修饰快照（_materialize）。
    intensity_boost：检索入手的牌实例获得该耐久加成修饰（五道难题"使其获得5耐久"
    ——mods.intensity_boost，召唤幻境时结算入耐久）。
    """
    p = game.state.players[ctx.controller]
    ref = targets[0] if targets else None
    if shikigami == "target":
        if ref is None or ref.shikigami is None:
            return  # 无有效目标：检索落空，不洗牌
        sid = game.state.players[ref.player].shikigami[ref.shikigami].id
    elif shikigami == "self":
        if ctx.source is None or ctx.source.shikigami is None:
            raise ValueError("search_deck(shikigami=self) 需要来源式神")
        sid = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami].id
    else:
        sid = int(shikigami)
    lv: int | None = None
    if max_level is not None:
        if max_level == "target":
            if ref is None or ref.shikigami is None:
                return
            lv = game.state.players[ref.player].shikigami[ref.shikigami].level
        else:
            lv = int(max_level)
    pool = [c for c in p.deck
            if game.db.cards[c.id].shikigami == sid
            and (card_id is None or c.id == int(card_id))
            and (card_type is None or game.db.cards[c.id].card_type == card_type)
            and (lv is None or game.db.cards[c.id].level <= lv)]
    if not pool:
        return  # 未命中：不洗牌，也不开启选择
    if pick == "choose":
        if direct_play_power_ge is not None:
            raise ValueError("search_deck pick=choose 暂不支持直接使用分支")
        game._open_search_deck_pick(ctx.controller, [c.uid for c in pool],
                                    intensity_boost=intensity_boost)
        return
    card = game.rng.choice(pool)
    cdef = game.db.cards[card.id]
    if direct_play_power_ge is not None and ref is not None and ref.shikigami is not None:
        ts = game.state.players[ref.player].shikigami[ref.shikigami]
        if ts.in_play and ts.eff_power >= int(direct_play_power_ge) and (
                cdef.play_condition is None or game._play_condition_met(p, cdef)):
            if cdef.card_type != "form":
                raise ValueError("search_deck 直接使用目前仅支持形态牌")
            game._remove_from_zone(p, card)
            cdef = game._materialize(p, card, cdef)  # 生成点统一快照（断罪 form_power_delta 等）
            game._log(f"{p.name} 直接使用了牌库中的【{cdef.name}】")
            game._play_form_card(p, ref.shikigami, card, cdef, ctx.controller, [])
            game._emit_card_played(ctx.controller, card.uid, cdef,
                                   play_from="deck", triggered="auto")
            return
    game.move_card(p, card, "hand", reason="search")
    if intensity_boost:
        card.mods["intensity_boost"] = int(intensity_boost)  # 召唤时结算入耐久（五道难题）
    cdef = game._materialize(p, card, cdef)  # 生成点统一快照（置入手牌即获"本局游戏"类增强）
    game.shuffle_deck(p)
    game._log(f"{p.name} 洗了牌库")


@action("random_damage")
def random_damage(game, ctx, *, targets: list[Ref], amount: int = 0, pool: str,
                  count: int | dict = 1, piercing: bool | None = None,
                  sequential: bool = False, exclude_victim: bool = False,
                  amount_ctx: str | None = None,
                  amount_ext: str | None = None, amount_ext_source: str | None = None) -> None:
    """对 pool 中无放回随机 count 个目标各造成 amount 点伤害（单次伤害队列=并行结算）。

    count 支持 {"mod": key, "base": n}：base + ctx.card.mods[key]（风符·龙的实例计数）。
    目标数超出可选目标时按可选目标数截断。贯通规则同 damage 动作。
    sequential=True（狂风刃卷）：每次独立随机（有放回）、插入结算——逐次单独伤害队列，
    气绝事件按延时时机延后到本效果结束后统一生成（distribute_damage 同路径）。
    exclude_victim=True：目标池排除触发事件的 victim（出击！"随机对另一个敌方角色"——
    配 player_aura 的 on_damage 监听使用）。
    amount_ctx / amount_ext / amount_ext_source：数值扩展（契约 §3.4，见 _luck_amount）。
    """
    from core import targets as targets_mod
    amount = _luck_amount(game, ctx, amount, amount_ctx, amount_ext, amount_ext_source)
    if isinstance(count, dict):
        n = int(count.get("base", 1))
        if count.get("mod") and ctx.card is not None:
            n += int(ctx.card.mods.get(count["mod"], 0))
    else:
        n = int(count)
    refs = targets_mod.pool_refs(game, pool, ctx.controller)
    if exclude_victim:
        vic = (ctx.event or {}).get("victim")
        refs = [r for r in refs if r != vic]
    if not refs:
        return
    pierce = piercing if piercing is not None else game._ability_piercing(ctx)
    spell = game._spell_damage(ctx)
    from core.engine import _DamageEvent  # 避免模块顶层循环引用
    if sequential:
        deferred: list[tuple[Ref, Ref | None, str]] = []
        for _ in range(n):
            if game.state.pending_end or game.state.winner is not None:
                return
            legal = [r for r in refs if r.shikigami is None
                     or game.state.players[r.player].shikigami[r.shikigami].health > 0]
            if not legal:
                break
            r = game.rng.choice(legal)  # 有放回：每次独立随机
            game._run_damage_queue(
                [_DamageEvent(source=ctx.source, victim=r, amount=amount, kind="effect",
                              piercing=pierce, spell=spell, card=ctx.card)],
                defer_defeats=deferred)
        for ref, source, reason in deferred:
            game.check_defeated(ref, source=source, reason=reason)
        return
    n = min(n, len(refs))
    chosen = game.rng.sample(refs, n)
    game._run_damage_queue([
        _DamageEvent(source=ctx.source, victim=r, amount=amount, kind="effect",
                     piercing=pierce, spell=spell, card=ctx.card)
        for r in chosen
    ])


@action("distribute_damage")
def distribute_damage(game, ctx, *, targets: list[Ref], amount: int = 0, pool: str,
                      piercing: bool | None = None, amount_ctx: str | None = None,
                      amount_ext: str | None = None, amount_ext_source: str | None = None) -> None:
    """造成总计 amount 点伤害，随机分配给 pool 中的目标。

    流程：确定目标池 → 重复 amount 次 {随机选取目标池中 1 名合法目标，对其造成 1 点伤害}。
    与 random_damage（随机选取 x 个目标、同一队列并行受伤）不同：每次重复的伤害事件
    单独结算（重复之间按即时时机插入）；气绝事件按延时时机延后到本效果结束后统一生成，
    但已因此效果生命 ≤ 0（标记气绝）的目标不再是后续重复的合法目标。贯通规则同 damage。
    amount_ctx / amount_ext / amount_ext_source：数值扩展（契约 §3.4，见 _luck_amount）。
    """
    from core import targets as targets_mod
    amount = _luck_amount(game, ctx, amount, amount_ctx, amount_ext, amount_ext_source)
    refs = targets_mod.pool_refs(game, pool, ctx.controller)
    if not refs:
        return
    pierce = piercing if piercing is not None else game._ability_piercing(ctx)
    spell = game._spell_damage(ctx)
    from core.engine import _DamageEvent  # 避免模块顶层循环引用
    deferred: list[tuple[Ref, Ref | None, str]] = []
    for _ in range(amount):
        if game.state.pending_end or game.state.winner is not None:
            return
        legal = [r for r in refs if r.shikigami is None
                 or game.state.players[r.player].shikigami[r.shikigami].health > 0]
        if not legal:
            break
        r = game.rng.choice(legal)
        game._run_damage_queue(
            [_DamageEvent(source=ctx.source, victim=r, amount=1, kind="effect",
                          piercing=pierce, spell=spell, card=ctx.card)],
            defer_defeats=deferred)
    for ref, source, reason in deferred:
        game.check_defeated(ref, source=source, reason=reason)


@action("battle_immunity")
def battle_immunity(game, ctx, *, targets: list[Ref], nested: bool = False,
                    kind: str = "combat_damage") -> None:
    """作用域战斗伤害免疫：免疫 kind ∈ (combat, counter) 的伤害（法术/能力等 effect 伤害不免疫）。

    kind="all"（二帚流）：扩展为免疫所有伤害（战斗/反击/效果）——条目携带战斗作用域
    键，战斗外伤害不免疫（_effect_immune 按战斗 id 比对）。
    作用域由授予效果指定：nested=False = 仅本张战斗牌发起的战斗；nested=True = 该战斗
    及其内的嵌套战斗。战斗牌流程会提取本步并绑定该次战斗上下文；作为普通动作执行时
    登记到当前战斗（无战斗上下文则不生效）。
    """
    if not game._battle_stack:
        return
    bid = game._battle_stack[-1]
    for ref in targets:
        if ref.shikigami is None:
            continue
        s = game.state.players[ref.player].shikigami[ref.shikigami]
        s.immunities.append({"kind": kind, "battle": bid, "nested": nested})


def _source_display_metadata(game, ctx) -> dict:
    origin = ctx.card.id if ctx.card is not None else ctx.card_id
    cdef = game.db.cards.get(origin) if origin is not None else None
    return {
        "origin": origin,
        "source_name": cdef.name if cdef is not None else None,
        "text": cdef.text if cdef is not None else None,
    }


@action("delay_grant")
def delay_grant(game, ctx, *, targets: list[Ref], when: str,
                condition: dict | None = None, steps: list | None = None,
                secret: bool = False, scope: str | None = None,
                bind: str = "source", uses: int = 1,
                unique: bool = False) -> None:
    """给来源式神登记一个延迟能力（会；targets 除 bind="target" 外忽略）。

    when/condition/steps 描述延迟触发的效果块；打出时的选择目标（ctx.chosen）
    随条目存储，触发结算时作为效果目标。气绝时清除（变形离场保留，还原时重新进场）。
    uses 为剩余触发次数（缺省 1 = 一次性；剧毒之盾"本回合获得…"配 scope="turn"
    uses=99 表示回合内不限次）。
    scope="turn"："本回合"类（魔音扰心主动使用）——己方回合开始清除（未消耗时）。
    scope="play"："本次使用期间"类（黑羽之刃的消灭抽牌）——该次出牌结算结束时清除。
    scope="battle"："本次攻击后"类（麓鸣·轰，裁决(10)）——登记时记来源式神为
    watch，该来源下一次作为攻击者的战斗结束（含被取消/过早终止而未发出
    on_battle_end 的情形）即过期清除，不带到后来战斗。
    secret=True 时选择目标对敌方保密（会：所选目标仅己方可见）——联机状态脱敏
    （server/room.py sanitize_state）会对敌方视角抹除 chosen；热坐/日志本就不回显目标。
    bind="chosen"：改登记到选择目标式神上（沧海之盾"使一个己方式神获得……当他造成
    战斗伤害时……"——延迟能力的持有者与条件 self 基准均为被选式神）。
    bind="target"：改登记到本步目标式神上（targets[0]；初会之舞"该出击式神获得"——
    配 context 目标键 attacker 取自触发事件，全卡盘点）；无对应目标时安全空过。
    bind="player"：改登记到控制者牌手身上（魔音扰心"己方牌手获得"，裁决③）——
    来源式神气绝/离场不影响该延迟能力；收集时 holder=None，条件不得含 self 基准键；
    过期清除目前仅支持 scope="turn"（己方回合开始）与 uses 耗尽（scope="play"/"battle"
    的牌手级过期通道随首个需要的实卡引入）。
    unique=True（魔音扰心"[唯一]"，全卡盘点(19)）：登记前移除持有者身上同 when
    且同来源卡 id 的旧延迟条目——后者替换前者，不叠加。
    """
    if bind == "chosen":
        if not ctx.chosen or ctx.chosen[0].shikigami is None:
            raise ValueError("delay_grant(bind=chosen) 需要选择目标式神")
        holder_ref: Ref | None = ctx.chosen[0]
    elif bind == "target":
        if not targets or targets[0].shikigami is None:
            return  # 对应式神不存在时目标类效果安全空过（缘结/月下花）
        holder_ref = targets[0]
    elif bind == "player":
        holder_ref = None  # 牌手级：登记到控制者牌手（holders 与条件 self 基准均为牌手）
    else:
        if ctx.source is None or ctx.source.shikigami is None:
            raise ValueError("delay_grant 需要来源式神")
        holder_ref = ctx.source
    from db.schema import EffectBlock, Step
    block = EffectBlock(when=when, condition=condition,
                        steps=[Step.model_validate(st) for st in (steps or [])])
    if holder_ref is not None:
        hs = game.state.players[holder_ref.player].shikigami[holder_ref.shikigami]
        delayed = hs.delayed
        holder_name = game.db.shikigami[hs.id].name
    else:
        hp = game.state.players[ctx.controller]
        delayed = hp.delayed
        holder_name = hp.name
    source = _source_display_metadata(game, ctx)
    origin = ctx.card.id if ctx.card is not None else None
    if unique:
        for entry in list(delayed):
            if entry["block"].when == when and entry.get("origin") == origin:
                game._remove_payload_trigger(entry, kind="delayed")
                delayed.remove(entry)
    delayed_entry = {
        "block": block,
        "chosen": ctx.chosen[0] if ctx.chosen else None,
        "uses": int(uses),
        "secret": secret,
        "scope": scope,
        **source,
        "origin": origin,  # unique 规则口径不回退 ctx.card_id；展示来源由 source_name/text 独立携带
        # scope="battle"：来源式神（攻击者）座次——该来源下次作为攻击者的战斗
        # 结束时过期清除（engine._resolve_combat 收尾；裁决(10)）
        "watch": ([ctx.source.player, ctx.source.shikigami]
                  if scope == "battle" and ctx.source is not None
                  and ctx.source.shikigami is not None else None),
        "seq": game.state.next_ability_seq(),  # 能力进场序号（卡牌赋予的能力进场点，答复(4)）
    }
    delayed.append(delayed_entry)
    game._register_delayed_trigger(
        ctx.controller if holder_ref is None else holder_ref.player,
        holder_ref, delayed_entry, source=ctx.source, card=ctx.card)
    game._log(f"{holder_name} 获得了延迟能力")


@action("field_destroy")
def field_destroy(game, ctx, *, targets: list[Ref]) -> None:
    """幻境消灭待结算项（引擎内部 op，数据不直接使用；targets 忽略）。

    耐久归零时由 _change_field_intensity 生成（延时）：执行幻境消灭事件流程的
    "从幻境队列移除 → 幻境消灭后（延时）"半段；"消灭前"（延时）已在生成点发出。
    幻境对象/来源/原因/显式移除控制者经 ctx.event 传递（field_obj 身份比对，已出队则跳过）。
    """
    ev = ctx.event or {}
    ph = ev.get("field_obj")
    if ph is not None:
        game._destroy_field(ctx.controller, ph, ev.get("source"),
                              ev.get("reason") or "耐久归零",
                              removal_controller=ev.get("removal_controller"))


def _field_candidates(game, ctx, side):
    """field_op 候选：(pi, 队列下标, FieldState) 列表（self/enemy/any）。"""
    sides = (ctx.controller, 1 - ctx.controller) if side == "any" else (
        ctx.controller if side == "self" else 1 - ctx.controller,)
    return [(pi, i, ph) for pi in sides
            for i, ph in enumerate(game.state.players[pi].fields)]


def apply_field_operation(game, ctx, pi: int, ph, *, action: str,
                          amount: int = 0, keyword: str | None = None) -> None:
    player = game.state.players[pi]
    idx = next((i for i, current in enumerate(player.fields) if current is ph), None)
    if idx is None:
        return
    if action == "intensity":
        if int(amount) != 0:
            game._change_field_intensity(pi, idx, int(amount), ctx.source, "效果")
    elif action == "destroy":
        game._change_field_intensity(pi, idx, -ph.intensity, ctx.source, "消灭",
                                     removal_controller=ctx.controller)
    elif action == "grant_keyword":
        if keyword and keyword not in ph.keywords:
            ph.keywords.append(keyword)
            game._log(f"{player.name} 的幻境【{game.db.cards[ph.card.id].name}】"
                      f"获得了[{keyword}]")
    else:
        raise ValueError(f"未知 field_op action: {action}")


@action("field_op")
def field_op(game, ctx, *, targets: list[Ref], side: str = "self",
             pick: str = "first", action: str = "intensity", amount: int = 0,
             keyword: str | None = None) -> None:
    """幻境定向操作（targets 忽略）：对 side 幻境队列中 pick 选出的幻境执行 action。

    pick：first=队首；all=全部；others=除触发来源幻境（ctx.field）外的全部（燕子安贝
    "所有其他己方幻境"）；random=随机一个；max_intensity=耐久最大（并列随机——
    月之奥义"消灭一个他耐久最大的幻境"）；self_field=触发来源幻境自身（星轨/星陨/
    月坠"然后自毁"——须幻境能力块内，经 ctx.field 定位）。
    幻境[帷幕]（定案(11)）：带[帷幕]的幻境不能成为**敌方**效果的目标——取对象类
    pick（first/max_intensity/choose）按候选所属方排除敌方帷幕；无目标效果
    （all/random/others 随机与全体，同 targets 规则）与己方效果不受影响。
    action："intensity"=耐久 ±amount（走 _change_field_intensity 完整事件流程；
    荒基础/残阳无影"己方所有幻境获得N耐久"）；"destroy"=消灭（归零走完整消灭事件
    流程，"被消灭时"能力照常触发）；"grant_keyword"=幻境实体授予关键字（keyword
    参数；方圆之备"你的所有幻境获得[帷幕]"）。
    """
    cands = _field_candidates(game, ctx, side)
    if pick in ("first", "max_intensity", "choose"):
        cands = [x for x in cands if x[0] == ctx.controller
                 or "veil" not in x[2].keywords]  # 取对象时按候选所属方排除敌方帷幕
    if pick == "choose":
        if cands:
            game._open_field_pick(ctx, cands, action=action, amount=amount, keyword=keyword)
        return
    if pick == "self_field":
        ph = ctx.field
        if ph is None:
            raise ValueError("field_op(pick=self_field) 需要幻境能力来源（ctx.field）")
        cands = [(pi, i, x) for pi, i, x in
                 [(ctx.controller, i, x)
                  for i, x in enumerate(game.state.players[ctx.controller].fields)]
                 if x is ph]
    elif pick == "first":
        cands = cands[:1]
    elif pick == "random":
        cands = [game.rng.choice(cands)] if cands else []
    elif pick == "max_intensity":
        if cands:
            top = max(x[2].intensity for x in cands)
            tied = [x for x in cands if x[2].intensity == top]
            cands = [game.rng.choice(tied)]
    elif pick == "all":
        pass
    elif pick == "others":
        # 排除触发来源幻境自身（燕子安贝"所有其他己方幻境"；非幻境来源时 = 全部）
        cands = [x for x in cands if x[2] is not ctx.field]
    else:
        raise ValueError(f"未知 field_op pick: {pick}")
    for pi, _idx, ph in cands:
        apply_field_operation(game, ctx, pi, ph, action=action,
                              amount=amount, keyword=keyword)


@action("field_merge")
def field_merge(game, ctx, *, targets: list[Ref], merge_abilities: bool = False) -> None:
    """辉夜姬基础/觉醒能力的幻境叠加合并（targets 忽略）：挂 on_summon_field
    （"召唤幻境后"延时时机）与 on_ability_enter（能力进场时，condition
    {target_shikigami: self} 自指）的能力块——结算见
    engine._merge_same_shikigami_fields（定案(6)：保留队列最后一个她的幻境、耐久
    设置为总和、觉醒按幻境牌 id 去重合并能力块、消灭其余）。
    来源式神解析自 ctx.source（能力持有者）；队列中她的幻境不足两个时为空操作。"""
    if ctx.source is None or ctx.source.shikigami is None:
        raise ValueError("field_merge 需要来源式神（辉夜姬能力块）")
    sid = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami].id
    game._merge_same_shikigami_fields(ctx.controller, sid,
                                      merge_abilities=bool(merge_abilities),
                                      source=ctx.source)


@action("summon_field")
def summon_field(game, ctx, *, targets: list[Ref], card: int | None = None,
                 shikigami: int | str | None = None, pick: str = "first",
                 intensity: int | None = None) -> None:
    """直接召唤幻境（targets 忽略；不经使用事件、不耗鬼火——残阳无影"选择召唤"/
    竹取物语"随机召唤一个辉夜姬的幻境"类）：耐久 = 卡牌值（无实例修饰），走
    _summon_field 完整流程（叠加能力/on_summon_field/记账照常）。

    card：指定幻境牌数据 id（佛前石钵"召唤石钵"类固定——石钵为召唤物时用 summon
    动作而非本动作）。否则候选 = db 中 shikigami 所属的全部非 token 幻境牌（按数据
    id 升序——觉醒·辉夜姬增强"按 id 升序依次召唤"，定案(15)）：
    pick="first" 取首个 /"random" 随机一张 /"all" 全部各召唤一次（觉醒·辉夜姬
    增强"召唤她的五种幻境"）/"choose" 玩家选择一张（残阳无影"选择召唤一个
    泷夜叉姬的幻境"——pending_choice kind="field_summon_pick"，作答/续块见
    engine._cmd_choose；候选仅一张时不挂起直接召唤）。shikigami="self" 解析为
    来源式神 id。intensity：覆写召唤耐久（觉醒·辉夜姬增强"耐久都为1"；缺省按牌面）。
    """
    if card is not None:
        cdefs = [game.db.cards[int(card)]]
    else:
        if shikigami == "self":
            if ctx.source is None or ctx.source.shikigami is None:
                raise ValueError("summon_field(shikigami=self) 需要来源式神")
            sid = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami].id
        elif shikigami is None:
            raise ValueError("summon_field 需要 card 或 shikigami 参数")
        else:
            sid = int(shikigami)
        pool = sorted((c for c in game.db.cards.values()
                       if c.card_type == "field" and c.shikigami == sid and not c.token),
                      key=lambda c: c.id)
        if not pool:
            return  # 无可召唤候选：空过
        if pick == "choose":
            if len(pool) > 1:
                game._open_field_summon_pick(
                    ctx.controller, [c.id for c in pool], intensity=intensity,
                    source=ctx.source,
                    appearance_source=game._appearance_source_id(ctx))
                return  # 挂起等 choose 作答（_run_block_steps 续跑后续步骤）
            cdefs = pool  # 候选仅一张：无需选择，直接召唤
        elif pick == "all":
            cdefs = list(pool)
        else:
            cdefs = [pool[0] if pick == "first" else game.rng.choice(pool)]
    for cdef in cdefs:
        if cdef.card_type != "field":
            raise ValueError(f"summon_field 目标【{cdef.name}】不是幻境牌")
        game._summon_field(ctx.controller, None, cdef, ctx.source, reason="效果召唤",
                           intensity_override=intensity,
                           appearance_source=game._appearance_source_id(ctx))


@action("redirect_to_field")
def redirect_to_field(game, ctx, *, targets: list[Ref],
                      max_amount: int | None = None,
                      min_amount: int | None = None,
                      field_shikigami: int | str | None = None,
                      field_card: int | None = None,
                      zero_original: bool = False) -> None:
    """伤害改降触发来源幻境的耐久（泷夜叉姬新月之哀/日轮之城、竹取物语；targets
    忽略）：挂伤害事件"护甲计算后"批次（on_after_shield，insert，优先级 1——
    "伤害改为非伤害"类，EffectBlock.priority 约定见定案(7)）的幻境能力块——
    受伤者/伤害类别匹配由能力 condition 负责（victim_shikigami/kind 等）。
    无 max_amount 时把完整伤害事件改为耐久降低事件：伤害 amount 归零，耐久不足
    也不产生溢出伤害；min_amount 可指定代受量下限。有 max_amount 时只转移
    min(伤害余量, 当前耐久, 上限)，余量照常；zero_original=True 时仍只转移上限内
    数值，但原伤害始终归零（竹取物语）。
    **首个同名代受**（定案(10)）：触发来源幻境（ctx.field）在队列中存在更靠前的
    同名（同牌 id）幻境时本块为空操作——同名幻境只由队列首个代受。
    field_shikigami：非幻境来源（竹取物语形态能力块，ctx.field 为 None）时定位
    控制者**首个**该式神所属幻境代为承受（定案(14)）；"self" = 来源式神；该幻境
    不在场为空操作。field_card：进一步限定只由队列首个**指定牌 id** 的幻境代受
    （永劫轮回②"幻境改为对己方所有式神有效"——新月之哀代受非战斗/日轮之城代受
    战斗，两个能力块各指各的幻境牌）。"""
    ph = ctx.field
    p = game.state.players[ctx.controller]
    if ph is not None and field_card is None:
        # 首个同名代受：队列中存在更靠前的同名（同牌 id）幻境时，靠后的不代受
        for x in p.fields:
            if x is ph:
                break
            if x.card.id == ph.card.id:
                return
    if ph is None and field_shikigami is not None:
        if field_shikigami == "self":
            if ctx.source is None or ctx.source.shikigami is None:
                raise ValueError("redirect_to_field(field_shikigami=self) 需要来源式神")
            sid = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami].id
        else:
            sid = int(field_shikigami)
        ph = next((x for x in p.fields if x.shikigami == sid
                   and (field_card is None or x.card.id == int(field_card))), None)
        if ph is None:
            return  # 该式神（指定牌）的幻境不在场：无人代承
    ev = (ctx.event or {}).get("damage")
    if ph is None or ev is None:
        raise ValueError("redirect_to_field 须挂伤害事件批次（on_after_shield）的幻境能力块")
    if not any(x is ph for x in p.fields):
        return  # 来源幻境已离场
    if ph.intensity <= 0:
        return  # 耐久已归零、消灭仍待结算：不再把伤害改降耐久
    raw_amt = int(ev.amount)
    if raw_amt <= 0:
        return
    if max_amount is None:
        # 无上限时是"伤害事件改为耐久降低事件"：完整伤害量归零，不留下溢出伤害；
        # min_amount 为代受量下限；耐久变化由耐久管线负责把实际降低量钳到当前耐久。
        amt = max(raw_amt, int(min_amount or 0))
        ev.amount = 0
    else:
        # 有 max_amount 时是"最多改降 N"：只转移限额内且耐久足够承担的部分。
        amt = min(raw_amt, ph.intensity, int(max_amount))
        if amt <= 0:
            return
        ev.amount = 0 if zero_original else ev.amount - amt
    idx = p.fields.index(ph)
    game._log(f"【{game.db.cards[ph.card.id].name}】代为承受 {amt} 点伤害（耐久降低）")
    game._change_field_intensity(ctx.controller, idx, -amt, ev.source, "改降耐久")


@action("redirect_damage_to_self")
def redirect_damage_to_self(game, ctx, *, targets: list[Ref]) -> None:
    """伤害目标转移——改由本能力持有者承受（定案"转移链"；targets 忽略）：挂伤害事件
    "护甲计算后"批次（on_after_shield，insert，优先级 2——「伤害目标转移」类，
    EffectBlock.priority 约定见定案(7)）的式神能力块；受伤者匹配由能力 condition
    负责（victim_side/victim_not_shikigami 等，须自行排除"自身受伤"情形）。
    原伤害值 >0 时：原事件立即终止结算（amount 归零——归零断点使同批次其余优先级
    ≥2 转移块不再处理，每次只单个触发），生成指向持有者的新事件（等量、同来源、
    同原因、同属性、无[贯通]，从"护甲计算前0"开始结算——engine._spawn_redirect）。
    转移链：本能力实例身份（ctx.ability_uid，缺省按块对象身份兜底）在同一转移链上
    只执行一次——已在链上则空操作；新事件继承并延长链。"""
    ev = (ctx.event or {}).get("damage")
    holder = ctx.source
    if ev is None or holder is None or holder.shikigami is None:
        raise ValueError(
            "redirect_damage_to_self 须挂伤害事件批次（on_after_shield）的式神能力块")
    uid = ctx.ability_uid or f"block:{id(ctx.block)}"
    if uid in ev.redirect_chain:
        return  # 转移链：本能力在此链上已执行过一次，不再触发
    if ev.amount <= 0:
        return
    hs = game.state.players[holder.player].shikigami[holder.shikigami]
    game._log(f"{game.db.shikigami[hs.id].name} 代为承受本次伤害（转移链 +{uid}）")
    game._spawn_redirect(ev, holder, uid)
    ev.amount = 0  # 终止原伤害事件结算


@action("boost_change")
def boost_change(game, ctx, *, targets: list[Ref], amount: int = 2,
                 positive_only: bool = True) -> None:
    """修正可变变化量（月坠"当此牌获得耐久时，效果+2"；targets 忽略）：挂
    on_before_field_intensity（insert）的幻境能力块（condition field_self 自指），
    把 payload 可变 change["amount"] += amount；positive_only 时仅修正正向变化。"""
    change = (ctx.event or {}).get("change")
    if not isinstance(change, dict):
        raise ValueError("boost_change 须挂 on_before_field_intensity 时机的触发块")
    if positive_only and int(change.get("amount", 0)) <= 0:
        return
    change["amount"] = int(change["amount"]) + int(amount)


@action("field_rebound")
def field_rebound(game, ctx, *, targets: list[Ref],
                  lose_ability: bool = True) -> None:
    """幻境"被消灭时，将此牌回手并失去此能力"（荒海；targets 忽略）：挂
    on_before_field_destroy 的幻境能力块（消灭前触发、幻境仍在队）。
    场上原牌移回手牌；lose_ability 时其实例 mods.disabled_abilities 登记触发块在
    def.abilities 的下标（经 ctx.block 对象身份定位）——该能力立即注销，下次召唤也不再
    注册（旧收集器同步跳过）。"""
    ph = ctx.field
    if ph is None:
        raise ValueError("field_rebound 须挂幻境能力块（on_before_field_destroy）")
    p = game.state.players[ctx.controller]
    mods: dict = {}
    if lose_ability and ctx.block is not None:
        disabled = [i for i, b in enumerate(game.db.cards[ph.card.id].abilities)
                    if b is ctx.block]
        if disabled:
            mods["disabled_abilities"] = disabled
    inst = ph.card
    if mods:
        inst.mods["disabled_abilities"] = mods["disabled_abilities"]
        game._register_field_triggers(ctx.controller, ph)
    game.move_card(p, inst, "hand")
    game._log(f"【{game.db.cards[ph.card.id].name}】回到{p.name}的手牌"
              + ("（已失去回手能力）" if mods else ""))


@action("draw_until")
def draw_until(game, ctx, *, targets: list[Ref], level_sum_ge: int = 1,
               limit: int = 40, damage_per_draw: int = 0,
               haste_per_draw: bool = False) -> None:
    """抽牌直至所抽牌等级总和 >= level_sum_ge（血华散；targets 忽略）：逐张经
    draw_cards 管线（每张照常 emit on_draw）；达到总和、牌库抽空（判负/烧牌由
    draw_cards 处理）、对局待结束或触及 limit 保底时终止。

    damage_per_draw（20201126 版血华散"每抽一张牌对你造成1点伤害"）：每抽一张
    紧随该次抽牌对控制者牌手造成 N 点伤害（来源=ctx.source——己方伤害口径）。
    haste_per_draw（同版"抽牌对应的式神本回合获得[迅捷]"）：每抽一张，该牌所属
    式神按 grant_keyword scope=turn 同通道授予[迅捷]（未出战/中立牌跳过）。"""
    total = 0
    spell = game._spell_damage(ctx) if damage_per_draw else False
    for _ in range(int(limit)):
        if (total >= int(level_sum_ge) or game.state.pending_end
                or game.state.winner is not None):
            break
        p = game.state.players[ctx.controller]
        top = p.deck[0] if p.deck else None
        game.draw_cards(ctx.controller, 1)
        if top is None:
            continue  # 空库也须进入抽牌管线：判负/书翁烧牌，随后按对局状态终止
        total += game.db.cards[top.id].level
        if damage_per_draw:
            game.deal_to_player(ctx.controller, int(damage_per_draw), ctx.source,
                                spell=spell, card=ctx.card)
            if game.state.pending_end or game.state.winner is not None:
                return  # 自伤致死后不再授予抽牌对应能力
        if haste_per_draw:
            sid = game.db.cards[top.id].shikigami
            idx = (game._find_shikigami(p, sid) if sid is not None else None)
            if idx is not None and p.shikigami[idx].in_play:
                s = p.shikigami[idx]
                cls = game._grant_keyword(s, "haste")
                p.ext.setdefault("turn_keyword_grants", []).append(
                    {"ref": Ref(player=ctx.controller, shikigami=idx),
                     "keyword": "haste", "cls": cls, "turn": game.state.turn,
                     "index": game._keyword_values(s, cls).count("haste") - 1})


@action("nullify_card_play")
def nullify_card_play(game, ctx, *, targets: list[Ref]) -> None:
    """无效化事件中的卡牌使用（魔音扰心；targets 忽略）。

    把 on_before_card_play payload 的可变 nullified 标记置位：该次使用跳过效果块、
    牌照常离手进墓地（费用/瞬发名额已付不退）。须挂在 on_before_card_play 时机的
    触发块（一次性延迟能力）或响应牌上。
    """
    marker = (ctx.event or {}).get("nullified")
    if isinstance(marker, dict):
        marker["nullified"] = True


@action("enter_combat")
def enter_combat(game, ctx, *, targets: list[Ref]) -> None:
    """把目标式神移入战斗区（不动如山进场；驻守者按规则退回）。

    尘缚之阵：若移入会替换被锁定的战斗区式神，该效果无效（不看发起者）；
    退回准备区方向的移动不受锁定限制（terminology.md「战斗区锁定」）。
    """
    for ref in targets:
        if ref.shikigami is None:
            continue
        p = game.state.players[ref.player]
        if not p.shikigami[ref.shikigami].in_play or p.combat_index == ref.shikigami:
            continue
        if p.combat_index is not None and game._combat_zone_locked(ref.player):
            game._log(f"{p.name} 的进入战斗区效果被尘缚之阵无效化")
            continue
        game._enter_combat(p, ref.shikigami)


@action("force_enter_combat")
def force_enter_combat(game, ctx, *, targets: list[Ref],
                       random_pick: bool = False,
                       if_combat_empty: bool = False) -> None:
    """强制目标进入其战斗区（鬼之手类"将敌方准备区式神移入战斗区"，targets 经
    enemy_bench 池选择）。

    移动语义与 enter_combat 相同（驻守者退回）；尘缚之阵锁定下（移入会替换被锁定的
    战斗区式神时）该效果静默无效，与 enter_combat 的锁定处理对齐。
    random_pick=True：从候选目标中随机取 1 名（随机不取对象，不吃帷幕）。
    if_combat_empty=True：目标所属玩家的战斗区非空时整体跳过（鬼之手空发）。
    """
    if not targets:
        return
    owner_pi = targets[0].player
    owner = game.state.players[owner_pi]
    if if_combat_empty and owner.combat_index is not None:
        return
    if random_pick:
        targets = [game.rng.choice(targets)]
    enter_combat(game, ctx, targets=targets)


@action("player_aura")
def player_aura(game, ctx, *, targets: list[Ref], when: str,
                condition: dict | None = None, steps: list | None = None,
                once_key: str | None = None, scope: str = "game") -> None:
    """给控制者牌手登记一个持久监听（targets 忽略；豪焰/鼓舞类附着于牌手的能力）。

    事件 when 触发且 condition 满足时结算 steps；登记于 `PlayerState.auras`，不限
    触发次数。scope="game"（默认）本局游戏有效、跨气绝保留；scope="turn" 仅本回合
    （己方回合开始时随回合通道清除）；scope="form" 绑定来源式神形态，形态最终离场
    时清除，黑白切换不触发生命周期清除。once_key：已登记同键监听时跳过（"四项均有
    则不会再赋予"类不可叠加）；不指定则可叠加。登记时的来源 Ref 随监听保留，仅供
    scope="form" 的 steps 以 self 在双向切换后解析当前座次实体；game/turn 结算仍无来源。
    """
    from db.schema import EffectBlock, Step
    p = game.state.players[ctx.controller]
    if scope == "form" and (ctx.source is None or ctx.source.shikigami is None):
        raise ValueError("player_aura(scope=form) 需要来源式神")
    holder = ([ctx.controller, ctx.source.shikigami]
              if scope == "form" else None)
    if once_key is not None and any(a.get("once_key") == once_key for a in p.auras):
        return
    block = EffectBlock(when=when, condition=condition,
                        steps=[Step.model_validate(st) for st in (steps or [])])
    aura = {"block": block, "once_key": once_key, "scope": scope,
            "holder": holder, "source": ctx.source,
            **_source_display_metadata(game, ctx)}
    p.auras.append(aura)
    if scope == "game":
        origin = ctx.card.id if ctx.card is not None else ctx.card_id
        game._register_ability_display(
            p, f"player_aura:{origin}:{once_key or when}", ctx,
            stackable=once_key is None)
    game.triggers.register(
        controller=ctx.controller, kind="player_aura", block=block,
        holder=Ref(player=ctx.controller, shikigami=ctx.source.shikigami)
        if holder is not None else None,
        source=ctx.source if scope == "form" else None,
        card_id=ctx.card.id if ctx.card is not None else ctx.card_id,
        card_uid=ctx.card.uid if ctx.card is not None else None,
        scope=scope, payload=aura)
    scope_label = {"turn": "本回合", "form": "形态在场"}.get(scope, "本局游戏")
    game._log(f"{p.name} 获得了牌手级能力（{scope_label}）")


@action("random_enhance")
def random_enhance(game, ctx, *, targets: list[Ref], card_id: int | None = None,
                   tiers: list[dict], selection: str = "hand_same_id",
                   dedupe: str = "history", max_count: int = 3) -> None:
    """随机强化卡牌实例（targets 忽略；罗生门之鬼/明澈/吞天）。

    selection="hand_same_id"：控制者手牌中每个同 id 实例各强化一次；
    selection="current_card"：只强化 ctx.card 当前实例。
    dedupe="history"/"own_keyword_history"：按本动作写入该实例的 enhance_got
    历史去重并受 max_count 限制；dedupe="current_keywords"：按卡牌当前实际关键词
    去重，不使用次数上限。强化写入实例 mods：keywords_add 并入集合排序、
    form_power_delta/form_health_delta 累加、其余键直写。当前实例已作为来源形态
    在场时，新关键词同步授予持有者并记录到形态授予账本。
    """
    if selection not in ("hand_same_id", "current_card"):
        raise ValueError(f"未知 random_enhance 选择范围: {selection}")
    if dedupe not in ("history", "current_keywords", "own_keyword_history"):
        raise ValueError(f"未知 random_enhance 去重方式: {dedupe}")
    p = game.state.players[ctx.controller]
    cid = card_id or ctx.card_id or (ctx.card.id if ctx.card is not None else None)
    if selection == "current_card":
        if ctx.card is None:
            raise ValueError("random_enhance(selection=current_card) 需要当前卡牌实例")
        cards = [ctx.card]
    else:
        if cid is None:
            raise ValueError("random_enhance(selection=hand_same_id) 需要 card_id")
        cards = [c for c in p.hand if c.id == cid]
    for c in cards:
        got = c.mods.setdefault("enhance_got", [])
        n = len(got) + 1
        if dedupe != "current_keywords" and n > max_count:
            continue
        if dedupe == "current_keywords":
            actual = game._card_keywords(p, game.db.cards[c.id], c)
            pool = [t for t in tiers
                    if t["key"] not in actual
                    and not any(k in actual for k in t.get("keywords_add", []))]
        else:
            pool = [t for t in tiers
                    if int(t.get("min", 1)) <= n <= int(t.get("max", max_count))
                    and t["key"] not in got]
        if not pool:
            continue
        t = game.rng.choice(pool)
        got.append(t["key"])
        added_keywords = set()
        if t.get("keywords_add"):
            previous_keywords = set(c.mods.get("keywords_add", []))
            merged = previous_keywords | set(t["keywords_add"])
            added_keywords = merged - previous_keywords
            c.mods["keywords_add"] = sorted(merged)
        if added_keywords and ctx.source is not None and ctx.source.shikigami is not None:
            source = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami]
            if source.form is c:
                granted = c.mods.setdefault("granted_keywords", [])
                for keyword in sorted(added_keywords):
                    cls = game._grant_keyword(source, keyword)
                    granted.append([keyword, cls])
                game._visual_stat(ctx.source)
        for k in ("form_power_delta", "form_health_delta"):
            if t.get(k):
                c.mods[k] = c.mods.get(k, 0) + int(t[k])
        for k, v in t.items():
            if k not in ("key", "min", "max", "keywords_add", "form_power_delta",
                         "form_health_delta"):
                c.mods[k] = v
        game._log(f"【{game.db.cards[c.id].name}】获得了强化（{t['key']}）")


@action("random_aura")
def random_aura(game, ctx, *, targets: list[Ref], options: list[dict],
                once_prefix: str = "aura") -> None:
    """从 options 中随机赋予一项牌手级监听（targets 忽略；豪焰"随机获得一项"）。

    各项以 `{once_prefix}_{option["key"]}` 为 once_key——已在 `p.auras` 登记过的
    项剔出候选，全项都有则空操作；rng.choice 后转调 player_aura（option 须含
    key/when，可含 condition/steps/scope）。
    """
    p = game.state.players[ctx.controller]
    held = {a.get("once_key") for a in p.auras}
    pool = [o for o in options
            if f"{once_prefix}_{o['key']}" not in held]
    if not pool:
        return
    o = game.rng.choice(pool)
    player_aura(game, ctx, targets=targets, when=o["when"],
                condition=o.get("condition"), steps=o.get("steps"),
                once_key=f"{once_prefix}_{o['key']}", scope=o.get("scope", "game"))


@action("followup_attack")
def followup_attack(game, ctx, *, targets: list[Ref]) -> None:
    """登记一次战斗结束后的追加攻击（targets 忽略；地狱之手类临时能力）。

    追加攻击在整场战斗结束、战斗牌加成随终止点核销后依次结算（一场战斗中可多次登记，
    链式排队），不享受原战斗牌的力量/关键字加成；来源式神届时在场才发起，目标为生命
    最低的敌方式神（平手随机，帷幕不可选；无合法目标则改为无目标战斗）。
    须挂在战斗绑定的触发块（temp_grants 等）上——触发事件须带 battle payload
    （气绝后等延时能力在战斗弹栈后结算，故按事件中的战斗 id 登记而非当前战斗栈）。
    """
    if ctx.source is None or ctx.source.shikigami is None:
        return
    bid = (ctx.event or {}).get("battle")
    if bid is None or bid not in game._battle_followups:
        return
    game._battle_followups[bid].append(ctx.source)
    game._log(f"{game.db.shikigami[game.state.players[ctx.source.player].shikigami[ctx.source.shikigami].id].name} 登记了战斗结束后的追加攻击")


@action("cap_damage")
def cap_damage(game, ctx, *, targets: list[Ref], to: str | int = "shield") -> None:
    """伤害上限（森罗之阵/雪融之时；targets 忽略）：改写事件中可变伤害对象的数值。

    to="shield"：若受伤式神具有护甲，伤害值至多为其当前护甲值（护甲 0 不生效）。
    to=<整数>：伤害值至多为该定值（雪融之时"每次至多只会受到3点伤害"——单次伤害
    事件面板值封顶，护甲吸收照常在其后结算）。
    to="zero_pre_shield"（森罗之阵①贯通分段保护，裁决(4)）：若受伤式神具有护甲，
    不立即改写，改为给事件置位 pre_shield_zero 标记——本次伤害在"护甲计算前1"
    时机改为 0（贯通流程下贯通修正的额外护甲计算/翻倍/溢出分配均已在前面完成，
    仅保护式神本人不拦截给牌手的贯通溢出）。须挂"造成/受到伤害开始时"批次并配合
    {piercing: true} 条件（仅贯通伤害需要分段保护；非贯通伤害走②to="shield"）。
    须挂在伤害时点批次（on_damage_start 等 payload 含 damage 的事件）上。
    """
    ev = (ctx.event or {}).get("damage")
    victim = (ctx.event or {}).get("victim")
    if ev is None or not isinstance(victim, Ref) or victim.shikigami is None:
        return
    if to == "zero_pre_shield":
        s = game.state.players[victim.player].shikigami[victim.shikigami]
        if s.shield > 0 and ev.amount > 0:
            ev.pre_shield_zero = True
            game._log(f"{game.db.shikigami[s.id].name} 获得了本次伤害的贯通分段保护")
        return
    if to == "shield":
        s = game.state.players[victim.player].shikigami[victim.shikigami]
        if s.shield > 0 and ev.amount > s.shield:
            game._log(f"{game.db.shikigami[s.id].name} 的伤害上限生效（{ev.amount} → {s.shield}）")
            ev.amount = s.shield
    elif isinstance(to, int):
        s = game.state.players[victim.player].shikigami[victim.shikigami]
        if ev.amount > to:
            game._log(f"{game.db.shikigami[s.id].name} 的伤害上限生效（{ev.amount} → {to}）")
            ev.amount = to
            if ev.amount == 0:
                game._visual_damage_zero(ev)
    else:
        raise ValueError(f"未知 cap_damage 上限类型: {to}")


@action("countdown_delta")
def countdown_delta(game, ctx, *, targets: list[Ref], amount: int = 0,
                    shikigami: int | None = None, revive: bool = False,
                    reset: bool = False, include_revive: bool = False) -> None:
    """目标式神倒计时增减 amount（±）。

    无倒计时能力或倒计时为 0（归零结算中）时修正为 -0（空操作，rules.md ch12
    增减流程 1）；减少后不大于 0 时走归零流程（_countdown_zero，与回合开始批次共用）。
    原版归零顺序为循环型先重置并刷新、再执行归零块；块内自身减少作用于重置后的数值。

    减少（amount < 0）时发出 on_countdown_reduced：持有倒计时者按实际修正结算；
    未气绝但无倒计时能力者 actual=0 也发（不改变其状态——减少效果对其仍算"生效"，
    2026-08 觉醒·山风定案）；倒计时为 0（归零结算中）不发。payload 带 original（原始
    减少量，定案(5)：势按原始值获得力量）、actual（实际减少量=修正到剩余）、by_card
    （ctx.card 非空=卡牌效果，觉醒·山风共享的判定依据，定案(8)——2026-08 起 by_card
    门控移除，能力来源同样共享；回合开始自然减少带 natural=True 不共享）。原始与实际之差（过量部分）累计写入块内暂存 ctx.memo
    ["countdown_overkill"]，供同块后续 step 以 {"memo": "countdown_overkill"} 动态
    数值引用（突"过量效果会使其获得等量的力量和生命"，定案(3)：非永久持续性增益）。

    reset=True（疯魔琴心"重置所有敌方角色的倒计时"）：倒计时复原为
    countdown_initial，不触发归零流程；无倒计时能力者空操作。与 revive 互斥，
    reset 优先判定。

    shikigami：按数据 id 指定控制者的式神（targets 忽略；协战羁绊"鸩/以津真天
    倒计时-2"——未出战为空操作）；revive=True：改为作用于气绝倒计时（减到 ≤0
    立即复活）——targets 非空时只作用于这些目标（可跨阵营，豪焰"使该式神气绝
    倒计时+1"），targets 为空时扫描控制者全队已气绝式神（幻音绝弦先例）。

    include_revive=True（觉醒·神乐歌"倒计时-1"含气绝倒计时，全卡盘点(18)）：
    目标已气绝（未离场、等级 ≥1）时改减其 revive_countdown（减到 ≤0 立即复活，
    同 revive 分支口径；不发 on_countdown_reduced）；未气绝目标照常走倒计时通道。
    目标池须自行以 include_defeated 纳入气绝者。
    """
    if shikigami is not None:
        pi = ctx.controller
        idx = game._find_shikigami(game.state.players[pi], int(shikigami))
        targets = [Ref(player=pi, shikigami=idx)] if idx is not None else []
    if reset:
        for ref in targets:
            if ref.shikigami is None:
                continue
            s = game.state.players[ref.player].shikigami[ref.shikigami]
            if s.countdown_block is None or s.countdown_initial is None:
                continue  # 无倒计时能力：空操作
            s.countdown = s.countdown_initial
            game._visual_countdown(ref)
            game._log(f"{game.db.shikigami[s.id].name} 的倒计时重置为 {s.countdown_initial}")
        return
    if revive:
        if targets:
            refs = targets
        else:
            p = game.state.players[ctx.controller]
            refs = [Ref(player=ctx.controller, shikigami=i)
                    for i in range(len(p.shikigami))]
        for ref in refs:
            if ref.shikigami is None:
                continue
            pl = game.state.players[ref.player]
            s = pl.shikigami[ref.shikigami]
            if not s.defeated or s.despawned or s.level < 1:
                continue
            s.revive_countdown += amount
            game._visual_countdown(ref, revive_pending=s.revive_countdown <= 0)
            if s.revive_countdown <= 0:
                game._revive(pl, ref.player, ref.shikigami)
        return
    for ref in targets:
        if ref.shikigami is None:
            continue
        s = game.state.players[ref.player].shikigami[ref.shikigami]
        if include_revive and s.defeated and not s.despawned and s.level >= 1:
            # 觉醒·神乐歌通道：气绝目标改减气绝倒计时（减到 ≤0 立即复活）
            s.revive_countdown += amount
            game._visual_countdown(ref, revive_pending=s.revive_countdown <= 0)
            if s.revive_countdown <= 0:
                game._revive(game.state.players[ref.player], ref.player, ref.shikigami)
            continue
        if s.countdown is None or s.countdown <= 0 or s.countdown_block is None:
            # 修正为 -0（空操作，rules.md ch12 增减流程 1）。例外（2026-08 觉醒·山风
            # 定案）：减少效果作用于**未气绝且无倒计时能力**的式神也算"生效"——发出
            # on_countdown_reduced（actual=0、original=减少量，不改变其任何状态），
            # 供"减少倒计时效果复制"类能力监听；倒计时为 0（归零结算中的自身增减）
            # 保持空操作不发事件（防递归语义不变）
            if amount < 0 and s.countdown_block is None \
                    and not s.defeated and not s.despawned:
                game.emit("on_countdown_reduced",
                          shikigami=ref, original=-amount, actual=0,
                          by_card=ctx.card is not None)
            continue
        if amount < 0:
            original = -amount
            actual = min(original, s.countdown)  # 实际减少修正到剩余（定案(5)）
            if ctx.memo is not None:
                ctx.memo["countdown_overkill"] = (int(ctx.memo.get("countdown_overkill", 0))
                                                  + original - actual)
            game.emit("on_countdown_reduced",
                      shikigami=ref, original=original, actual=actual,
                      by_card=ctx.card is not None)
        s.countdown += amount
        game._visual_countdown(ref)
        if s.countdown <= 0:
            game._countdown_zero(ref.player, ref.shikigami)


@action("set_countdown")
def set_countdown(game, ctx, *, targets: list[Ref], initial: int,
                  steps: list | None = None, once: bool = False,
                  record: bool = False) -> None:
    """为目标式神注册新的倒计时能力（替换当前倒计时能力；大天狗记录法术、灵矢类效果）。

    - initial/steps/once：倒计时三要素（初值 / 归零执行的效果步骤 / 一次型生效后移除）；
    - record=True：把触发事件所用卡牌的数据 id 记入目标式神 ext["recorded_card"]
      （大天狗"记录使用的法术"，随气绝丢失；on_card_played 事件按 uid 回查）；
    - 倒计时来源 id = 目标式神 id（countdown_history 记账按"基础=式神 id"）。
    """
    from db.schema import EffectBlock, Step
    block = EffectBlock(steps=[
        st if isinstance(st, Step) else Step.model_validate(st) for st in (steps or [])])
    for ref in targets:
        if ref.shikigami is None:
            continue
        p = game.state.players[ref.player]
        s = p.shikigami[ref.shikigami]
        if record:
            uid = (ctx.event or {}).get("uid")
            ev_player = (ctx.event or {}).get("player")
            if uid is not None and ev_player is not None:
                inst = next((c for z in game.state.players[ev_player].zones.values()
                             for c in z if c.uid == uid), None)
                if inst is not None:
                    s.ext["recorded_card"] = inst.id
        game._register_countdown(s, initial=initial, block=block, once=once, source=s.id,
                                 ref=ref)
        game._log(f"{game.db.shikigami[s.id].name} 获得了倒计时 {initial} 的能力")


@action("replay_countdown")
def replay_countdown(game, ctx, *, targets: list[Ref], shikigami: int | str = "self",
                     skip_forms: bool = False, fixed_order: bool = False) -> None:
    """按本局 countdown_history 的首次出现顺序，依次执行来源属于目标式神的倒计时
    能力块（每种至多一次；targets 忽略；大合奏"本局游戏妖琴师的基础能力每生效过一种，
    此牌便具有对应效果"——维护者答复：按 4 种基础/觉醒倒计时能力的生效顺序依次执行）。

    来源归属：id == 式神 id（基础）或卡牌 shikigami == 式神 id（觉醒牌/形态牌）；
    skip_forms=True 时形态牌来源跳过（维护者答复(8)：大合奏只计入基础/觉醒能力；
    风韵雅乐的一目连倒计时皆来自形态，不过滤）；找不回对应块（_countdown_block_for）
    的历史条目跳过。重放为卡牌效果（非能力来源）。

    fixed_order=True（大合奏固定顺序定案，全卡盘点(17)）：不按首次出现顺序，
    改按来源 id 数值升序执行（妖琴师四倒计时恰为 基础<入阵歌<神乐歌<镇魂歌）。
    """
    if shikigami == "self":
        if ctx.source is None or ctx.source.shikigami is None:
            raise ValueError("replay_countdown(shikigami=self) 需要来源式神")
        sid = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami].id
    else:
        sid = int(shikigami)
    p = game.state.players[ctx.controller]
    seen: set[int] = set()
    matched: list[int] = []
    for src in p.ext.get("countdown_history", []):
        if src in seen:
            continue  # 每种至多一次（按首次出现顺序）
        src_card = game.db.cards.get(src)
        if skip_forms and src_card is not None and src_card.card_type == "form":
            continue  # 形态来源不计入（答复(8)，大合奏用）
        if src != sid and not (src_card is not None and src_card.shikigami == sid):
            continue  # 非目标式神的倒计时来源（含其召唤物/其他式神）
        seen.add(src)
        matched.append(src)
    if fixed_order:
        matched.sort()  # 固定按来源 id 升序（大合奏定案）
    for src in matched:
        block = game._countdown_block_for(src)
        if block is None or not block.steps:
            continue
        cname = game.db.cards[ctx.card.id].name if ctx.card is not None else "效果"
        game._log(f"【{cname}】重放了{game.db.shikigami[sid].name}的倒计时效果（来源 {src}）")
        game._resolve_block(block, ExecContext(
            controller=ctx.controller, source=ctx.source, card=ctx.card))


@action("recast_recorded")
def recast_recorded(game, ctx, *, targets: list[Ref]) -> None:
    """凭空生成来源式神记录的卡牌的同名牌并免费自动使用（大天狗倒计时；targets 忽略）。

    不消耗鬼火、不视作从手牌使用、无主动目标（当前大天狗非觉醒法术均无主动选择目标）；
    记录存于来源式神 ext["recorded_card"]（由 set_countdown(record=True) 写入，气绝丢失）。
    无记录时为空操作。使用照常发出 on_card_played（可再次触发记录类能力）。
    """
    if ctx.source is None or ctx.source.shikigami is None:
        raise ValueError("recast_recorded 需要来源式神")
    s = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami]
    cid = s.ext.get("recorded_card")
    if cid is None:
        return
    from core.model import CardInstance
    p = game.state.players[ctx.controller]
    cdef = game.db.cards[cid]
    if not game._play_condition_met(p, cdef):
        return  # [条件] 使用前提：自动使用同检（福满乾坤）
    inst = CardInstance(
        uid=game.state.next_uid, id=cid,
        appearance_source=game._appearance_source_id(ctx))  # 凭空生成，不进入任何区域
    game.state.next_uid += 1
    game._log(f"{game.db.shikigami[s.id].name} 的倒计时自动使用了【{cdef.name}】")
    game._affected_stack.append({"controller": ctx.controller, "refs": []})
    try:
        marker = game._emit_before_card_play(ctx.controller, inst, cdef, "spell",
                                             play_from="void")
        if marker["nullified"]:  # 被无效化：跳过效果、不发 on_card_played
            game._log(f"【{cdef.name}】的使用被无效化")
            return
        game._resolve_block(game._played_block(p, cdef, inst, None), ExecContext(
            controller=ctx.controller, source=ctx.source, card=inst, is_ability=True))
    finally:
        affected = game._affected_stack.pop()["refs"]
    game._clear_play_delayed(s)  # "本次使用期间"延迟能力的窗口随自动使用结束（黑羽之刃）
    game._emit_card_played(ctx.controller, inst.uid, cdef, affected,
                           play_from="void", triggered="auto")


@action("auto_use_deck_top")
def auto_use_deck_top(game, ctx, *, targets: list[Ref], card_id: int) -> None:
    """牌库顶 id 匹配时展示该原牌并免费自动使用（不耗鬼火/瞬发名额）。

    使用前后事件分别为 play_from="deck"、triggered="auto"，用后照常入墓。
    战斗中的攻击时战斗牌走响应插入；攻击后的完整战斗登记到战斗终止后。
    targets 忽略，来源按卡牌所属式神确定，因而也可由游离卡牌触发器调用。
    """
    p = game.state.players[ctx.controller]
    card = ctx.card
    if card is None or not p.deck or p.deck[0] is not card or card.id != int(card_id):
        return
    cdef = game.db.cards[card.id]
    if cdef.card_type not in ("spell", "combat"):
        raise ValueError("auto_use_deck_top 目前仅支持法术牌与战斗牌")
    if not game._play_condition_met(p, cdef, card):
        return
    si = game._find_card_owner(p, cdef.shikigami) if cdef.shikigami is not None else None
    if cdef.card_type == "combat" and si is None:
        return
    event = ctx.event or {}
    followup_bid = (game._battle_stack[-1] if game._battle_stack else
                    event.get("battle") if event.get("battle")
                    in game._battle_after_assault_pending else None)
    if cdef.card_type == "combat" and followup_bid is not None \
            and event.get("name") == "on_after_assault":
        # 战斗结界：攻击后的完整战斗登记到当前战斗终止后，不继承本次战斗增益。
        game._battle_followups.setdefault(followup_bid, []).append(
            ("deck_top", ctx.controller, int(card_id), card))
        return
    source = Ref(player=ctx.controller, shikigami=si) if si is not None else ctx.source
    card.mods["revealed"] = True
    game._log(f"展示{p.name}牌库顶的【{cdef.name}】并自动使用")
    game._remove_from_zone(p, card)
    if card.invocations:
        card.invocations = []
    cdef = game._materialize(p, card, cdef)
    game._affected_stack.append({"controller": ctx.controller, "refs": []})
    try:
        marker = game._emit_before_card_play(ctx.controller, card, cdef, cdef.card_type,
                                             play_from="deck")
        if marker["nullified"]:
            game.move_card(p, card, "graveyard")
            game._log(f"【{cdef.name}】的使用被无效化")
            return
        if cdef.card_type == "combat":
            inserted = bool(game._battle_stack
                            and (ctx.event or {}).get("name") == "on_before_assault")
            if inserted:
                # 牌库顶鬼袭同响应战斗牌：强化被插入的当前战斗，不另起战斗。
                game._apply_response_combat(p, si, card, cdef)
            else:
                game._resolve_combat_card(p, si, card, cdef, None, [], from_reuse=True)
        else:
            inserted = False
            game.move_card(p, card, "graveyard")
            game._resolve_block(game._played_block(p, cdef, card, None), ExecContext(
                controller=ctx.controller, source=source, card=card))
    finally:
        affected = game._affected_stack.pop()["refs"]
    if si is not None:
        game._clear_play_delayed(p.shikigami[si])
    game._account_card_played(p, cdef, card)
    game._emit_card_played(ctx.controller, card.uid, cdef, affected,
                           play_from="deck", triggered="auto")
    if inserted and p.deck and p.deck[0].id == int(card_id):
        # 同一攻击时点可连续展示牌库顶鬼袭；每张独立记账并叠加当前战斗增益。
        auto_use_deck_top(game, replace_context(ctx, card=p.deck[0]),
                          targets=targets, card_id=card_id)


@action("auto_use")
def auto_use(game, ctx, *, targets: list[Ref], card_id: int,
             inherit_target: bool = False, from_hand: bool = False,
             delayed: bool = False, origin_id: int | None = None,
             limit: int | None = None, after_each: list | None = None,
             inherit_event: bool = False) -> None:
    """凭空生成指定卡牌并免费自动使用（流霰"对目标使用一张'雪球'"；targets 忽略）。

    不耗鬼火、不视作从手牌使用、用后进墓地、play_from=void、triggered=auto，
    带 options 的引导主牌自动选择首个法术后代，origin_id 保留主牌 id。
    照常 emit on_card_played（recast_recorded 同管线）。inherit_target=True：
    不另选目标，以本效果的卡牌选择目标（ctx.chosen）作为其使用目标（目标继承
    流霰目标，无视该牌自身目标限制）。目前仅支持法术牌（效果块结算）与战斗牌；
    [条件] 使用前提同检。inherit_event=True 把当前触发事件传给自动生成牌的效果，
    供 {event: amount} 等动态数值读取（冥界领路人自动魂狩）。

    delayed=True（转运"生成延时的'转运'使用事件"，全卡盘点(6)）：不立即执行，
    追加到运势延时复用栈（engine._deferred_luck_stack）当前层，由 _run_luck_events
    收尾时深度优先逐一执行——同层先生成的复用的整条递归链先于后生成的兄弟；
    凭空生成新实例（不继承原牌已展示/灵咒等状态）。栈空（非运势管线上下文）时
    兜底立即执行。

    from_hand=True（流霰 20191212"自动对其使用手牌中所有'雪球'"）：改为从手牌
    移出全部同名牌逐张免费使用；引导主牌先放逐并生成默认法术后代，子牌带 origin_id。
    不耗鬼火/不占瞬发位；与主动法术一致，结算前移入墓地，故条件回手可返回原实例；
    play_from="hand"（计入"从手牌使用"记账 snowball_used_game，定案(1a)）、
    逐张独立结算；手牌无同名牌时空操作（定案(1b)）。limit 按 hand_seq 至多取前 N 张；
    after_each 在每张成功使用后以来源式神和刚使用的卡牌实例结算一组子步骤。
    """
    if delayed:
        stack = game._deferred_luck_stack
        if stack:
            stack[-1].append({"card_id": int(card_id), "source": ctx.source,
                              "chosen": (list(ctx.chosen or []) if inherit_target else []),
                              "controller": ctx.controller})
            return
        # 栈空（非运势管线上下文）：兜底立即执行
    from core.model import CardInstance
    p = game.state.players[ctx.controller]
    cdef = game.db.cards[int(card_id)]
    if not from_hand and cdef.options and cdef.card_type != "reinforce":
        origin_id = int(cdef.id) if origin_id is None else origin_id
        card_id = cdef.options[0]
        cdef = game.db.cards[int(card_id)]
    if cdef.card_type == "combat":
        # 战斗牌凭空再次使用（胧月无眠"攻击后随机消灭一个你的幻境并再次使用此牌"）：
        # 不耗鬼火/不占出击次数，以来源式神发起完整战斗牌事件流程；数据侧以
        # timing=queue 让各次战斗顺序执行，来源中途气绝/离场则安全终止后续复用。
        if ctx.source is None or ctx.source.shikigami is None:
            raise ValueError("auto_use 战斗牌需要来源式神")
        source_state = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami]
        if (not source_state.in_play and not game._defeated_actionable(source_state)
                and not (source_state.defeated
                         and game._playable_when_defeated(cdef, ctx.card))):
            return  # 连续复用中途来源已气绝/离场：后续复用安全终止
        inst = CardInstance(uid=game.state.next_uid, id=int(card_id), origin_id=origin_id,
                                    appearance_source=game._appearance_source_id(ctx))
        game.state.next_uid += 1
        game._resolve_combat_card(game.state.players[ctx.source.player],
                                  ctx.source.shikigami, inst, cdef, None, [])
        return
    if cdef.card_type != "spell":
        raise ValueError("auto_use 目前仅支持法术牌与战斗牌")
    if not game._play_condition_met(p, cdef):
        return  # [条件] 使用前提：自动使用同检
    chosen = list(ctx.chosen or []) if inherit_target else []
    if from_hand:
        from db.schema import EffectBlock, Step
        sources = sorted((c for c in p.hand if c.id == int(card_id)),
                         key=lambda c: c.hand_seq)
        if limit is not None:
            sources = sources[:max(0, int(limit))]
        after_steps = [Step.model_validate(st) for st in (after_each or [])]
        for source in sources:
            inst = source
            played_cdef = cdef
            if cdef.options and cdef.card_type != "reinforce":
                sub = game.db.cards[cdef.options[0]]
                sub_origin = int(cdef.id) if origin_id is None else origin_id
                inst = CardInstance(uid=game.state.next_uid, id=sub.id,
                                    origin_id=sub_origin,
                                    appearance_source=source.appearance_source or source.id)
                game.state.next_uid += 1
                game._remove_from_zone(p, source)
                p.zones["exiled"].append(source)
                game.move_card(p, inst, "hand", reason="generate")
                played_cdef = sub
            game._log(f"自动使用了手牌的【{played_cdef.name}】")
            game._affected_stack.append({"controller": ctx.controller, "refs": []})
            try:
                marker = game._emit_before_card_play(ctx.controller, inst, played_cdef, "spell",
                                                     play_from="hand")
                if marker["nullified"]:  # 被无效化：跳过效果、不发使用事件
                    game.move_card(p, inst, "graveyard")
                    game._log(f"【{played_cdef.name}】的使用被无效化")
                    continue
                game.move_card(p, inst, "graveyard")
                game._resolve_block(game._played_block(p, played_cdef, inst, None),
                                    ExecContext(controller=ctx.controller,
                                                source=ctx.source, card=inst,
                                                chosen=chosen,
                                                chosen_ignore_veil=inherit_target))
            finally:
                affected = game._affected_stack.pop()["refs"]
            if ctx.source is not None and ctx.source.shikigami is not None:
                game._clear_play_delayed(
                    game.state.players[ctx.source.player].shikigami[ctx.source.shikigami])
            game._account_card_played(p, played_cdef, inst)  # 从手牌使用：计入 tags 记账
            game._emit_card_played(ctx.controller, inst.uid, played_cdef, affected,
                                   play_from="hand", triggered="auto", chosen=chosen)
            if after_steps:
                game._resolve_block(EffectBlock(steps=after_steps), ExecContext(
                    controller=ctx.controller, source=ctx.source, card=inst,
                    chosen=chosen, chosen_ignore_veil=inherit_target))
        return
    inst = CardInstance(uid=game.state.next_uid, id=int(card_id), origin_id=origin_id,
                                    appearance_source=game._appearance_source_id(ctx))  # 凭空生成，不进任何区域
    game.state.next_uid += 1
    cdef = game._materialize(p, inst, cdef)  # 生成点统一快照
    game._log(f"凭空自动使用了【{cdef.name}】")
    game._affected_stack.append({"controller": ctx.controller, "refs": []})
    try:
        marker = game._emit_before_card_play(ctx.controller, inst, cdef, "spell",
                                             play_from="void")
        if marker["nullified"]:  # 被无效化：跳过效果、入墓地、不发使用事件
            game._log(f"【{cdef.name}】的使用被无效化")
            game.move_card(p, inst, "graveyard")
            return
        game._resolve_block(game._played_block(p, cdef, inst, None), ExecContext(
            controller=ctx.controller, source=ctx.source, card=inst, chosen=chosen,
            event=ctx.event if inherit_event else None,
            chosen_ignore_veil=inherit_target))
    finally:
        affected = game._affected_stack.pop()["refs"]
    if ctx.source is not None and ctx.source.shikigami is not None:
        game._clear_play_delayed(
            game.state.players[ctx.source.player].shikigami[ctx.source.shikigami])
    game.move_card(p, inst, "graveyard")
    game._emit_card_played(ctx.controller, inst.uid, cdef, affected,
                           play_from="void", triggered="auto", chosen=chosen)


@action("spell_echo")
def spell_echo(game, ctx, *, targets: list[Ref], sequence: list[int],
               once_key: str | None = None) -> None:
    """法术回响序列（涅槃业火底层；targets 忽略）：给来源式神登记"本回合"回响能力。

    本回合中，当持有者以外的式神（含敌方）从手牌使用法术牌时（同 id 法术每回合
    至多触发一次），持有者依次凭空免费使用 sequence 中的下一张卡（每张至多一次）：
    不耗鬼火、凭空生成（用后进墓地）、play_from=void、triggered=auto，照常 emit
    on_card_played；有目标的自动使用在合法目标中随机选择。触发结算见
    spell_echo_recast（引擎在 _pending_spell_echo 中对 ext["spell_echo"] 设门）。
    己方回合开始清除（与 delay_grant scope="turn" 同步）。once_key：已登记同键
    回响时跳过（"不可叠加"）。
    """
    if ctx.source is None or ctx.source.shikigami is None:
        raise ValueError("spell_echo 需要来源式神")
    s = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami]
    if once_key is not None and s.ext.get("spell_echo", {}).get("once_key") == once_key:
        return  # 不可叠加：已登记同键回响
    s.ext["spell_echo"] = {
        "sequence": [int(c) for c in sequence], "cursor": 0,
        "triggered": [], "once_key": once_key,
    }
    game._register_spell_echo_trigger(ctx.source, s.ext["spell_echo"])
    game._log(f"{game.db.shikigami[s.id].name} 获得了法术回响（本回合）")


def _auto_cast_copy(game, controller: int, cdef, source: Ref | None, *,
                    inherit_chosen: list[Ref] | None = None,
                    emit_extra: dict | None = None,
                    method=None,
                    inherit_inst=None, appearance_source=None) -> bool:
    """凭空生成 cdef 的复制并自动结算（不耗鬼火/瞬发/替代方式），用后入墓地、
    发 on_card_played（play_from="void"，triggered="auto"）。

    choose 目标：inherit_chosen 仍在合法目标集内则沿用，否则合法目标中随机重选
    （无合法目标则不选）。play_condition 不满足时拒绝结算并返回 False。
    spell_echo_recast / mirror_spell / use_card_copy（法术）共用此管线。
    method（PlayMethod，无孔不入"以相同使用方式复制"）：按该方式的效果块结算
    （爆能 effects 追加同主动使用）；复制不支付能量——爆能 X 的 X 口径暂按复制者
    （source 式神）自身当前能量快照（**口径待裁决，见 questions.md**）。
    inherit_inst（原牌实例）：复制继承其实例修饰 mods（已展示/不消耗鬼火/
    rebound_lost 失去弹回等）与结附灵咒（全卡盘点(10)：复制牌带原牌增减益/状态）。
    觉醒牌复制（subtype=awaken 且 source 为式神）：走完整觉醒换绑
    （engine._awaken_rebind + on_awakened + 永久身材增益，与主动使用同流程）。
    """
    from core import targets as targets_mod
    from core.model import CardInstance
    p = game.state.players[controller]
    if cdef.play_condition and not game._play_condition_met(p, cdef):  # 投影校验，拒绝不结算
        return False
    if inherit_inst is not None:
        appearance_source = inherit_inst.appearance_source or inherit_inst.id
    elif appearance_source is None:
        appearance_source = game._appearance_source_id(
            ExecContext(controller=controller, source=source))
    inst = CardInstance(  # 凭空生成，不进入任何区
        uid=game.state.next_uid, id=cdef.id, appearance_source=appearance_source)
    game.state.next_uid += 1
    transformed = p.ext.get("card_transforms", {}).get(inst.id)
    if transformed is not None:
        inst.id = int(transformed)
        cdef = game.db.cards[inst.id]
    if inherit_inst is not None:
        inst.mods = dict(inherit_inst.mods)  # 实例修饰照搬（已展示/失去弹回等）
        inst.invocations = [dict(e) for e in inherit_inst.invocations]  # 结附灵咒照搬
    if method is not None and method.energy_cost == "all":
        # 爆能 X 复制：X 按复制者自身当前能量快照（口径待裁决——questions.md）
        if source is not None and source.shikigami is not None:
            inst.mods["burst_x"] = \
                game.state.players[source.player].shikigami[source.shikigami].energy
    chosen: list[Ref] = []
    if cdef.target.kind == "choose":
        pool = targets_mod.spec_pool_refs(game, cdef.target, controller, targeted=True)
        inherited = [r for r in (inherit_chosen or []) if r in pool]
        if inherited:
            chosen = inherited[:1]
        elif pool:
            chosen = [game.rng.choice(pool)]  # 自动使用：合法目标中随机选
    # 觉醒牌复制：分身获得完整觉醒能力（觉醒前→换绑；效果结算后→觉醒后+永久身材）
    awaken_si: int | None = None
    if (cdef.subtype == "awaken" and source is not None
            and source.shikigami is not None):
        awaken_si = source.shikigami
    game._affected_stack.append({"controller": controller, "refs": []})
    try:
        marker = game._emit_before_card_play(controller, inst, cdef, "spell",
                                             play_from="void")
        if marker["nullified"]:  # 被无效化：跳过效果、入墓地、不发 on_card_played
            game._log(f"【{cdef.name}】的使用被无效化")
            game.move_card(p, inst, "graveyard")
            return True
        if awaken_si is not None:
            game._awaken_rebind(p, controller, awaken_si, cdef, inst, inst.uid)
        game._resolve_block(game._played_block(p, cdef, inst, method), ExecContext(
            controller=controller, source=source, card=inst,
            chosen=chosen, is_ability=True))
        if awaken_si is not None:
            game.emit("on_awakened", player=controller, shikigami=awaken_si,
                      uid=inst.uid,
                      target=Ref(player=controller, shikigami=awaken_si))
            game._queue_awaken_stats(controller, awaken_si, cdef, inst)
    finally:
        affected = game._affected_stack.pop()["refs"]
    inst.mods.pop("burst_x", None)  # 爆能 X 快照仅本次结算有效（同主出牌路径）
    game.move_card(p, inst, "graveyard")  # 凭空生成的幻象牌用后入墓地
    game._emit_card_played(controller, inst.uid, cdef, affected,
                           play_from="void", play_method=method.id if method else None,
                           triggered="auto", chosen=chosen,
                           extra=emit_extra)
    return True


@action("mirror_spell")
def mirror_spell(game, ctx, *, targets: list[Ref]) -> None:
    """复制施法（烟烟罗的分身"会复制她使用的法术牌"）：on_card_played 时机，
    凭空复制事件中的牌并自动使用一次（相同使用方式——原事件 play_method 沿用，
    爆能复制走爆能结算；爆能 X 的 X 暂按分身自身能量，口径待裁决见 questions.md）。

    主动/响应/自动使用均触发（维护者定案：并非仅主动使用）——复制自身发出的事件
    带 mirror_copy 标记，不再触发复制（防递归）；觉醒牌可复制（全卡盘点(10)：
    分身获得完整觉醒能力然后获得能量——_auto_cast_copy 觉醒换绑通道）。
    复制牌继承原牌实例修饰（已展示/不消耗鬼火/失去弹回等）与结附灵咒。
    choose 目标沿用原选（仍合法）否则随机重选。
    """
    event = ctx.event or {}
    if event.get("name") != "on_card_played" or event.get("mirror_copy"):
        return
    if ctx.source is None or ctx.source.shikigami is None:
        return
    played = game._card_by_uid(event.get("uid"))
    if played is None:
        return
    cdef = game.db.cards[played.id]
    method = None
    pm = event.get("play_method")
    if pm:
        method = next((m for m in cdef.methods if m.id == pm), None)
    s = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami]
    game._log(f"{game.db.shikigami[s.id].name} 复制并自动使用了「{cdef.name}」")
    _auto_cast_copy(game, ctx.controller, cdef, ctx.source,
                    inherit_chosen=event.get("chosen"),
                    emit_extra={"mirror_copy": True},
                    method=method, inherit_inst=played)


@action("use_card_copy")
def use_card_copy(game, ctx, *, targets: list[Ref], card_id: int) -> None:
    """额外使用指定牌的复制（爆能"{额外使用'三太郎之斧'}"类）：凭空生成并自动使用，
    不耗鬼火/瞬发/出击次数；用后入墓地并发 on_card_played（play_from="void"，
    triggered="auto"）。链式"再额外使用"= 数据侧并列多个 step。

    法术牌 = 基础方式效果结算（_auto_cast_copy）；战斗牌 = 基础方式战斗结算
    （来源式神须在场，合法性以 _resolve_combat_card 自带检查为准）。
    """
    cdef = game.db.cards[card_id]
    if cdef.card_type != "combat":
        _auto_cast_copy(game, ctx.controller, cdef, ctx.source,
                        appearance_source=game._appearance_source_id(ctx))
        return
    if ctx.source is None or ctx.source.shikigami is None:
        return
    p = game.state.players[ctx.controller]
    si = ctx.source.shikigami
    if not p.shikigami[si].in_play:
        return  # 来源式神不在场无法使用战斗牌复制
    from core.model import CardInstance
    inst = CardInstance(
        uid=game.state.next_uid, id=card_id,
        appearance_source=game._appearance_source_id(ctx))  # 凭空生成，不进入任何区
    game.state.next_uid += 1
    game._affected_stack.append({"controller": ctx.controller, "refs": []})
    try:
        game._resolve_combat_card(p, si, inst, cdef, None, [])
    finally:
        affected = game._affected_stack.pop()["refs"]
    game.move_card(p, inst, "graveyard")
    game._emit_card_played(ctx.controller, inst.uid, cdef, affected,
                           play_from="void", triggered="auto", chosen=[])


@action("spell_echo_recast")
def spell_echo_recast(game, ctx, *, targets: list[Ref]) -> None:
    """法术回响的自动使用（内部步，由引擎收集门触发；targets 忽略）。

    复查（收集到结算间局面可能已变）：同 id 法术每回合至多触发一次、序列游标未走完。
    凭空生成序列下一张并免费自动使用：不耗鬼火、用后进墓地、play_from=void、
    triggered=auto；有 choose 目标时在合法目标中随机选择。照常 emit on_card_played
    （会再次触发持有者"使用法术牌时"类能力）。
    """
    if ctx.source is None or ctx.source.shikigami is None:
        return
    s = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami]
    echo = s.ext.get("spell_echo")
    if echo is None:
        return
    sid = (ctx.event or {}).get("shikigami")
    if sid in echo["triggered"] or echo["cursor"] >= len(echo["sequence"]):
        return
    echo["triggered"].append(sid)
    cid = echo["sequence"][echo["cursor"]]
    echo["cursor"] += 1
    p = game.state.players[ctx.controller]
    cdef = game.db.cards[cid]
    if cdef.play_condition and not game._play_condition_met(p, cdef):  # 投影校验过不了就跳过
        return
    game._log(f"{game.db.shikigami[s.id].name} 的法术回响自动使用了「{cdef.name}」")
    if _auto_cast_copy(game, ctx.controller, cdef, ctx.source,
                        appearance_source=game._appearance_source_id(ctx)):
        game._clear_play_delayed(s)  # "本次使用期间"延迟能力的窗口随自动使用结束


@action("cancel_attack")
def cancel_attack(game, ctx, *, targets: list[Ref]) -> None:
    """取消本次攻击（鸦羽疾走"自动使用并取消本次攻击"）。

    响应 on_before_assault 时置事件取消旗标；战斗流程在响应结算后检查并终止战斗。
    已支付的出击次数/鬼火不退还。非该时机的使用静默跳过。
    """
    marker = (ctx.event or {}).get("cancel")
    if isinstance(marker, dict):
        marker["cancelled"] = True
        game._log("本次攻击被取消")


@action("attack_replace")
def attack_replace(game, ctx, *, targets: list[Ref]) -> None:
    """攻击替换（烬染不夜"攻击时改为对两个随机敌方角色造成等同于自身力量与战力
    之和的伤害"）。

    响应 on_before_assault（condition: {attacker_shikigami: self}）时置事件替换旗标；
    战斗流程以效果伤害替换先攻/交战阶段（无交战、不受反击，on_after_assault 照常发出）。
    """
    marker = (ctx.event or {}).get("attack_replace")
    if isinstance(marker, dict):
        marker["active"] = True


@action("battle_retarget")
def battle_retarget(game, ctx, *, targets: list[Ref],
                    include_original: bool = False, immediate: bool = False) -> None:
    """交战目标改换为随机敌方角色，仅当前战斗中登记有效。

    默认排除原交战目标；include_original=True 时原目标也进入随机池。
    immediate=True 时在登记时随机并保存目标；同名效果各自结算并依次应用。
    """
    if not game._battle_stack:
        return
    bid = game._battle_stack[-1]
    original = (ctx.event or {}).get("victim")
    for ref in targets:
        if ref.shikigami is None:
            continue
        chosen = None
        if immediate:
            pool = target_rules.pool_refs(game, "enemy_character", ref.player)
            if not include_original and isinstance(original, Ref):
                pool = [r for r in pool if r != original]
            chosen = game.rng.choice(pool) if pool else None
        game._battle_retarget.setdefault(bid, []).append(
            (ref, bool(include_original), bool(immediate), chosen))


@action("fragile_echo")
def fragile_echo(game, ctx, *, targets: list[Ref]) -> None:
    """蚀刃毒羽（维护者答复(2)）："攻击时"记录目标当前破甲量，登记一次性
    "本次战斗结束后赋予等量破甲"（引擎 _battle_echo，战斗中止则丢弃）。

    无破甲（量 ≤ 0）/ 不在战斗中：空操作（条件 {victim_has_fragile} 已在块级过滤）。
    """
    if not game._battle_stack:
        return
    bid = game._battle_stack[-1]
    for ref in targets:
        p = game.state.players[ref.player]
        holder = p.shikigami[ref.shikigami] if ref.shikigami is not None else p
        if holder.shield < 0:
            game._battle_echo.setdefault(bid, []).append((ref, -holder.shield, ctx.source))
            game._log(f"蚀刃毒羽记录了 {-holder.shield} 点破甲（战斗结束后回赋）")


@action("reapply_attack_buff_power")
def reapply_attack_buff_power(game, ctx, *, targets: list[Ref]) -> None:
    """灵矢贯虹"本次攻击获得当前自身法术牌强化效果的力量加成"（维护者答复(3)）：
    把目标当前 attack_buffs 挂账（起弓/离/无我）的力量部分合计，作为一条新的
    攻击后到期强化再次临时授予——仅力量，关键字部分不重复；无挂账为空操作。
    """
    for ref in targets:
        if ref.shikigami is None:
            continue
        s = game.state.players[ref.player].shikigami[ref.shikigami]
        total = sum(e.get("power", 0) for e in s.attack_buffs)
        if total:
            s.temp_power += total
            game._record_max_power(s)
            s.attack_buffs.append({"power": total, "keywords": [],
                                   **_effect_source(game, ctx)})
            game._log(f"{game.db.shikigami[s.id].name} 再次获得法术强化的 {total} 力量加成")
            game._visual_stat(ref)


@action("trigger_form_enter")
def trigger_form_enter(game, ctx, *, targets: list[Ref],
                       shikigami: int | str = "self") -> None:
    """触发控制者指定式神当前形态的进场时效果块（再执行一次 form 的 effects）——
    灵矢贯虹羁绊"攻击前触发萤草当前形态进场效果"；未结附形态为空操作。targets 忽略。
    """
    if shikigami == "self":
        if ctx.source is None or ctx.source.shikigami is None:
            raise ValueError("trigger_form_enter(shikigami=self) 需要来源式神")
        si: int | None = ctx.source.shikigami
    else:
        p0 = game.state.players[ctx.controller]
        si = next((i for i, s in enumerate(p0.shikigami) if s.id == int(shikigami)), None)
    if si is None:
        return
    p = game.state.players[ctx.controller]
    s = p.shikigami[si]
    if s.form is None:
        return  # 未结附形态：空操作
    cdef = game.db.cards[s.form.id]
    if cdef.effects.steps and cdef.effects.when == "on_play":
        game._log(f"触发了{game.db.shikigami[s.id].name}当前形态【{cdef.name}】的进场效果")
        game._resolve_block(cdef.effects, ExecContext(
            controller=ctx.controller,
            source=Ref(player=ctx.controller, shikigami=si), card=s.form))


@action("retreat")
def retreat(game, ctx, *, targets: list[Ref]) -> None:
    """目标式神移回准备区（与 enter_combat 对称；风神一扇组合用）。

    仅对战斗区式神有效（准备区式神为空操作）；召唤物无准备区可归，退回即离场（非气绝）。
    """
    for ref in targets:
        if ref.shikigami is None:
            continue
        p = game.state.players[ref.player]
        if p.combat_index == ref.shikigami:
            game._retreat(p, ref.shikigami)


@action("discard")
def discard(game, ctx, *, targets: list[Ref], shikigami: int | str = "self",
            count: int | None = None, card_id: int | None = None,
            card_type: str | None = None, random_pick: bool = False) -> None:
    """弃掉控制者手牌中符合谓词的牌（移入墓地；targets 忽略）。

    shikigami="self" 弃来源式神所属的牌（射怪鸟事 = discard + draw 两步组合）；
    shikigami="all" 弃全部手牌；count 限制弃牌张数（缺省弃全部符合者）；
    card_id 指定时按数据 id 精确弃牌（百闻一得"弃掉一张'明灯'"，优先于 shikigami）。
    card_type：限定卡牌主类型（余辉"弃一张幻境牌"= shikigami="all" + card_type
    ="field" + count=1）；random_pick：count 张随机选取而非顺序取首（"选择一张弃置"
    类——随机代替玩家选择，同 search_deck 惯例）。
    结算后把实际弃牌数写入块内暂存 ctx.memo["discarded_count"]（供后续 step 的
    {"memo": key} 动态数值引用，如 draw"弃多少抽多少"）。
    """
    p = game.state.players[ctx.controller]
    if card_id is not None:
        pool = [c for c in p.hand if c.id == int(card_id)]
    elif shikigami == "all":
        pool = list(p.hand)
    else:
        if shikigami == "self":
            if ctx.source is None or ctx.source.shikigami is None:
                raise ValueError("discard(shikigami=self) 需要来源式神")
            sid = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami].id
        else:
            sid = int(shikigami)
        pool = [c for c in p.hand if game.db.cards[c.id].shikigami == sid]
    if card_type is not None:
        pool = [c for c in pool if game.db.cards[c.id].card_type == card_type]
    if random_pick:
        n = len(pool) if count is None else min(int(count), len(pool))
        pool = game.rng.sample(pool, n)
    elif count is not None:
        pool = pool[:count]
    for c in pool:
        game._log(f"{p.name} 弃掉了【{game.db.cards[c.id].name}】")
        game.move_card(p, c, "graveyard", reason="effect")
    if ctx.memo is not None:
        ctx.memo["discarded_count"] = len(pool)


@action("grant_immunity")
def grant_immunity(game, ctx, *, targets: list[Ref], scope: str = "turn",
                   kind: str = "combat_damage", from_side: str | None = None,
                   unique: bool = False) -> None:
    """授予目标式神/牌手伤害免疫（不可饶恕"本回合用过黄金羽则免疫战斗伤害"；觉醒·山童
    "免疫敌方非战斗伤害"；舍生"本回合你免疫所有伤害"——目标为牌手）。

    kind="combat_damage"（缺省）：免疫 kind ∈ (combat, counter) 的战斗伤害；
    kind="effect"：免疫非战斗伤害（法术/能力等），from_side="enemy" 限定伤害来源
    属于敌方（无来源/己方来源不免疫）；kind="all"：免疫全部伤害（牌手目标=舍生；
    式神目标=桃红簇簇"免疫该伤害"）；kind="fragile_source"：免疫当前持有破甲的
    敌方式神造成的伤害（霸主；来源须为式神，牌手来源不免疫），伤害类别不限。
    scope="turn"：免疫到当前回合结束——以回合号记账（{"turn": 当前回合}），
    按回合号比对，跨回合自然过期，无需清理；scope="perm"：无过期键，
    持续在场期间有效，随气绝清除（immunities 气绝清空，复活需重新授予）；
    scope="once"：消耗式，命中匹配类别即免疫一次并移除（桃红簇簇）；在伤害时点
    临时授予时绑定当前伤害事件，事件结束清理未被消耗的条目；
    scope="form"：形态作用域——条目带 form 标记，随形态离场经 _destroy_form 清除
    （霸主为形态牌；气绝清空 immunities 的既有通道同样生效）。
    scope="battle"：仅当前战斗、仅式神目标——条目绑定当前 battle id，不覆盖嵌套战斗，
    战斗终止点统一清除（立直）；战斗牌前置效果中绑定紧随其后的本次战斗。
    scope="next_battle"：战斗外授予、绑定目标下一次作为攻击者发起的战斗——挂账
    ext["next_battle_immunities"]，战斗开始时经 _resolve_combat 消费（条目绑定该
    战斗 id，全程免疫其战斗伤害；气绝清除）。倒计时能力块内无战斗上下文，
    "本次战斗免疫战斗伤害"类用此（觉醒·山风，维护者定案(8)：全程免疫）；
    消费时 nested 缺省 True——覆盖该次战斗内的嵌套战斗（维护者定案(10)），
    挂账显式 nested: false 可收窄为仅本战斗。
    unique=True：目标已持有同等免疫条目时不再重复授予（维护者答复(3)：不可饶恕
    "若不具有该能力则获得"——回合内多次使用黄金羽只授予一次）。
    """
    if scope not in ("turn", "perm", "once", "form", "battle", "next_battle"):
        raise ValueError(f"未知 grant_immunity 作用域: {scope}")
    if kind not in ("combat_damage", "effect", "all", "fragile_source"):
        raise ValueError(f"未知 grant_immunity 免疫类别: {kind}")
    if from_side not in (None, "enemy"):
        raise ValueError(f"未知 grant_immunity 来源限定: {from_side}")
    if scope == "battle" and any(ref.shikigami is None for ref in targets):
        raise ValueError("grant_immunity(scope=battle) 仅支持式神目标")
    for ref in targets:
        entry: dict = {"kind": kind}
        if from_side is not None:
            entry["from"] = from_side
        if scope == "turn":
            entry["turn"] = game.state.turn
        if scope == "once":
            entry["once"] = True  # 消耗式免疫：命中即移除（_combat_immune/_effect_immune）
            damage_event = (ctx.event or {}).get("damage")
            if damage_event is not None:
                # 伤害时点临时授予只服务当前事件；屏障等提前终止时由队列清理未消耗项。
                entry["damage_event"] = id(damage_event)
        if scope == "form":
            entry["form"] = True  # 形态作用域：形态离场经 _destroy_form 清除（霸主）
        if scope == "battle" and game._battle_stack:
            entry["battle"] = game._battle_stack[-1]
        if ref.shikigami is None:
            # 牌手级免疫（舍生）：存 PlayerState.immunities，伤害管线按回合号过期
            pl = game.state.players[ref.player]
            pl.immunities.append(entry)
            game._log(f"{pl.name} 免疫所有伤害（本回合）")
            continue
        s = game.state.players[ref.player].shikigami[ref.shikigami]
        if s.in_play:
            if unique and any(e.get("kind") == kind and e.get("from") == from_side
                              and (scope == "perm" or e.get("turn") == game.state.turn)
                              for e in s.immunities):
                continue
            if scope == "next_battle" or (scope == "battle" and not game._battle_stack):
                # 战斗外挂账：下一次作为攻击者的战斗开始时消费（_resolve_combat）。
                # scope=battle 在战斗牌前置效果中即绑定紧随其后的本次战斗。
                entry = {"kind": kind, "from": from_side}
                if scope == "battle":
                    entry["nested"] = False  # 立直仅限本次战斗，不覆盖其中的嵌套战斗
                s.ext.setdefault("next_battle_immunities", []).append(entry)
                game._log(f"{game.db.shikigami[s.id].name} 将在其下一次攻击的战斗中免疫伤害")
                continue
            s.immunities.append(entry)
            label = {"combat_damage": "战斗伤害", "effect": "非战斗伤害", "all": "所有伤害",
                     "fragile_source": "破甲式神的伤害"}[kind]
            scope_label = {"turn": "本回合", "perm": "持续", "once": "下一次",
                           "form": "形态在场", "battle": "本次战斗"}[scope]
            game._log(f"{game.db.shikigami[s.id].name} 免疫{label}（{scope_label}）")


@action("grant_redirect")
def grant_redirect(game, ctx, *, targets: list[Ref], to: str = "player",
                   uses: int = 1) -> None:
    """授予目标式神伤害转移（血蝠之盾"下一次将受到的伤害改由其牌手承受"）。

    挂账 ext["damage_redirects"]（每层独立，多张可叠加；气绝清除）：伤害事件流程
    护甲计算后批次优先级 2（rules.md 第五章步骤6②，①类 on_after_shield 监听者先结算）
    消耗一层，以受伤者的牌手为受伤者、护甲计算后余量为伤害值重新结算该伤害事件
    ——牌手的护甲/破甲/免疫照常参与，式神自身的屏障不因持挂账而消耗、其护甲先
    参与计算；伤害类别不限（维护者定案(5)）。
    to 目前仅支持 "player"（改由其牌手承受）；uses 为每层可转移次数（缺省 1）。
    """
    if to != "player":
        raise ValueError(f"未知 grant_redirect 转移目标: {to}")
    for ref in targets:
        if ref.shikigami is None:
            continue
        s = game.state.players[ref.player].shikigami[ref.shikigami]
        if not s.in_play:
            continue
        for _ in range(int(uses)):
            s.ext.setdefault("damage_redirects", []).append({"to": to})
        game._log(f"{game.db.shikigami[s.id].name} 将受到的伤害将改由其牌手承受")


@action("gain_orb")
def gain_orb(game, ctx, *, targets: list[Ref], amount: int = 1,
             side: str | None = None) -> None:
    """获得 amount 点鬼火（镇魂歌；targets 忽略）；emit on_orb_changed。
    side="self"/"opponent"：改由指定方获得（福满乾坤依次对双方）；缺省控制者。"""
    pi = ctx.controller if side in (None, "self") else 1 - ctx.controller
    p = game.state.players[pi]
    old = p.orb
    p.orb += amount
    if game.config.orb_cap is not None:
        p.orb = min(p.orb, game.config.orb_cap)
    if p.orb != old:
        game.emit("on_orb_changed", player=pi, old=old, new=p.orb, reason="gain_orb")


@action("bump_ext")
def bump_ext(game, ctx, *, targets: list[Ref], key: str, amount: int = 1,
             value: str | int | None = None, host: str | None = None,
             append: bool = False, with_ref: bool = False) -> None:
    """目标式神/牌手的 ext 计数累加（鸩 x = 基础+觉醒倒计时生效合计：作为倒计时块的
    一个 step 表达"每触发一次 +1"；ext 不随气绝清除，跨气绝保留）。
    value 给出时改为直接写入该值（非累加）——旗标/名值类 ext 键通道（不弃
    "本回合气绝时替换为'棺材'"写 coffin_on_defeat=实体 id；干扰投掷写
    no_damage_vs_inv=灵咒名）。清除时机由 core/registry.EXT_KEYS 登记表决定。
    host="controller"：无论目标是谁都写入控制者牌手 ext（"结附己方牌手"类效果，
    干扰投掷定案(7)）；append=True：同键改为列表追加（多条并存）；
    with_ref=True：追加条目记为 {"value": value, "ref": [player, 座次]}——
    牌手结附但限定具体目标式神身份时使用（气绝/复活不丢失）。"""
    for ref in targets:
        if host == "controller":
            holder = game.state.players[ctx.controller]
        else:
            pl = game.state.players[ref.player]
            holder = pl.shikigami[ref.shikigami] if ref.shikigami is not None else pl
        if append:
            entry = ({"value": value, "ref": [ref.player, ref.shikigami]}
                     if with_ref else value)
            holder.ext.setdefault(key, []).append(entry)
        elif value is not None:
            holder.ext[key] = value  # 直接写入（旗标/名值类键）
        else:
            holder.ext[key] = holder.ext.get(key, 0) + amount
        if isinstance(holder, PlayerState) and key in {"bond_effect_times", "inv_override"}:
            game._register_ability_display(
                holder, f"ext:{key}", ctx, stackable=False)


@action("turn_mark")
def turn_mark(game, ctx, *, targets: list[Ref], key: str,
              count: bool = False) -> None:
    """给控制者打上"每回合合计一次"标记（targets 忽略；寂寥心象）。

    标记存于 `PlayerState.ext["turn_marks"]`，任一回合开始（双方）清除；
    能力触发条件以 {turn_mark_not: key} 求值（条件迷你语言）。
    count=True 时按次累加为 int（鸮鸣"若是本回合第二次触发"计数通道，
    以 {turn_count_eq: {key, count}} 求值）；同键混用旗标/计数未定义。
    """
    p = game.state.players[ctx.controller]
    marks = p.ext.setdefault("turn_marks", {})
    if count:
        marks[key] = int(marks.get(key) or 0) + 1
    else:
        marks[key] = True


@action("convert_damage")
def convert_damage(game, ctx, *, targets: list[Ref], to: str = "fragile") -> None:
    """伤害转化标记（targets 忽略）：登记到当前战斗上下文——该战斗中鸩参与（作为伤害
    来源或受伤者）的战斗伤害转化为等量的破甲（毒蚀，全卡盘点(6)；伤害管线于"护甲
    计算前1"锚点读取，战斗终止点清除；登记来源 Ref 即参与者口径的鸩）。

    主动使用战斗牌时由战斗牌流程提取本步绑定该次战斗（不按普通 step 执行）；
    响应插入使用时作为普通动作执行，登记到被插入的当前战斗。
    """
    if to != "fragile":
        raise ValueError(f"未知 convert_damage 转化类型: {to}")
    if not game._battle_stack:
        return
    game._battle_convert[game._battle_stack[-1]] = ctx.source


@action("pre_battle_attack")
def pre_battle_attack(game, ctx, *, targets: list[Ref], at: str = "chosen",
                      skip_if_target_defeated: bool = True,
                      continue_on_defeat: bool = True) -> None:
    """战斗牌流程提取的前置攻击标记；主动战斗牌由引擎结算，不作为普通效果步执行。

    at="chosen" 以卡牌选择目标发起独立攻击，不继承本牌战力/关键词；
    skip_if_target_defeated 控制目标气绝后是否跳过原战斗；continue_on_defeat
    控制攻击者在前置攻击中气绝后是否仍进入原战斗（复活过也不算未气绝）。
    """
    return None


@action("launch_attack")
def launch_attack(game, ctx, *, targets: list[Ref], shikigami: int | str = "self",
                  at: str | None = None, at_index: int = 0,
                  keywords: list[str] | None = None,
                  ignore_veil: bool = False, random_order: bool = False) -> None:
    """令指定式神发起一次额外攻击（协战/崩山/来打我呀类；除 "target" 外 targets 忽略）。

    不耗鬼火、不耗出击次数；在准备区则自动进战斗区（沿用 _battle_flow 现有行为）；
    走正常战斗流程（反击照常，无战斗牌加成——就是一次普通攻击）。
    气绝/未出战/0 级（未在场）为空操作；定义 no_attack 的召唤物（冰墙"不能发动
    攻击"）同样为空操作。shikigami="self" 取来源式神；"target" 取卡牌选择目标
    所指式神（来打我呀"使一个敌方式神立刻发动攻击"，可为敌方）；否则按数据 id
    定位控制者式神。
    at="chosen"：战斗目标取本效果的卡牌选择目标（冰封[羁绊]"雪童子对其发动一次
    攻击"——有目标的战斗）；多选择目标卡牌用 at_index 按序取（麓鸣·灭：
    at=chosen + at_index=1 取第二目标）；at="event"：战斗目标取触发事件
    payload 的 "shikigami" 字段（鬼斩"反击该式神"——Ref 直接用，int 座次按事件
    player 方解析）；at="targets"：战斗目标取本步已解析目标（配合 step target 的
    context 键）；at="other_enemy"：战斗目标取触发事件 attacker 以外的一名
    未气绝敌方角色（随机，enemy_character 池——含敌方牌手；非主动指定故帷幕
    不限制；attacker 为己方式神时池 = 任一未气绝敌方角色——声东击西响应，
    全卡盘点(16)）；缺省为无目标战斗（敌战斗区空则直击牌手）。
    keywords：本次攻击的战斗关键字（影杀三连 [直击]）——发起前经
    ext["next_battle_keywords"] 挂账，战斗开始消费（同 next_battle 通道）。
    ignore_veil=True：战斗目标持帷幕也照常发起（灵咒效果不受帷幕限制，定案(4)，
    友切）；缺省 False 走 _battle_flow 帷幕再校验。
    random_order=True：把本步已解析目标集合作为攻击者，随机排序后各发起一次；
    轮到已气绝或离场者时由单目标路径跳过。缺省 False 保持原有单目标接口。
    """
    if game.state.pending_end or game.state.winner is not None:
        return  # 牌手气绝立即终止，含 random_order 的后续攻击者
    if random_order:
        refs = list(targets)
        game.rng.shuffle(refs)
        for ref in refs:
            launch_attack(game, ctx, targets=[ref], shikigami="target", at=at,
                          at_index=at_index, keywords=keywords, ignore_veil=ignore_veil)
        return
    if shikigami == "self":
        if ctx.source is None or ctx.source.shikigami is None:
            raise ValueError("launch_attack(shikigami=self) 需要来源式神")
        pi, idx = ctx.source.player, ctx.source.shikigami
    elif shikigami == "target":
        ref = targets[0] if targets else None
        if ref is None or ref.shikigami is None:
            return  # 无有效目标：空操作
        pi, idx = ref.player, ref.shikigami
    else:
        pi = ctx.controller
        idx = game._find_shikigami(game.state.players[pi], int(shikigami))
        if idx is None:
            return  # 未出战：空操作
    s = game.state.players[pi].shikigami[idx]
    if not s.in_play and not game._defeated_actionable(s):
        return  # 气绝/离场/0 级：空操作（气绝可行动变形实体除外）
    if getattr(game.db.shikigami[s.id], "no_attack", False):
        return  # 不能发动攻击（冰墙）
    from core import targets as targets_mod  # 参数名 targets 遮蔽模块名，局部别名引入
    combat_target: Ref | None = None
    if at == "chosen" and ctx.chosen:
        i = int(at_index)
        if 0 <= i < len(ctx.chosen):
            combat_target = ctx.chosen[i]
    elif at == "event":
        val = (ctx.event or {}).get("shikigami")
        if isinstance(val, Ref):
            combat_target = val
        elif isinstance(val, int):
            epl = (ctx.event or {}).get("player")
            if isinstance(epl, int):
                combat_target = Ref(player=epl, shikigami=val)
        if combat_target is None:
            return  # 事件无目标信息：空操作
    elif at == "targets":
        # 战斗目标取本步已解析目标（友切"攻击该式神"——目标经 step target 的
        # context 键 card_shikigami 解析：被使用牌所属式神的在场座次）
        if targets and targets[0].shikigami is not None:
            combat_target = targets[0]
        else:
            return  # 无可攻击目标（未出战/气绝/中立牌）：空操作
    elif at == "other_enemy":
        # 声东击西响应：发起攻击者以外的一名未气绝敌方角色（随机；敌方牌手入池）。
        # 发起攻击者为己方式神时其本就不在敌方池——池即"任一未气绝敌方角色"
        pool = targets_mod.pool_refs(game, "enemy_character", ctx.controller)
        atk = (ctx.event or {}).get("attacker")
        if isinstance(atk, Ref):
            pool = [r for r in pool if r != atk]
        if not pool:
            return
        combat_target = game.rng.choice(pool)
    if keywords:
        s.ext.setdefault("next_battle_keywords", []).extend(
            {"keyword": str(k)} for k in keywords)
    game._log(f"{game.db.shikigami[s.id].name} 发起了一次额外攻击")
    game._resolve_combat(Ref(player=pi, shikigami=idx), s, target=combat_target,
                         ignore_veil=ignore_veil)


@action("counter_piercing")
def counter_piercing(game, ctx, *, targets: list[Ref]) -> None:
    """反击贯通标记（targets 忽略）：登记到当前战斗上下文——该战斗中被攻击方的反击
    伤害具有贯通（贯通修正批次对反击（is_counter）的例外，rules.md 第五章步骤3；战斗终止点清除）。

    主动使用战斗牌时由战斗牌流程提取本步绑定该次战斗（不按普通 step 执行）；
    响应插入使用时作为普通动作执行，登记到被插入的当前战斗。
    """
    if not game._battle_stack:
        return
    game._battle_counter_piercing.add(game._battle_stack[-1])


@action("boost_damage")
def boost_damage(game, ctx, *, targets: list[Ref], amount: int = 0) -> None:
    """伤害增幅（targets 忽略）：在伤害时点改写事件中可变伤害对象的数值 +amount（只增）。

    amount=0（或负值）为空操作；须挂在伤害时点批次（on_damage_start 等 payload 含
    damage 的事件）上，配合条件（如 {source_shikigami: self, kind: effect}）使用。
    """
    ev = (ctx.event or {}).get("damage")
    if ev is None or amount <= 0:
        return
    ev.amount += amount


@action("pierce_damage")
def pierce_damage(game, ctx, *, targets: list[Ref]) -> None:
    """令当前伤害事件获得贯通（targets 忽略；挂含 damage 的伤害时点批次）。"""
    ev = (ctx.event or {}).get("damage")
    if ev is not None:
        ev.piercing = True


@action("reduce_damage")
def reduce_damage(game, ctx, *, targets: list[Ref], amount: int = 0) -> None:
    """伤害减免（targets 忽略）：在伤害时点改写事件中可变伤害对象的数值 -amount（只减，
    下限 0——boost_damage 的镜像；鸮之守护"受到伤害时减少1点"用）。

    须挂在伤害时点批次（on_damage_start 等 payload 含 damage 的事件）上，配合条件
    （如 {victim_shikigami: self}）使用。
    """
    ev = (ctx.event or {}).get("damage")
    if ev is None or amount <= 0:
        return
    previous = ev.amount
    ev.amount = max(0, ev.amount - amount)
    if previous > 0 and ev.amount == 0:
        game._visual_damage_zero(ev)


@action("scale_damage")
def scale_damage(game, ctx, *, targets: list[Ref], multiplier: int = 1,
                 divisor: int = 1, rounding: str = "ceil") -> None:
    """按 multiplier/divisor 缩放事件伤害；默认除法向上取整。"""
    ev = (ctx.event or {}).get("damage")
    if ev is not None:
        value = ev.amount * multiplier
        ev.amount = (value + divisor - 1) // divisor if rounding == "ceil" else value // divisor


@action("cancel_damage")
def cancel_damage(game, ctx, *, targets: list[Ref]) -> None:
    """终止当前伤害事件（同生共死"消耗3能量，终止当前伤害事件"；targets 忽略）：
    伤害值归零（ev.amount=0）——挂"护甲计算后"批次时，归零断点使原事件在免疫
    判定前终止（转移/扣减生命/受伤时机均不再结算）。与 grant_immunity scope=once
    的区别：不授予免疫条目——护甲先把伤害归零的场合无残留（全卡盘点(17) 定案）。

    须挂在伤害时点批次（payload 含 damage 的事件）上，配合致死判定条件
    （{damage_lethal: true}）使用。
    """
    ev = (ctx.event or {}).get("damage")
    if ev is None:
        raise ValueError("cancel_damage 须挂伤害事件批次的能力块")
    if ev.amount <= 0:
        return
    ev.amount = 0
    game._log("本次伤害事件被终止")


@action("power_override")
def power_override(game, ctx, *, targets: list[Ref], on: bool = True,
                   scope: str | None = None) -> None:
    """力量覆写（山童笨拙类）：on=True 时目标式神力量视为 0（覆盖基础+永久+临时+
    战力层；光环类增减益——dyn_power 动态光环与灵咒结附层——不被覆盖，全卡盘点(3)，
    eff_power 覆写层）；on=False 解除。形态离场、式神气绝时自动清除。
    scope="turn"（闪烁"本回合力量变为 0"）：半回合作用域——任一回合开始时随
    ext["power_zero_turn"] 通道一并解除（min_health_turn 先例，双方清除）。"""
    for ref in targets:
        if ref.shikigami is None:
            continue
        s = game.state.players[ref.player].shikigami[ref.shikigami]
        if on:
            s.ext["power_zero"] = True
            if scope == "turn":
                s.ext["power_zero_turn"] = True
        else:
            s.ext.pop("power_zero", None)
            s.ext.pop("power_zero_turn", None)


def _orb_count(value: int | dict, p: PlayerState, base_default: int) -> int:
    """次数参数解析：int 直取；{"orb": true} = 1 + 效果结算时剩余鬼火（基础 1 次 +
    每点剩余鬼火重复 1 次，0 火仍执行基础 1 次——维护者答复）；
    {"ext": key, "base": n} = base + 效果归属玩家 PlayerState.ext[key] 计数
    （流霰"本局每从手牌使用过一张'雪球'额外重复一次"，读 snowball_used_game）；
    {"countdown_sum": true} = 该玩家所有式神当前倒计时总和（岚"X为你所有式神当前
    [倒计时]总和"——气绝者倒计时已清除不计；含重复目标自身，结算时一次性取值）；
    其它 dict 取 base（缺省 base_default）。repeat/deck_top_pick 共用。"""
    if isinstance(value, dict):
        if value.get("countdown_sum"):
            return sum(int(s.countdown) for s in p.shikigami
                       if s.countdown is not None and s.countdown > 0)
        if value.get("ext") is not None:
            return int(value.get("base", 0)) + int(p.ext.get(value["ext"], 0))
        return 1 + p.orb if value.get("orb") else int(value.get("base", base_default))
    return int(value)


@action("repeat")
def repeat(game, ctx, *, targets: list[Ref], count: int | dict,
           steps: list, clear_orb: bool = False, mode: str = "atomic") -> None:
    """重复执行一组子步骤（吸魂灯"你每有 1 点鬼火便重复一次"；targets 忽略）。

    count 为整数或 {"orb": true}（解析见 _orb_count）；{"memo": key} = 当前块
    ctx.memo[key] 的实际计数（缺省 0）；{"removal_count": "self"} = 来源式神
    本局实际移除次数；{"field_intensity": "self"} = 触发来源幻境
    当前耐久（星陨"重复耐久次"——幻境能力块专用，开始时一次性取值）；
    {"event_base_power": key} = 触发事件 key 所指式神的当前基础力量（落英缤纷类，
    开始时一次性取值）；{"faction_count": {"scope": "any"|"friendly"}} =
    双方/己方未气绝式神的当前派系种数。
    子步骤在同一块上下文（共享 ctx.memo）中逐轮顺序执行。mode="atomic"（默认）表示
    整体重复，整组期间不排水；mode="interleaved" 表示多个独立效果，每轮子步骤组完成后
    排水再进入下一轮。clear_orb=True 时先一次性清空控制者鬼火（2→0 不经过 1）、再执行
    X+1 次子步骤（全卡盘点(1) 裁决："失去所有剩余 X 点鬼火，执行 X+1 次"——次数按
    清空前剩余鬼火取值）。
    """
    from db.schema import Step
    if mode not in ("atomic", "interleaved"):
        raise ValueError(f"未知 repeat 结算模式: {mode}")
    p = game.state.players[ctx.controller]
    if isinstance(count, dict) and count.get("memo") is not None:
        n = int(count.get("base", 0)) + int((ctx.memo or {}).get(count["memo"], 0))
    elif isinstance(count, dict) and count.get("removal_count") == "self":
        if ctx.source is None or ctx.source.shikigami is None:
            raise ValueError("repeat(count={removal_count:self}) 需要来源式神")
        source_id = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami].id
        n = int(game.state.players[ctx.controller].ext.get(
            "removal_counts_game", {}).get(source_id, 0))
    elif isinstance(count, dict) and count.get("event_base_power"):
        # 事件 Ref 所指式神的当前基础力量（落英缤纷/晚樱之意"重复该式神基础力量
        # 的次数"——"该式神"= 触发事件角色，复活/气绝事件的 shikigami payload）
        ref = (ctx.event or {}).get(count["event_base_power"])
        rs = (game.state.players[ref.player].shikigami[ref.shikigami]
              if isinstance(ref, Ref) and ref.shikigami is not None else None)
        n = rs.base_power if rs is not None else 0
    elif isinstance(count, dict) and count.get("field_intensity"):
        if ctx.field is None:
            raise ValueError("repeat(count={field_intensity}) 需要幻境能力来源（ctx.field）")
        n = int(ctx.field.intensity)
    elif isinstance(count, dict) and count.get("faction_count") is not None:
        spec = count["faction_count"] or {}
        n = target_rules.faction_count(game, ctx.controller, spec.get("scope", "friendly"))
    else:
        n = _orb_count(count, p, 0)
    sub = [Step.model_validate(st) for st in steps]
    if clear_orb:
        game._clear_orb(p, ctx.controller)  # 先清火再执行（全卡盘点(1)，吸魂灯）
    if mode == "atomic":
        game._repeat_atomic_depth += 1
    try:
        for _ in range(max(0, n)):
            if game.state.pending_end or game.state.winner is not None:
                return
            for st in sub:
                if game.state.pending_end or game.state.winner is not None:
                    return
                game._run_step(st, ctx)
            if mode == "interleaved":
                game._drain_queue()
    finally:
        if mode == "atomic":
            game._repeat_atomic_depth -= 1


@action("deck_top_pick")
def deck_top_pick(game, ctx, *, targets: list[Ref], count: int = 3,
                  times: int | dict = 1, clear_orb: bool = False) -> None:
    """检视牌库顶 count 张牌，选一张置入手牌，然后洗牌库；重复 times 次（青灯夜谈；
    targets 忽略）。通过 pending_choice 挂起等 choose 指令作答（见 Game._cmd_choose）。

    times 为整数或 {"orb": true}（解析见 _orb_count）。牌库无可检视牌 = 不挂起；
    clear_orb=True 时先一次性清空鬼火、再开始检视挑选（全卡盘点(1) 裁决："失去所有
    剩余 X 点鬼火，执行 X+1 次"——次数按清空前剩余鬼火取值，青灯夜谈；选择后洗牌库，
    至少执行一次故必然洗牌）。
    """
    p = game.state.players[ctx.controller]
    n = _orb_count(times, p, 1)
    if clear_orb:
        game._clear_orb(p, ctx.controller)  # 先清火再检视（全卡盘点(1)，青灯夜谈）
    game._open_deck_top_pick(ctx.controller, int(count), n)


@action("move_deck_top")
def move_deck_top(game, ctx, *, targets: list[Ref], position: str = "bottom",
                  count: int = 1, side: str = "self") -> None:
    """把指定侧牌库顶 N 张依次置底（targets 忽略）。"""
    if position != "bottom":
        raise ValueError(f"未知 move_deck_top 位置: {position}")
    pi = ctx.controller if side == "self" else 1 - ctx.controller
    p = game.state.players[pi]
    for _ in range(min(len(p.deck), max(0, int(count)))):
        card = p.deck[0]
        game.move_card(p, card, "deck")


@action("reveal_deck_top")
def reveal_deck_top(game, ctx, *, targets: list[Ref], side: str = "self",
                    memo: str = "deck_top_level") -> None:
    """展示指定侧牌库顶牌，并把其等级写入块内暂存（targets 忽略）。"""
    pi = ctx.controller if side == "self" else 1 - ctx.controller
    p = game.state.players[pi]
    if ctx.memo is None:
        ctx.memo = {}
    if not p.deck:
        ctx.memo[memo] = 0
        return
    card = p.deck[0]
    cdef = game.db.cards[card.id]
    ctx.memo[memo] = int(cdef.level)
    card.mods["revealed"] = True  # 已公开展示的实例后续移动仍可公开身份
    game._log(f"展示{p.name}牌库顶的【{cdef.name}】")
    game.state.timeline.append({
        "k": "v", "v": "reveal", "p": pi, "u": card.uid,
        "c": card.id, "pub": True})


@action("divine")
def divine(game, ctx, *, targets: list[Ref], count: int = 1,
           side: str = "self") -> None:
    """仅在控制者回合，由来源方检视指定侧牌库顶 N 张并逐张决定置顶/底。"""
    if ctx.controller != game.state.active:
        return
    if side not in ("self", "enemy"):
        raise ValueError(f"未知 divine 目标侧: {side}")
    target_player = ctx.controller if side == "self" else 1 - ctx.controller
    game._open_divine(ctx, target_player, int(count))


@action("consume_orb")
def consume_orb(game, ctx, *, targets: list[Ref], amount: int = 1,
                side: str = "self") -> None:
    """消耗指定方鬼火（下限 0）；side=self/opponent，不视作使用牌。"""
    pi = ctx.controller if side == "self" else 1 - ctx.controller
    p = game.state.players[pi]
    old = p.orb
    p.orb = max(0, p.orb - int(amount))
    if p.orb != old:
        game.emit("on_orb_changed", player=pi, old=old, new=p.orb,
                  reason="consume_orb")


@action("clear_orb")
def clear_orb(game, ctx, *, targets: list[Ref], side: str = "self") -> None:
    """一次性清空一方鬼火（月食类响应"清空敌方的鬼火"；targets 忽略）。

    一次性变化：如 2→0 不经过 1，不触发"鬼火变为 1"类条件（on_orb_changed
    old→new 单事件）。side="self"（默认，控制者）/ "opponent"（对方）。
    """
    pi = ctx.controller if side == "self" else 1 - ctx.controller
    game._clear_orb(game.state.players[pi], pi)


@action("set_health")
def set_health(game, ctx, *, targets: list[Ref], amount: int) -> None:
    """把目标牌手的生命直接设置为 amount（轮回"你的生命变为 10"；非治疗也非伤害，
    不触发治疗/伤害事件）；钳制在 [1, max_health]。"""
    for ref in targets:
        if ref.shikigami is not None:
            continue
        p = game.state.players[ref.player]
        if p.defeated:
            continue
        old = p.health
        p.health = max(1, min(int(amount), p.max_health))
        game._settle(f"【生命设置】{p.name} 生命变为 {p.health}（{old}→{p.health}）")


@action("set_max_health")
def set_max_health(game, ctx, *, targets: list[Ref], amount: int) -> None:
    """设置目标牌手生命上限；当前生命只向下钳制，不治疗。"""
    for ref in targets:
        if ref.shikigami is not None:
            continue
        p = game.state.players[ref.player]
        if p.defeated:
            continue
        old = p.max_health
        p.max_health = max(1, int(amount))
        p.health = min(p.health, p.max_health)
        game._settle(f"【生命上限】{p.name} 生命上限变为 {p.max_health}（{old}→{p.max_health}）")


@action("level_up")
def level_up(game, ctx, *, targets: list[Ref], amount: int = 1,
             overflow_draw: bool = False) -> None:
    """目标式神等级 +amount（百闻一得；不走升级次数、不受升级阶段限制，封顶 3 级）。

    overflow_draw=True：目标已为 3 级时改为控制者抽 1 张牌（"若其等级已为 3 则改为
    抽一张牌"）。0 级未进场/已离场/濒死式神为目标为空操作；气绝与变形不影响升级。
    实际升级后 emit on_upgrade（与指令升级同事件——犬神"犬神升级时"类触发对两来源
    均生效，维护者答复）。"""
    for ref in targets:
        if ref.shikigami is None:
            continue
        s = game.state.players[ref.player].shikigami[ref.shikigami]
        if s.despawned or s.level < 1 or s.dying:
            continue
        if s.level >= 3:
            if overflow_draw:
                game.draw_cards(ctx.controller, 1)
            continue
        s.level = min(3, s.level + int(amount))
        game._log(f"{game.db.shikigami[s.id].name} 升至 {s.level} 级")
        game._register_ability_countdown(ref.player, ref.shikigami, visual=True)  # 能力进场（同升级）
        game.emit("on_upgrade", player=ref.player, shikigami=ref.shikigami,
                  level=s.level, target=ref)


@action("revive")
def revive(game, ctx, *, targets: list[Ref], memo: str | None = None) -> None:
    """复活目标式神（不灭之火"返回场上"前若气绝先复活；走 Game._revive 复活流程：
    生命回满、重注册倒计时能力、emit on_shikigami_revived，source=效果来源、
    reason="effect"——桃花妖"由桃花妖复活时"类触发以 source_shikigami 匹配）。
    memo 给出时，在复活前把气绝倒计时写入 ctx.memo（未气绝为 0）。
    未气绝/已离场为空操作。"""
    for ref in targets:
        if ref.shikigami is None:
            continue
        p = game.state.players[ref.player]
        s = p.shikigami[ref.shikigami]
        if memo is not None and ctx.memo is not None:
            ctx.memo[memo] = s.revive_countdown if s.defeated and not s.despawned else 0
        if not s.defeated or s.despawned:
            continue
        game._revive(p, ref.player, ref.shikigami, source=ctx.source, reason="effect")


@action("reconcile_defeated_snapshot")
def reconcile_defeated_snapshot(game, ctx, *, targets: list[Ref],
                                destroy_side: str = "any", revive_side: str = "any") -> None:
    """按上一半回合开始快照消灭/复活；side 可为 any/friendly/enemy，0 级未出战除外。"""
    if destroy_side not in ("any", "friendly", "enemy") \
            or revive_side not in ("any", "friendly", "enemy"):
        raise ValueError("reconcile_defeated_snapshot 的 side 须为 any/friendly/enemy")

    def enabled(side: str, player: int) -> bool:
        return (side == "any" or (side == "friendly" and player == ctx.controller)
                or (side == "enemy" and player != ctx.controller))

    snapshot = game.state.players[ctx.controller].ext.get("prev_turn_start_defeated") or {}
    for pi, p in enumerate(game.state.players):
        for si, s in enumerate(p.shikigami):
            if s.level < 1 or s.despawned or f"{pi}:{si}" not in snapshot:
                continue
            ref = Ref(player=pi, shikigami=si)
            if snapshot[f"{pi}:{si}"]:
                if enabled(destroy_side, pi) and s.in_play and not s.dying:
                    s.health = 0
                    game.check_defeated(ref, source=ctx.source, reason="消灭")
            elif enabled(revive_side, pi) and s.defeated:
                game._revive(p, pi, si, source=ctx.source, reason="effect")


@action("reattach_form")
def reattach_form(game, ctx, *, targets: list[Ref]) -> None:
    """把触发事件（on_form_destroyed）中被消灭的形态卡实例从控制者墓地找回并重新
    结附给来源式神（不灭之火"返回场上"；维护者答复：同一实例，不生成新牌；targets 忽略）。

    实例不在墓地（被其它效果移走）、来源式神已离场或气绝（配合 revive 使用）时为空操作。
    """
    if ctx.source is None or ctx.source.shikigami is None:
        raise ValueError("reattach_form 需要来源式神")
    ev = ctx.event or {}
    uid = ev.get("uid")
    pi, si = ctx.source.player, ctx.source.shikigami
    p = game.state.players[pi]
    s = p.shikigami[si]
    if not s.in_play:
        return
    card = next((c for c in p.graveyard if c.uid == uid), None)
    if card is None:
        return
    game._remove_from_zone(p, card)
    game._attach_form(p, si, card, game.db.cards[card.id])


# ==================== 运势批次（契约 .tokensave/opmap_luck_batch.md） ====================


@action("stun")
def stun(game, ctx, *, targets: list[Ref], kind: str = "normal",
         until: int | None = None, lasting: bool = False,
         until_event: str | list[str] | None = None,
         watch_keys: dict | None = None) -> None:
    """眩晕目标角色（契约 §1）：普通眩晕记施加时的控制者回合号（己方回合结束批次
    移除非本回合施加者）；持续眩晕（kind="lasting" 或 lasting=True）按 until 回合号
    或 until_event 事件监听移除。
    until_event（英雄无畏"保持眩晕直到鸦天狗使用牌、攻击或气绝"）：事件名列表，
    任一事件涉及施加时来源式神（watch）即解除——匹配见 engine._release_lasting_stuns
    （在 emit 点检查；被眩晕者自身气绝走现有气绝清理）。
    watch_keys={事件名: [payload 键]}（英雄无畏全卡盘点：解除只看来源式神作为事件
    主体——用牌者/攻击者/气绝者）：限定各事件参与匹配的 payload 键，缺省事件沿用
    默认全键匹配（attacker/victim/target/shikigami/source）。如
    on_before_battle_prep 只匹配 attacker 键——来源被攻击（victim）不解除。
    牌手眩晕条目挂 PlayerState.ext["stuns"]（同构）；眩晕牌手不能使己方式神出击。
    每次实际施加后按即时时机 emit on_stun（雪女"当你眩晕敌方式神时"类监听）。"""
    if lasting:
        kind = "lasting"
    watch: list[int] | None = None
    watch_id: int | None = None
    if until_event is not None:
        if ctx.source is None or ctx.source.shikigami is None:
            raise ValueError("stun(until_event=...) 需要来源式神（解除监听以其为基准）")
        src = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami]
        watch = [ctx.source.player, ctx.source.shikigami]
        watch_id = src.id
    events = ([until_event] if isinstance(until_event, str) else list(until_event or [])) or None
    for ref in targets:
        p = game.state.players[ref.player]
        if ref.shikigami is None:
            stuns = p.ext.setdefault("stuns", [])
            name = p.name
        else:
            s = p.shikigami[ref.shikigami]
            if not s.in_play:
                continue
            stuns = s.stuns
            name = game.db.shikigami[s.id].name
        if kind == "lasting":
            entry: dict = {"kind": "lasting", "until": until}
            if events is not None:
                entry["until_event"] = events
                entry["watch"] = watch
                entry["watch_id"] = watch_id
                if watch_keys:
                    entry["watch_keys"] = dict(watch_keys)
                # 施加当时的事件序号与施加牌 uid：施加牌自身的 on_card_played（使用后1
                # 在效果结算后发出）不把刚施加的眩晕解除——"直到来源用牌"指其后的使用
                entry["apply_seq"] = game.state.emit_seq
                if ctx.card is not None:
                    entry["apply_uid"] = ctx.card.uid
            stuns.append(entry)
        else:
            stuns.append({"kind": "normal", "turn": p.turn_count})
        game._log(f"{name} 被眩晕")
        # "本局游戏每有一个敌方角色被[眩晕]"计数（雪融之时[增强]）：按受害者视角
        # 记到其对方的 PlayerState.ext["enemy_stunned_game"]（不分眩晕来源；
        # stat_aura kind=ext_power 读取时求值），先于 on_stun 事件记账
        op = game.state.players[1 - ref.player]
        op.ext["enemy_stunned_game"] = op.ext.get("enemy_stunned_game", 0) + 1
        game.emit("on_stun", victim=ref, source=ctx.source)


@action("switch_shikigami")
def switch_shikigami(game, ctx, *, targets: list[Ref], into: int,
                     reason: str, energy_cost: int = 2) -> None:
    """鬼使黑/白双向切换；能量气绝切换仍记一次气绝与击杀。"""
    for ref in targets:
        if ref.shikigami is None:
            continue
        p = game.state.players[ref.player]
        s = p.shikigami[ref.shikigami]
        if reason == "energy_defeat":
            if s.defeated or s.health > 0 or not game._can_pay_energy(
                    p, ref.shikigami, int(energy_cost)):
                continue
            event = dict(ctx.event or {})
            game._spend_energy(p, ref.shikigami, int(energy_cost))
            game._record_battle_defeat(ref)
            game._switch_shikigami(p, ref.player, ref.shikigami, int(into), reason)
            source = event.get("source", ctx.source)
            game._account_kill(source, ref, s)
            game.emit(
                "on_shikigami_defeated", victim=ref, source=source,
                reason=event.get("reason"), in_combat=p.combat_index == ref.shikigami,
                summon=False, victim_invocations=[e["name"] for e in s.invocations],
                battle=game._battle_stack[-1] if game._battle_stack else None)
            continue
        if s.defeated or s.despawned or s.level < 1:
            continue
        game._switch_shikigami(p, ref.player, ref.shikigami, int(into), reason)


@action("transform")
def transform(game, ctx, *, targets: list[Ref], into: int) -> None:
    """把目标式神变为变形物 into（契约 §2；into 须为 kind=transform 的式神定义）。
    未在场/濒死者为空操作。变形物进场派系 = 变形效果来源式神的永久派系（无来源回退
    into def faction）。觉醒·番茄类"式神替换"不走本 op，见 replace。"""
    for ref in targets:
        if ref.shikigami is None:
            continue
        s = game.state.players[ref.player].shikigami[ref.shikigami]
        if not s.in_play or s.dying:
            continue
        game._transform_shikigami(game.state.players[ref.player], ref.shikigami,
                                  int(into), source=ctx.source)


@action("replace")
def replace(game, ctx, *, targets: list[Ref], into: int) -> None:
    """式神替换（觉醒·番茄；非变形）：目标座次式神 A 被替换物 B 实体取代（into 须为
    kind=replace 的式神定义——构筑排除沿用衍生物通道）。未在场/濒死者为空操作。

    与变形的区别：无快照/不还原（不设 transform_origin，气绝前2 还原路径天然跳过，
    B 气绝复活仍为 B）；无"不能使用原式神卡牌"限制（ext["replace_owner"] 记原式神
    id，出牌/响应校验放行原式神全部卡牌）；继承 A 的当前等级；派系 = B def 自身
    faction。觉醒流程的 awaken_power/health 增益排在觉醒后结算，落到同座次替换物上。
    """
    for ref in targets:
        if ref.shikigami is None:
            continue
        s = game.state.players[ref.player].shikigami[ref.shikigami]
        if not s.in_play or s.dying:
            continue
        game._replace_shikigami(game.state.players[ref.player], ref.shikigami, int(into))


@action("untransform")
def untransform(game, ctx, *, targets: list[Ref]) -> None:
    """解除目标变形物的变形（纸人/小纸人能力：己方回合结束变回原式神）。"""
    for ref in targets:
        if ref.shikigami is None:
            continue
        game._untransform(ref.player, ref.shikigami)


@action("to_coffin")
def to_coffin(game, ctx, *, targets: list[Ref], into: int,
              keep_combat: bool = False) -> None:
    """把目标（已气绝、未离场的非召唤物）式神替换为棺材占位实体（04 沧海刀鸣：
    死而复生"将所有己方气绝的式神替换为'棺材'" / 棺封"消灭一个式神。若该式神
    不是召唤物，将其替换为'棺材'"——消灭步之后对本 op 取同一目标）。

    into = 棺材实体数据 id（须 kind=transform 的占位实体定义）。语义 = 占位 +
    普通复活（非快照还原），实现见 engine._to_coffin；目标未气绝/已离场/召唤物
    /0 级/不能复活者为空操作（召唤物被消灭后已离场，天然跳过）。
    keep_combat=True：原式神气绝时在战斗区（ext["defeated_in_combat"] 记账，
    消费即取）则棺材进其战斗区（棺封对战斗区敌方式神）；缺省落准备区。
    """
    for ref in targets:
        if ref.shikigami is None:
            continue
        p = game.state.players[ref.player]
        s = p.shikigami[ref.shikigami]
        if not s.defeated or s.despawned or s.level < 1 or s.kind == "summon" \
                or not game._can_revive(s):
            continue
        if s.coffin_origin is not None:
            continue  # 已是棺材（保险）
        game._to_coffin(p, ref.player, ref.shikigami, int(into),
                        keep_combat=keep_combat)


@action("coffin_revive")
def coffin_revive(game, ctx, *, targets: list[Ref]) -> None:
    """棺材倒计时归零（棺材实体倒计时能力块的唯一 step）：移除棺材，原式神按
    正常复活进场（基础身材满血、非快照——快照为气绝结算完成后状态，即正常
    复活 baseline）；原式神属跳跳家族（棺材 def 扩展字段 coffin_assault 的
    id 列表：跳跳哥哥/跳跳妹妹/跳跳弟弟）则立刻发动攻击。20210330 起
    coffin_assault_immunity=True 改为本次战斗免疫战斗伤害，旧版仍获得[不屈]；
    分别走 next_battle_immunities/next_battle_keywords 挂账通道。

    目标不是棺材（无 coffin_origin）为空操作。复活走 _revive 完整流程
    （回满生命/能力重新进场/on_shikigami_revived reason="棺材"）。
    """
    for ref in targets:
        if ref.shikigami is None:
            continue
        p = game.state.players[ref.player]
        i = ref.shikigami
        s = p.shikigami[i]
        if s.coffin_origin is None:
            continue
        d = game.db.shikigami[s.id]
        original = ShikigamiState.model_validate(s.coffin_origin)
        # 再进场：entry_order 排本队最后（同变形/替换进场口径）
        original.entry_order = max(x.entry_order for x in p.shikigami) + 1
        p.shikigami[i] = original  # 移除棺材（不占坑位、不进离场流程）
        game._log(f"{d.name} 的倒计时归零：{game.db.shikigami[original.id].name} 复活")
        game._settle(f"【复活】{d.name} 移除，"
                     f"{game.db.shikigami[original.id].name} 复活")
        game._revive(p, ref.player, i, source=ctx.source, reason="棺材")
        family = getattr(d, "coffin_assault", None) or ()
        if original.id in family and original.in_play:
            if getattr(d, "coffin_assault_immunity", False):
                game._log(f"{game.db.shikigami[original.id].name} 立刻发动攻击"
                          "（本次战斗免疫战斗伤害）")
                original.ext.setdefault("next_battle_immunities", []).append(
                    {"kind": "combat_damage"})
            else:
                game._log(f"{game.db.shikigami[original.id].name} 立刻发动攻击"
                          "（本次战斗获得[不屈]）")
                original.ext.setdefault("next_battle_keywords", []).append(
                    {"keyword": "unyielding"})
            game._resolve_combat(Ref(player=ref.player, shikigami=i), original,
                                 origin="effect")


@action("luck_roll")
def luck_roll(game, ctx, *, targets: list[Ref], x: int, judge: str = "self",
              then: list | None = None, force_x1_if: dict | None = None) -> None:
    """步骤级运势判定（契约 §3.2；targets 忽略）：对判定者做 [运势X]，成功才执行 then 子步骤。

    judge：self（控制者，缺省）/ opponent / both（双方各生成事件，当前回合玩家先——
    并行入队、同步推进，见 Game._run_luck_events）。骰点存入效果上下文变量
    luck_dice（then 及后续步骤可以 amount_ctx: luck_dice 读取，骰子炸弹）。
    force_x1_if：条件满足时阈值视为 1（立直"若有形态必定成功"；骰子照投照计）。
    judge=both 时各判定者以自己的 ctx（controller=判定者）结算 then（判定者各自抽牌类）。
    """
    import dataclasses

    from db.schema import Step
    if judge not in ("self", "opponent", "both"):
        raise ValueError(f"未知 luck_roll 判定者: {judge}")
    judges = {"self": [ctx.controller], "opponent": [1 - ctx.controller],
              "both": [game.state.active, 1 - game.state.active]}[judge]
    x_eff = int(x)
    if force_x1_if is not None and game._match(force_x1_if, {}, ctx.controller,
                                               holder=ctx.source):
        x_eff = 1  # 立直：有形态则阈值视为 1（骰子照投照计）
    steps = [Step.model_validate(st) for st in (then or [])]
    events = []
    for j in judges:
        jctx = ctx if j == ctx.controller else dataclasses.replace(ctx, controller=j)
        jctx.memo = ctx.memo  # 共享块内暂存：luck_dice / last_damage_victims 等
        events.append({"judge": j, "x": x_eff, "source": ctx.source, "card": ctx.card,
                       "ctx": jctx, "then": steps, "on_fail": False,
                       "player_visual": judge == "both"})
    game._run_luck_events(events)


@action("luck_reroll")
def luck_reroll(game, ctx, *, targets: list[Ref]) -> None:
    """重投一次（座敷童子；targets 忽略）：改写判定时（on_luck_judge）事件中运势事件的
    当前骰点；同一判定中每个来源能力至多一次。重投同样吃萌即正义的判定者级必 6 修饰；
    被覆盖的首投不计入骰子历史（只记最终有效骰点，契约 §3.6）。
    """
    ev = (ctx.event or {}).get("luck")
    if not isinstance(ev, dict):
        return
    src = ctx.source
    key = (src.player, src.shikigami) if src is not None and src.shikigami is not None \
        else (ctx.controller, -1)
    used = ev.setdefault("rerolled", [])
    if key in used:
        return  # 同一判定中每个来源能力至多一次
    used.append(key)
    source = ev.get("source")
    visual_shiki = (None if ev.get("player_visual") or source is None
                    else source.shikigami)
    previous_dice = ev["dice"]
    if game.state.players[ev["judge"]].ext.get("dice_force_six"):
        ev["dice"] = 6  # 萌即正义：重投的投掷骰子时机同样必 6
    else:
        ev["dice"] = game.rng.randint(1, 6)
    game._log(f"运势重置（原骰点 {previous_dice}）")
    game.state.timeline.append({
        "k": "v", "v": "luck_reroll", "p": ev["judge"], "s": visual_shiki,
        "dice": ev["dice"], "previous_dice": previous_dice, "g": ev.get("g"),
    })


@action("win_game")
def win_game(game, ctx, *, targets: list[Ref]) -> None:
    """目标牌手获得本局游戏胜利（这把算我赢增强变后；target=self 即控制者胜）。
    走待结束流程（_set_pending_end(loser=对方)；非气绝判负）。"""
    for ref in targets:
        if ref.shikigami is not None:
            continue
        game._log(f"{game.state.players[ref.player].name} 获得本局游戏胜利")
        game._set_pending_end(loser=1 - ref.player)


@action("repeat_random_damage")
def repeat_random_damage(game, ctx, *, targets: list[Ref], amount: int, pool: str,
                         max: int = 10, stop_on_defeat: bool = False) -> None:
    """无羁风弹（targets 忽略）：逐次在 pool 随机 1 名造成 amount 点伤害，插入结算。

    pool="all_other_shikigami"：双方所有未气绝式神中**使用此牌的妖狐自身**（按来源
    座次甄别——维护者修正：敌方妖狐不豁免、可能受伤）以外的目标；每次重新求值
    （已气绝/濒死者不再是合法目标）。妖狐在此牌使用事件中被变形后，变形实体
    id 已非妖狐、回到目标池（全卡盘点(14)）。
    stop_on_defeat=True：任一式神气绝即停——含已结算气绝与延时气绝（濒死/生命≤0
    标记在伤害落地时即置位，气绝事件延后生成的情形同样命中），或有角色（牌手）
    生命≤0；否则满 max 次即停。多次重复是一段连续效果：触发型能力由事件队列在此牌
    结算完后统一排水，不在循环中间插入。
    """
    if pool != "all_other_shikigami":
        raise ValueError(f"未知 repeat_random_damage 目标池: {pool}")
    from core.engine import _DamageEvent, _YAOHU_SHIKIGAMI  # 避免模块顶层循环引用

    src = ctx.source

    def _refs() -> list[Ref]:
        out: list[Ref] = []
        for pi in (0, 1):
            for i, s in enumerate(game.state.players[pi].shikigami):
                if not s.in_play or s.dying:
                    continue
                if (src is not None and src.shikigami is not None
                        and pi == src.player and i == src.shikigami
                        and s.id == _YAOHU_SHIKIGAMI):
                    continue  # 仅豁免使用此牌的妖狐自身（其被变形后回到池中）
                out.append(Ref(player=pi, shikigami=i))
        return out

    def _bad_count() -> int:
        return sum(1 for q in game.state.players for s in q.shikigami
                   if s.defeated or s.dying or s.health <= 0)

    pierce = game._ability_piercing(ctx)
    spell = game._spell_damage(ctx)
    bad0 = _bad_count()
    for _ in range(int(max)):
        refs = _refs()
        if not refs:
            break
        r = game.rng.choice(refs)
        game._run_damage_queue([
            _DamageEvent(source=ctx.source, victim=r, amount=int(amount), kind="effect",
                         piercing=pierce, spell=spell, card=ctx.card)])
        if game.state.pending_end or game.state.winner is not None:
            break
        if any(q.health <= 0 for q in game.state.players):
            break  # 有角色（牌手）生命≤0 即停
        if stop_on_defeat and _bad_count() != bad0:
            break  # 任一式神气绝（含延时气绝：濒死/生命≤0 已置位）即停


@action("reuse_card")
def reuse_card(game, ctx, *, targets: list[Ref], on_defeat: bool = False,
               count: int | dict = 1) -> None:
    """再次使用本牌（转运/叠风斩；targets 忽略）：法术→凭空自动使用管线（同目标，
    牌已在墓地不再移动）；战斗牌→同实例完整使用流程（战力/效果/关键字重新结算，
    自动使用不耗火，on_defeat 复用不再连锁）。照常 emit on_card_played（triggered=auto，可再触发"使用牌时"
    类能力——叠风斩两次触发妖狐能力）。法术分支以实例标记 _reused 防无限自循环
    （再次使用不再触发"再次使用"）。on_defeat=True 是战斗牌流程提取标记：
    攻击者在本次战斗气绝后复用同一实例，不作为普通效果步立即执行。
    count 支持 {"ext": key}，供攻击后按牌手本局计数复制战斗牌。"""
    if ctx.card is None:
        raise ValueError("reuse_card 需要来源卡牌实例")
    cdef = game.db.cards[ctx.card.id]
    p = game.state.players[ctx.controller]
    if cdef.card_type == "combat":
        if ctx.source is None or ctx.source.shikigami is None:
            return
        n = (int(p.ext.get(count["ext"], 0)) if isinstance(count, dict)
             else int(count))
        for _ in range(n):
            if game.state.pending_end or game.state.winner is not None:
                return
            s = p.shikigami[ctx.source.shikigami]
            if not s.in_play and not game._defeated_actionable(s):
                return
            game._log(f"【{cdef.name}】再次发起战斗（不耗鬼火）")
            game._affected_stack.append({"controller": ctx.controller, "refs": []})
            try:
                marker = game._emit_before_card_play(ctx.controller, ctx.card, cdef, "combat",
                                                     play_from="void")
                if marker["nullified"]:
                    game.move_card(p, ctx.card, "graveyard")
                    game._log(f"【{cdef.name}】的使用被无效化")
                    return
                game._resolve_combat_card(p, ctx.source.shikigami, ctx.card, cdef, None,
                                          list(ctx.chosen or []), from_reuse=True)
            finally:
                affected = game._affected_stack.pop()["refs"]
            game._emit_card_played(ctx.controller, ctx.card.uid, cdef, affected,
                                   play_from="void", triggered="auto", chosen=ctx.chosen)
        return
    if ctx.card.mods.get("_reused"):
        return  # 再次使用不再触发"再次使用"（叠风斩恰触发两次）
    ctx.card.mods["_reused"] = True
    game._log(f"【{cdef.name}】再次使用（不耗鬼火）")
    game._affected_stack.append({"controller": ctx.controller, "refs": []})
    try:
        marker = game._emit_before_card_play(ctx.controller, ctx.card, cdef, "spell",
                                             play_from="void")
        if marker["nullified"]:  # 被无效化：跳过效果、不发使用事件
            game.move_card(p, ctx.card, "graveyard")
            game._log(f"【{cdef.name}】的使用被无效化")
            return
        game.move_card(p, ctx.card, "graveyard")
        game._resolve_block(game._played_block(p, cdef, ctx.card, None), ExecContext(
            controller=ctx.controller, source=ctx.source, card=ctx.card,
            chosen=ctx.chosen))
    finally:
        affected = game._affected_stack.pop()["refs"]
    game._emit_card_played(ctx.controller, ctx.card.uid, cdef, affected,
                           play_from="void", triggered="auto", chosen=ctx.chosen)


@action("echo_event_card")
def echo_event_card(game, ctx, *, targets: list[Ref]) -> None:
    """复制使用事件中的法术牌（记仇；targets 忽略）：以监听控制者身份凭空再使用一次。

    读事件 payload 的 uid 定位被使用的卡牌（须为法术牌）；不耗鬼火、不做等级/目标
    合法性检查（[条件] 使用前提同免——"复仇"复制不看合法性）。目标强制为该法术
    施法者自己的式神（事件 player 方数据 id 所指在场式神；中立牌/施法者不在场/
    卡牌无 choose 目标则无目标使用——自动使用而没有效果）。凭空生成、用后进墓地、
    play_from=void、triggered=auto，照常 emit on_card_played（会触发"使用法术牌时"
    类能力，控制者为监听方）。一次性监听由 delay_grant(uses=1) 表达，本 op 只负责
    复制使用本身。
    """
    event = ctx.event or {}
    uid = event.get("uid")
    src_inst = game._card_by_uid(uid) if uid is not None else None
    if src_inst is None:
        return
    cdef = game.db.cards[src_inst.id]
    if cdef.card_type != "spell":
        return
    caster: Ref | None = None
    ep, esid = event.get("player"), event.get("shikigami")
    if ep is not None and esid is not None:
        cp = game.state.players[ep]
        ci = next((i for i, s in enumerate(cp.shikigami) if s.id == esid), None)
        if ci is not None and cp.shikigami[ci].in_play:
            caster = Ref(player=ep, shikigami=ci)
    from core.model import CardInstance
    p = game.state.players[ctx.controller]
    inst = CardInstance(uid=game.state.next_uid, id=cdef.id,
                                  appearance_source=src_inst.appearance_source or src_inst.id)  # 凭空生成，不进任何区域
    game.state.next_uid += 1
    cdef = game._materialize(p, inst, cdef)  # 生成点统一快照
    chosen = [caster] if (caster is not None and cdef.target.kind == "choose") else []
    game._log(f"凭空复制使用了【{cdef.name}】（目标为其施法者）")
    game._affected_stack.append({"controller": ctx.controller, "refs": []})
    try:
        marker = game._emit_before_card_play(ctx.controller, inst, cdef, "spell",
                                             play_from="void")
        if marker["nullified"]:  # 被无效化：跳过效果、入墓地、不发使用事件
            game._log(f"【{cdef.name}】的使用被无效化")
            game.move_card(p, inst, "graveyard")
            return
        game._resolve_block(game._played_block(p, cdef, inst, None), ExecContext(
            controller=ctx.controller, source=ctx.source, card=inst, chosen=chosen))
    finally:
        affected = game._affected_stack.pop()["refs"]
    game.move_card(p, inst, "graveyard")  # 凭空生成的复制牌用后进入墓地
    game._emit_card_played(ctx.controller, inst.uid, cdef, affected,
                           play_from="void", triggered="auto", chosen=chosen)


@action("bounce_self")
def bounce_self(game, ctx, *, targets: list[Ref]) -> None:
    """本牌移回手牌（蛇行击 2019 条件回手；targets 忽略）：牌在墓地时移回控制者
    手牌——与 rebound 关键字同路径（move_card 入手统一处理：超手牌上限按爆牌
    通用规则转墓地）。条件化回手以 Step 级 condition 表达（如 chosen_has_fragile；
    破甲受伤即消耗，读破甲的条件步须排在伤害步之前）。"""
    if ctx.card is None:
        raise ValueError("bounce_self 需要来源卡牌实例")
    p = game.state.players[ctx.controller]
    if ctx.card in p.graveyard:
        game.move_card(p, ctx.card, "hand")
        game._log(f"【{game.db.cards[ctx.card.id].name}】移回手牌")


@action("cost_delta_player")
def cost_delta_player(game, ctx, *, targets: list[Ref], amount: int,
                      scope: str = "next_turn", side: str | None = None,
                      card_flag: str | None = None) -> None:
    """目标牌手的手牌费用修正（幸运兔兔"敌方下回合从手牌使用的卡牌鬼火+1"；targets 解析
    目标牌手）。登记于 PlayerState.ext["cost_mods"]（回合号过期，仿 immunities）；
    _effective_cost 读取——[不消耗鬼火]与回合内首张[瞬发]已在费用求值中归零，不受影响；
    非手牌使用（自动使用等）不走 _effective_cost，不受影响。

    side="opponent"：targets 忽略，直接登记到敌对方牌手（"已展示"机制）。
    card_flag（如 "revealed"）：仅命中带对应实例标志（mods）的手牌——
    "敌方使用已展示的手牌额外耗火"（与瞬发/不消耗鬼火交互 = 全免，沿跳跳妹妹定案通道）。
    scope="form"：绑定来源形态、不按回合号过期、形态离场移除（需来源式神——
    心灵迷宫"敌方使用已展示的手牌时需额外消耗一点鬼火"形态结附期间持续）。
    """
    if scope not in ("next_turn", "form"):
        raise ValueError(f"未知 cost_delta_player 作用域: {scope}")
    refs = ([Ref(player=1 - ctx.controller)] if side == "opponent"
            else list(targets))
    for ref in refs:
        if ref.shikigami is not None:
            continue
        pl = game.state.players[ref.player]
        entry: dict = {"amount": int(amount), "scope": scope}
        if scope == "next_turn":
            entry["turn"] = game.state.turn + (2 if ref.player == game.state.active else 1)
        else:
            if ctx.source is None or ctx.source.shikigami is None:
                raise ValueError("cost_delta_player(scope=form) 需要来源式神")
            entry["holder"] = [ctx.source.player, ctx.source.shikigami]  # 形态离场按持有者移除
        if card_flag is not None:
            entry["card_flag"] = card_flag
        pl.ext.setdefault("cost_mods", []).append(entry)
        if scope == "next_turn":
            game._log(f"{pl.name} 的下个回合手牌鬼火消耗 {int(amount):+d}")
        else:
            game._log(f"{pl.name} 的手牌鬼火消耗 {int(amount):+d}（形态结附期间）")


@action("countdown_power_boost")
def countdown_power_boost(game, ctx, *, targets: list[Ref], countdown: int = -1,
                          power: int = 1, perm: bool = False) -> None:
    """山兔能力原子语义（契约 §0 要点 15）："倒计时-1 并 +1 力量"为同段效果——

    - 气绝者：只减气绝复活倒计时（被本次 -1 归零复活者不追加力量）；
    - 存活者（含无倒计时能力的）：倒计时 -1（归零走 _countdown_zero 流程）并 +1 力量
      （perm=False 默认临时，气绝清除——"获得力量"无"永久"修饰的惯例；perm=True 为
      永久修正，复活保留）。
    """
    for ref in targets:
        if ref.shikigami is None:
            continue
        p = game.state.players[ref.player]
        s = p.shikigami[ref.shikigami]
        if s.despawned or s.level < 1:
            continue
        name = game.db.shikigami[s.id].name
        if s.defeated:
            s.revive_countdown += int(countdown)
            game._visual_countdown(ref, revive_pending=s.revive_countdown <= 0)
            game._log(f"{name} 的气绝倒计时 {int(countdown):+d}（余 {s.revive_countdown}）")
            if s.revive_countdown <= 0:
                game._revive(p, ref.player, ref.shikigami)  # 被本次归零复活者不追加力量
            continue
        if s.countdown is not None and s.countdown > 0 and s.countdown_block is not None:
            s.countdown += int(countdown)
            game._visual_countdown(ref)
            if s.countdown <= 0:
                game._countdown_zero(ref.player, ref.shikigami)
        if power:
            if perm:
                s.perm_power += int(power)
            else:
                s.temp_power += int(power)
            game._record_max_power(s)
            game._settle(f"【力量】{name} {'永久' if perm else '临时'}力量 "
                         f"{int(power):+d}（现 {s.eff_power}）")
            game._visual_stat(ref)


@action("random_play_form")
def random_play_form(game, ctx, *, targets: list[Ref]) -> None:
    """鸿运当头：目标各随机使用 1 张等级 <= 其当前等级的专属形态牌（凭空自动使用：
    _play_form_card + on_card_played(triggered=auto)）；无可用形态/气绝者跳过。"""
    from core.model import CardInstance
    for ref in targets:
        if ref.shikigami is None:
            continue
        p = game.state.players[ref.player]
        s = p.shikigami[ref.shikigami]
        if not s.in_play:
            continue  # 无可用形态/气绝者跳过
        pool = [c.id for c in game.db.cards.values()
                if not c.token and c.card_type == "form" and c.shikigami == s.id
                and c.level <= s.level]
        if not pool:
            continue
        cdef = game.db.cards[game.rng.choice(pool)]
        if not game._play_condition_met(p, cdef):
            continue  # [条件] 使用前提：自动使用同检
        inst = CardInstance(
            uid=game.state.next_uid, id=cdef.id,
            appearance_source=game._appearance_source_id(ctx))  # 凭空生成，不进入任何区域
        game.state.next_uid += 1
        cdef = game._materialize(p, inst, cdef)  # 生成点统一快照
        game._log(f"{game.db.shikigami[s.id].name} 随机使用了【{cdef.name}】")
        game._play_form_card(p, ref.shikigami, inst, cdef, ref.player, [])
        game._emit_card_played(ref.player, inst.uid, cdef,
                               play_from="void", triggered="auto")


@action("set_dice_modifier")
def set_dice_modifier(game, ctx, *, targets: list[Ref], mode: str,
                      value: bool | int = True) -> None:
    """骰子修饰（契约 §3.5；targets 忽略）：

    - mode="six"（萌即正义）：判定者级光环必 6，写控制者牌手 ext["dice_force_six"]
      （形态进场 on / 离场 off 由数据侧挂接）；
    - mode="six_once"：来源级一次性修饰——写来源式神 ext["dice_force_six_once"]，
      下次以其为来源的判定首投必 6 并消耗。
    - mode="add_turn"：判定者级本回合最终骰点 +value，可叠加；重投后统一修正并封顶 6。
    """
    if mode == "six":
        pl = game.state.players[ctx.controller]
        pl.ext["dice_force_six"] = bool(value)
        if value and ctx.source is not None and ctx.source.shikigami is not None:
            # 记持有者座次（萌即正义形态）：该形态离场时随离场通道一并解除
            pl.ext["dice_force_six_holder"] = [ctx.source.player, ctx.source.shikigami]
        elif not value:
            pl.ext.pop("dice_force_six_holder", None)
        game._log(f"{game.state.players[ctx.controller].name} 的骰子必 6 修饰"
                  f"{'生效' if value else '解除'}")
    elif mode == "six_once":
        if ctx.source is None or ctx.source.shikigami is None:
            raise ValueError("set_dice_modifier(mode=six_once) 需要来源式神")
        s = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami]
        s.ext["dice_force_six_once"] = True
        game._log(f"{game.db.shikigami[s.id].name} 的下次运势判定首投必 6")
    elif mode == "add_turn":
        pl = game.state.players[ctx.controller]
        pl.ext["dice_bonus_turn"] = int(pl.ext.get("dice_bonus_turn", 0)) + int(value)
        game._log(f"{pl.name} 本回合骰点修正 {int(value):+d}")
    else:
        raise ValueError(f"未知 set_dice_modifier 模式: {mode}")


@action("discard_random")
def discard_random(game, ctx, *, targets: list[Ref], count: int | dict = 1) -> None:
    """随机弃目标牌手 count 张手牌；count 可用 {"hand_count_half": "controller"} 向下取整。"""
    players = [game.state.players[r.player] for r in targets if r.shikigami is None]
    if not players:
        players = [game.state.players[ctx.controller]]
    for p in players:
        n = (len(p.hand) // 2 if isinstance(count, dict)
             and count.get("hand_count_half") == "controller" else int(count))
        n = min(n, len(p.hand))
        for c in game.rng.sample(p.hand, n):
            game._log(f"{p.name} 随机弃掉了【{game.db.cards[c.id].name}】")
            game.move_card(p, c, "graveyard", reason="effect")


# ==================== 不夜之火批次（能量/[爆能]/[移动]/鼓舞扩展） ====================


class AbortBlock(Exception):
    """中止当前效果块剩余步骤（spend_energy gate=True 支付失败时抛出；
    engine._run_block_steps 捕获后正常收尾，不向外传播）。"""


@action("gain_energy")
def gain_energy(game, ctx, *, targets: list[Ref], amount: int = 1,
                emit_event: bool = True) -> None:
    """目标式神获得能量（经 engine._gain_energy 统一入口，上限 10；烟雾升腾/
    冬日暖阳/沐浴阳光/小鹿男复活等）。emit_event=False：追加的额外获得不再发出
    on_energy_gained（烟烟罗类"获得能量时"触发器自身的追加获得，防递归循环）。"""
    for ref in targets:
        if ref.shikigami is None:
            continue
        game._gain_energy(game.state.players[ref.player], ref.shikigami,
                          int(amount), emit_event=emit_event)


@action("spend_energy")
def spend_energy(game, ctx, *, targets: list[Ref], amount: int = 1,
                 gate: bool = False) -> None:
    """来源式神消耗能量（经 engine._spend_energy 统一入口：觉醒·日和坊免单与
    日和坊生命代偿同通道；祈晴/滋养/晴雨/自强之愿/同生共死"消耗X能量，…"）。

    支付为全有或全无（不足则一点不扣）。gate=True：支付失败时中止本效果块
    剩余步骤（"消耗4能量，抽一张牌"类——付不起则后续效果不发生）。"""
    if ctx.source is None or ctx.source.shikigami is None:
        raise ValueError("spend_energy 需要来源式神")
    p = game.state.players[ctx.source.player]
    if game._spend_energy(p, ctx.source.shikigami, int(amount)):
        return
    name = game.db.shikigami[p.shikigami[ctx.source.shikigami].id].name
    game._log(f"{name} 能量不足，无法支付 {int(amount)} 点能量")
    if gate:
        raise AbortBlock()


@action("move")
def move(game, ctx, *, targets: list[Ref], force: bool = False,
         into_combat: bool = False) -> None:
    """[移动]：目标式神战斗区↔准备区移动（追风/鸦羽疾走；targets 默认来源式神）。

    在准备区 → 进战斗区（复用 engine._enter_combat；移入会替换被尘缚之阵锁定的
    战斗区式神时该效果无效，与 enter_combat 同校验）；在战斗区 → 回准备区
    （复用 engine._retreat，召唤物退回即离场）。气绝/已离场者不能移动；
    眩晕不影响被移动。进/出战斗区各计一次 [移动]（engine 记账 ext["move_count_turn"]，
    气绝离场与召唤物进场不计）。
    force=True（羽迹"将敌方式神移入战斗区"）：允许移动敌方式神（仅拉入战斗区方向
    有意义）；非强制时敌方式神目标静默跳过。
    into_combat=True（羽迹"若目标不在战斗区则将其移入战斗区"单向语义，全卡盘点）：
    目标已在战斗区则无操作（不做 toggle 移出），仅在准备区才移入。"""
    for ref in targets:
        if ref.shikigami is None:
            continue
        if ref.player != ctx.controller and not force:
            continue  # 非强制只能移动己方式神
        p = game.state.players[ref.player]
        s = p.shikigami[ref.shikigami]
        if s.defeated or s.despawned:
            continue  # 气绝/离场不能移动
        if p.combat_index == ref.shikigami:
            if into_combat:
                continue  # 已在战斗区：无操作
            game._retreat(p, ref.shikigami)  # 在战斗区 → 回准备区
            continue
        if not s.in_play:
            continue
        if p.combat_index is not None and game._combat_zone_locked(ref.player):
            game._log(f"{p.name} 的移动效果被尘缚之阵无效化")
            continue
        game._enter_combat(p, ref.shikigami)


def _add_boost_flag(game, ctx, kind: str, scope: str | None,
                    extra: dict | None = None) -> None:
    """登记玩家级出击加成旗标（PlayerState.ext["boost_flags"]，鼓舞扩展三 op 共用）。

    scope="form"：绑定来源式神当前形态，形态离场时经 engine._destroy_form 移除
    （不夜之舞/离殇之舞）；缺省永久（觉醒·不知火，觉醒后常驻、跨气绝保留）。"""
    entry: dict = {"kind": kind, **(extra or {})}
    if scope == "form":
        if ctx.source is None or ctx.source.shikigami is None:
            raise ValueError(f"{kind}(scope=form) 需要来源式神")
        entry["holder"] = [ctx.source.player, ctx.source.shikigami]
    p = game.state.players[ctx.controller]
    p.ext.setdefault("boost_flags", []).append(entry)


@action("boost_on_combat_card")
def boost_on_combat_card(game, ctx, *, targets: list[Ref],
                         scope: str | None = None) -> None:
    """玩家级旗标（不夜之舞；targets 忽略）：该玩家的出击加成在使用战斗牌发起的
    攻击结算点也调用 engine._consume_assault_boosts（同样获得并消耗出击加成）。
    scope="form"：绑定来源形态，离场清除。"""
    _add_boost_flag(game, ctx, "combat_card", scope)
    game._log(f"{game.state.players[ctx.controller].name} 的出击加成在使用战斗牌时也会生效")


@action("boost_no_consume")
def boost_no_consume(game, ctx, *, targets: list[Ref],
                     scope: str | None = None) -> None:
    """玩家级旗标（离殇之舞；targets 忽略）：该玩家的出击加成不因出击/战斗牌攻击
    而消耗（每次攻击照常获得，加成不清空）。scope="form"：绑定来源形态，离场清除。"""
    _add_boost_flag(game, ctx, "no_consume", scope)
    game._log(f"{game.state.players[ctx.controller].name} 的出击加成不会因出击而消耗")


@action("inspire_bonus")
def inspire_bonus(game, ctx, *, targets: list[Ref], power: int = 0, shield: int = 0,
                  scope: str | None = None) -> None:
    """玩家级旗标（觉醒·不知火；targets 忽略）：该玩家的[鼓舞]（basic_boost）数值
    额外 +power/+shield（可叠加；basic_boost 读取时求值）。scope="form"：绑定来源
    形态，离场清除；缺省永久（觉醒常驻）。"""
    _add_boost_flag(game, ctx, "inspire_bonus", scope,
                    {"power": int(power), "shield": int(shield)})
    game._log(f"{game.state.players[ctx.controller].name} 的鼓舞额外 "
              f"+{int(power)}力量/+{int(shield)}护甲")


@action("reset_assaults")
def reset_assaults(game, ctx, *, targets: list[Ref]) -> None:
    """重置控制者出击次数（真意之歌；targets 忽略）：assaults_left 恢复为每回合
    默认值 1；变化时 emit on_assaults_changed（与回合开始重置同事件）。"""
    p = game.state.players[ctx.controller]
    old = p.assaults_left
    p.assaults_left = 1
    if p.assaults_left != old:
        game.emit("on_assaults_changed", player=ctx.controller, old=old,
                  new=p.assaults_left, reason="reset_assaults")


@action("clear_boosts")
def clear_boosts(game, ctx, *, targets: list[Ref]) -> None:
    """清除目标牌手的全部出击加成（日出有曜 B 选项）；无牌手目标时默认控制者。"""
    # 显式选择了目标（日出有曜单目标双效果定案）：目标是式神则空操作、目标是牌手则
    # 对其生效；仅无目标时回退控制者
    if targets and all(r.shikigami is not None for r in targets):
        return
    refs = [r for r in targets if r.shikigami is None] or [Ref(player=ctx.controller)]
    for ref in refs:
        p = game.state.players[ref.player]
        if p.assault_boosts:
            p.assault_boosts.clear()
            game._log(f"{p.name} 的出击加成被清除")


@action("reset_stats")
def reset_stats(game, ctx, *, targets: list[Ref]) -> None:
    """目标式神力量、生命变为基础值（日出有曜 A 选项）：清除非永久力量/生命上限
    增减益（临时修正与攻击后到期挂账、本回合力量通道），清除护甲与破甲，
    然后生命设为变更后上限——直改，不是伤害/治疗事件（不触发任何伤害/治疗时机）。
    半光环类覆写层一并移除（裁决 2(5)：ext["power_zero"]/power_zero_turn
    力量覆写——笨拙/闪烁"力量变为指定值"类；永久增减益不移除）。
    动态身材光环（ext dyn 缓存通道）与灵咒身材增减益（invocations 条目光环层）
    不动：读取时求值，清除临时修正后立即继续生效（维护者定案——灵咒类光环）。"""
    for ref in targets:
        if ref.shikigami is None:
            continue
        s = game.state.players[ref.player].shikigami[ref.shikigami]
        s.temp_power = 0
        s.temp_health = 0
        s.stat_mods[:] = [entry for entry in s.stat_mods if entry.get("perm")]
        s.combat_power = 0
        s.attack_buffs.clear()
        s.ext.pop("turn_power", None)
        s.ext.pop("power_zero", None)       # 半光环覆写层移除（裁决 2(5)）
        s.ext.pop("power_zero_turn", None)
        s.shield = 0
        s.health = s.max_health
        game._settle(f"【重置】{game.db.shikigami[s.id].name} 力量/生命变为基础值"
                     f"（{s.eff_power}/{s.health}），护甲与破甲清除")
        game._visual_stat(ref)


@action("energy_assault")
def energy_assault(game, ctx, *, targets: list[Ref], cost: int = 3) -> None:
    """登记觉醒·镰鼬的出击替代支付（玩家级旗标，targets 忽略）：该玩家鬼火与
    出击次数都为 0 时，旗标持有者可以消耗 cost 点能量出击（engine._cmd_assault
    支付管线分支读取；消耗经 _spend_energy——觉醒·日和坊免单同通道）。"""
    if ctx.source is None or ctx.source.shikigami is None:
        raise ValueError("energy_assault 需要来源式神")
    p = game.state.players[ctx.controller]
    p.ext["energy_assault"] = {
        "holder": [ctx.source.player, ctx.source.shikigami], "cost": int(cost)}
    game._log(f"{p.name} 获得能量出击能力（鬼火与出击次数都为 0 时，"
              f"{game.db.shikigami[p.shikigami[ctx.source.shikigami].id].name}"
              f"可消耗 {int(cost)} 点能量出击）")



@action("form_death_play")
def form_death_play(game, ctx, *, targets: list[Ref], energy: int = 3) -> None:
    """登记觉醒·小鹿男的形态牌气绝使用旗标（玩家级 PlayerState.ext["form_death_play"]，
    targets 忽略）：旗标持有者的形态牌在持有者气绝时可用——使用时消耗 energy 点能量
    （engine._spend_energy 统一入口，觉醒·日和坊免单/日和坊生命代偿同通道），使用效果前
    先复活持有者，再正常结附形态（合法性/支付/复活见 engine._cmd_play_card）。
    觉醒常驻：玩家级旗标，跨气绝保留、不清除。"""
    if ctx.source is None or ctx.source.shikigami is None:
        raise ValueError("form_death_play 需要来源式神")
    p = game.state.players[ctx.controller]
    p.ext["form_death_play"] = {
        "holder": [ctx.source.player, ctx.source.shikigami], "energy": int(energy)}
    game._log(f"{game.db.shikigami[p.shikigami[ctx.source.shikigami].id].name} 的形态牌"
              f"在其气绝时可用（消耗 {int(energy)} 点能量并复活）")



@action("remove_deck")
def remove_deck(game, ctx, *, targets: list[Ref], position: str = "bottom",
                count: int | dict = 1, side: str | None = None,
                memo: str | None = None) -> None:
    """磨牌（孟婆类）：把指定方牌库顶/底的 N 张牌移入 exiled（移除游戏，不进墓地）。

    目标：有选择目标（孟婆汤"选择一个牌手"）时按 targets[0].player；否则按 side
    （"self"/"opponent"，缺省 opponent；天降之物用两次调用各磨一方）。position
    = bottom（牌库底，缺省）/ top（牌库顶——牌库顶为列表头部，draw_cards 同口径）。
    count 支持动态值 {"memo": key}（读块内暂存，同 draw）。memo 指定块内键时，
    每次调用先覆盖为 None，再写入本次实际移除实例的主类型（多张时保留最后一张）。
    """
    if targets:
        sides = [targets[0].player]
    elif side == "self":
        sides = [ctx.controller]
    else:
        sides = [1 - ctx.controller]
    for pi in sides:
        p = game.state.players[pi]
        if memo is not None and ctx.memo is not None:
            ctx.memo[memo] = None
        if isinstance(count, dict):
            n = int((ctx.memo or {}).get(count.get("memo"), 0))
        else:
            n = int(count)
        if position == "top":
            cards = list(p.deck[:n])
        else:
            cards = list(p.deck[-n:]) if n > 0 else []
        for c in cards:
            game.move_card(p, c, "exiled")
            if memo is not None and ctx.memo is not None:
                ctx.memo[memo] = game.db.cards[c.id].card_type
            game._log(f"{p.name} 牌库{'顶' if position == 'top' else '底'}的"
                      f"【{game.db.cards[c.id].name}】被移除")
            game._note_target_removed(ctx.source, ctx.controller, "deck_card", c)


@action("return_to_deck")
def return_to_deck(game, ctx, *, targets: list[Ref], shuffle: bool = False,
                   position: str = "bottom", mods: dict | None = None,
                   from_event: bool = False, from_hand_invocation: str | None = None,
                   count: int = 1) -> None:
    """将来源牌原实例置回其控制者牌库，并累加同名牌的本局修饰。

    from_event=True 改取触发事件的 card（形态离场事件中的原形态实例）。
    from_hand_invocation 只移动 attach_invocation(zone="hand") 在共享 memo 记录的
    本次结附实例，保持原实例一并回库；此路径只累加修饰、不逐张洗牌，最后统一按
    shuffle 处理。
    """
    p = game.state.players[ctx.controller]
    if from_hand_invocation is not None:
        selected = ((ctx.memo or {}).get("hand_invocation_uids", {})
                    .get(from_hand_invocation, []))
        cards = [c for uid in selected[:max(0, int(count))]
                 if (c := next((card for card in p.hand if card.uid == uid), None))
                 is not None]
        for card in cards:
            store = p.card_mods.setdefault(card.id, {})
            for key, amount in (mods or {}).items():
                store[key] = store.get(key, 0) + int(amount)
            game.move_card(p, card, "deck", shuffle=shuffle)
        if shuffle and cards:
            game.shuffle_deck(p)
        return
    card = (ctx.event or {}).get("card") if from_event else ctx.card
    if not isinstance(card, CardInstance):
        raise ValueError("return_to_deck 需要来源卡牌实例")
    store = p.card_mods.setdefault(card.id, {})
    for key, amount in (mods or {}).items():
        store[key] = store.get(key, 0) + int(amount)
    game.move_card(p, card, "deck", shuffle=shuffle)
    if shuffle:
        game.shuffle_deck(p)
    elif position == "top":
        p.deck.insert(0, p.deck.pop())
    elif position != "bottom":
        raise ValueError(f"未知 return_to_deck 位置: {position}")


@action("hand_to_deck")
def hand_to_deck(game, ctx, *, targets: list[Ref], position: str = "top") -> None:
    """由控制者选择一张手牌置于牌顶/底；空手不挂起选择。"""
    if position not in ("top", "bottom"):
        raise ValueError(f"未知 hand_to_deck 位置: {position}")
    p = game.state.players[ctx.controller]
    if not p.hand:
        return
    game.state.pending_choice = {
        "kind": "hand_deck_pick", "player": ctx.controller,
        "options": [c.uid for c in p.hand], "position": position,
    }


@action("destroy_deck_top_owner")
def destroy_deck_top_owner(game, ctx, *, targets: list[Ref], side: str = "enemy") -> None:
    """展示指定侧牌库顶牌，消灭其对应且当前在场未气绝的式神。"""
    pi = ctx.controller if side == "self" else 1 - ctx.controller
    p = game.state.players[pi]
    if not p.deck:
        return
    card = p.deck[0]
    cdef = game.db.cards[card.id]
    game._log(f"展示{p.name}牌库顶的【{cdef.name}】")
    game.state.timeline.append({
        "k": "v", "v": "reveal", "p": pi, "u": card.uid,
        "c": card.id, "pub": True})
    owners = {sid for sid in (cdef.shikigami, cdef.shikigami2) if sid is not None}
    for si, s in enumerate(p.shikigami):
        if s.id in owners and s.in_play and not s.dying:
            s.health = 0
            game.check_defeated(Ref(player=pi, shikigami=si), source=ctx.source, reason="消灭")
            return


@action("override_invocation")
def override_invocation(game, ctx, *, targets: list[Ref], name: str,
                        zero_orb_fast_all: bool | None = None) -> None:
    """合并控制者的灵咒规则覆写；zero_orb_fast_all 扩展 0 火瞬发到己方全部牌。"""
    overrides = game.state.players[ctx.controller].ext.setdefault("inv_override", {})
    entry = overrides.setdefault(name, {})
    if zero_orb_fast_all is not None:
        entry["zero_orb_fast_all"] = bool(zero_orb_fast_all)


@action("purge_copies")
def purge_copies(game, ctx, *, targets: list[Ref], card_id: int | None = None,
                 side: str = "event_player") -> None:
    """移除指定数据 id 同名牌在指定方手牌与牌库中的全部复制（移入 exiled；targets 忽略）。

    奈何桥头"每当牌手使用一张牌时，将其手牌和牌库中的同名牌移除"：card_id 缺省读
    事件 payload 的 card_id（on_card_played 按数据 id 判定同名；刚使用的那张已离手，
    不在移除范围），side="event_player" 取事件中的用牌方。
    side="opponent"：控制者的敌方（忘忧的旋律两级选择确定牌名后调用）。
    在场同名实体（结附的形态等）不受影响——本 op 只扫手牌与牌库两区域。
    """
    cid = int(card_id) if card_id is not None else (ctx.event or {}).get("card_id")
    if cid is None:
        return
    if side == "event_player":
        pi = (ctx.event or {}).get("player")
        if not isinstance(pi, int):
            return
    else:
        pi = 1 - ctx.controller
    p = game.state.players[pi]
    copies = [c for c in p.hand if c.id == cid] + [c for c in p.deck if c.id == cid]
    for c in copies:
        game.move_card(p, c, "exiled")
    if copies:
        game._log(f"{p.name} 的 {len(copies)} 张【{game.db.cards[cid].name}】被移除")


@action("discard_pick")
def discard_pick(game, ctx, *, targets: list[Ref], count: int = 1,
                 card_type: str | None = None) -> None:
    """交互弃牌（意外之喜/余辉；targets 忽略）：开启结算中交互选择
    （pending_choice kind="discard_pick"），由控制者从手牌选 count 张弃置；
    card_type 限定候选主类型（作答/续块见 engine._cmd_choose；无候选时不挂起）。"""
    game._open_discard_pick(ctx.controller, int(count), card_type=card_type)


@action("purge_named_card")
def purge_named_card(game, ctx, *, targets: list[Ref]) -> None:
    """忘忧的旋律（targets 忽略）：选择敌方式神的一张牌名，将其手牌与牌库中
    所有同名牌移除。两级交互选择（pending_choice kind="card_name"：
    stage="shikigami" 选敌方式神 → stage="card" 选该式神可构筑牌池中的一张牌名），
    作答/续块见 engine._cmd_choose。"""
    game._open_card_name_pick(ctx.controller)


@action("strip_shield")
def strip_shield(game, ctx, *, targets: list[Ref], only: str | None = None) -> None:
    """整值移除目标角色（式神或牌手）的护甲或破甲（骚声/妖怪屋的醒转/汇聚共用）。

    shield > 0 清零（按失去护甲走 _change_shield，发 on_shield_changed）；
    shield < 0 清零（按失去破甲）；为 0 跳过。only="shield"/"fragile" 限定方向。
    实际移除量（绝对值合计）写入块内暂存 ctx.memo["stripped_shield"]（供后续
    step 以 {"memo": "stripped_shield"} 动态数值引用）。每个实际移除目标计一次移除。
    """
    if only not in (None, "shield", "fragile"):
        raise ValueError(f"未知 strip_shield 方向: {only}")
    total = 0
    for ref in targets:
        pl = game.state.players[ref.player]
        holder = pl.shikigami[ref.shikigami] if ref.shikigami is not None else pl
        if holder.shield == 0:
            continue
        old = holder.shield
        kind = "shield" if old > 0 else "fragile"
        if only is not None and kind != only:
            continue
        game._change_shield(ref, -abs(old), "strip_shield", kind=kind)
        total += abs(old)
        game._note_target_removed(ctx.source, ctx.controller, "shield", ref)
    if ctx.memo is not None:
        ctx.memo["stripped_shield"] = total


@action("transfer_positive_perm_bonus")
def transfer_positive_perm_bonus(game, ctx, *, targets: list[Ref]) -> None:
    """把其他未气绝式神两项永久修正各自的正数部分转移给来源式神。

    目标负修正原样保留；0/0、自身、气绝或离场目标为空操作。每个实际转移目标
    只记一次移除，不因力量和生命两项均为正而重复计数。
    """
    if ctx.source is None or ctx.source.shikigami is None:
        raise ValueError("transfer_positive_perm_bonus 需要来源式神")
    for ref in targets:
        if ref.shikigami is None or ref == ctx.source:
            continue
        target = game.state.players[ref.player].shikigami[ref.shikigami]
        if not target.in_play:
            continue
        power = max(0, target.perm_power)
        health = max(0, target.perm_health)
        if power == 0 and health == 0:
            continue
        if power:
            buff_power(game, ctx, targets=[ref], amount=-power, perm=True)
            buff_power(game, ctx, targets=[ctx.source], amount=power, perm=True)
        if health:
            buff_health(game, ctx, targets=[ref], amount=-health, perm=True)
            buff_health(game, ctx, targets=[ctx.source], amount=health, perm=True)
        game._note_target_removed(ctx.source, ctx.controller, "perm_bonus", ref)


@action("consolidate_shields")
def consolidate_shields(game, ctx, *, targets: list[Ref]) -> None:
    """汇聚：把场上所有的护甲和破甲都转移到一个式神上（目标为 choose 的单个式神）。

    目标以外双方所有角色（在场式神 + 双方牌手）的护甲/破甲逐一整值清零
    （各走 _change_shield 发 on_shield_changed），合计为正值护甲与负值破甲的
    代数和；合计非 0 则对目标加算（正 = 获得护甲 / 负 = 获得破甲，获得流程
    先抵消目标反向值再盈余——目标自身原值不经移除，维护者定案）。
    """
    if not targets:
        return
    goal = targets[0]
    total = 0
    for pi, pl in enumerate(game.state.players):
        refs = [Ref(player=pi, shikigami=i) for i, s in enumerate(pl.shikigami) if s.in_play]
        refs.append(Ref(player=pi))
        for ref in refs:
            if ref == goal:
                continue
            holder = pl.shikigami[ref.shikigami] if ref.shikigami is not None else pl
            if holder.shield == 0:
                continue
            old = holder.shield
            kind = "shield" if old > 0 else "fragile"
            game._change_shield(ref, -abs(old), "consolidate_shields", kind=kind)
            total += old  # 代数和：正护甲 + 负破甲（shield 为有符号字段）
    if total > 0:
        game._change_shield(goal, total, "consolidate_shields", kind="shield",
                            source=ctx.source)
    elif total < 0:
        game._change_shield(goal, -total, "consolidate_shields", kind="fragile",
                            source=ctx.source)


@action("transform_hand_card")
def transform_hand_card(game, ctx, *, targets: list[Ref], from_id: int,
                        into_id: int) -> None:
    """手牌转化（觉醒·天井下；targets 忽略）：控制者手牌中所有 from_id 实例
    移入 exiled（原牌去向暂定 exiled，待维护者确认），各生成一张 into_id 新实例
    入手，并复制原实例的修饰（shield_boost 等实例增强随牌转移；_mat 装配记账键
    不复制——新实例按自身 id 重新快照持久修饰）。"""
    from core.model import CardInstance
    p = game.state.players[ctx.controller]
    for c in [c for c in p.hand if c.id == int(from_id)]:
        mods = {k: v for k, v in c.mods.items() if k != "_mat"}
        game.move_card(p, c, "exiled")
        inst = CardInstance(uid=game.state.next_uid, id=int(into_id),
                                  appearance_source=c.appearance_source or c.id)
        game.state.next_uid += 1
        game.move_card(p, inst, "hand", reason="generate", public=True)
        game._materialize(p, inst, game.db.cards[inst.id])  # 生成点统一快照
        inst.mods.update(mods)
        game._log(f"{p.name} 的【{game.db.cards[from_id].name}】转化为"
                  f"【{game.db.cards[inst.id].name}】")


@action("remove_exclusive_cards")
def remove_exclusive_cards(game, ctx, *, targets: list[Ref],
                           except_ids: list[int] | None = None) -> None:
    """把目标式神在全部区域中的专属牌移出游戏；except_ids 中的数据 id 保留。"""
    excluded = {int(cid) for cid in (except_ids or [])}
    for ref in targets:
        if ref.shikigami is None:
            continue
        player = game.state.players[ref.player]
        shiki = player.shikigami[ref.shikigami]
        owner = game._card_owner_sid(shiki)
        for zone, cards in list(player.zones.items()):
            if zone == "exiled":
                continue
            for card in list(cards):
                if card.id not in excluded and game._card_belongs_to(game.db.cards[card.id], owner):
                    game.move_card(player, card, "exiled", reason="remove_exclusive")
        form = shiki.form
        if form is not None and form.id not in excluded \
                and game._card_belongs_to(game.db.cards[form.id], owner):
            game.move_card(player, form, "exiled", reason="remove_exclusive")


@action("attach_invocation")
def attach_invocation(game, ctx, *, targets: list[Ref], name: str,
                      uid: int | None = None,
                      grant_keywords: list | None = None,
                      count: int = 1, zone: str | None = None) -> None:
    """结附灵咒（灵咒框架，docs/rules.md「灵咒」；沧海刀鸣预备）。

    - 式神结附：targets 为式神 Ref 列表（逐目标结附）；
    - 卡牌结附：uid 指定牌实例（按 uid 找局内卡牌，targets 忽略）；
      zone="hand" 改为从控制者手牌中随机选至多 count 张未结附同名灵咒的牌，
      选中 uid 按灵咒名写入共享 ctx.memo["hand_invocation_uids"] 供后续回库步骤使用。
    灵咒本体在 db.invocations 注册（InvocationDef）；来源所属牌手 = ctx.controller。
    效果类（power/health）结附期间生效、能力类（abilities）结附期间参与收集、
    结附卡牌的灵咒（draw_trigger）"抽到触发"；唯一性移除与 on_invocation_attached
    事件由 engine.attach_invocation 处理。
    grant_keywords：对该结附条目追加关键字（无尽剑狱"并于结附期间使其持续[眩晕]"——
    stun 走灵咒眩晕条目：不过期、随该灵咒移除解除）。
    count：一次结附动作的条目数（增殖"结附两个"、魔蛊毒爆"结附三个"）；
    觉醒·巫蛊师"结附时数量+1"增幅在 engine 层按来源牌手叠加（仅本 op 的'结附'
    动作触发——存量增减走 inv_count_mod，不吃增幅，裁决13）。"""
    extra = tuple(str(k) for k in (grant_keywords or ()))
    if zone is not None:
        if zone != "hand":
            raise ValueError(f"未知 attach_invocation 区域: {zone}")
        p = game.state.players[ctx.controller]
        pool = [c for c in p.hand
                if not any(e["name"] == name for e in c.invocations)]
        game.rng.shuffle(pool)
        cards = pool[:max(0, int(count))]
        if ctx.memo is not None:
            ctx.memo.setdefault("hand_invocation_uids", {})[name] = [
                card.uid for card in cards]
        for card in cards:
            game.attach_invocation(name, player=ctx.controller, source=ctx.source,
                                   card=card, grant_keywords=extra)
        return
    if uid is not None:
        card = game._card_by_uid(int(uid))
        if card is None:
            raise ValueError(f"attach_invocation: 找不到 uid={uid} 的卡牌实例")
        game.attach_invocation(name, player=ctx.controller, source=ctx.source,
                               card=card, grant_keywords=extra, count=int(count))
        return
    for ref in targets:
        if ref.shikigami is None:
            raise ValueError("attach_invocation 的 targets 须为式神（不支持结附牌手）")
        game.attach_invocation(name, player=ctx.controller, source=ctx.source,
                               target=ref, grant_keywords=extra, count=int(count))


@action("inv_mod")
def inv_mod(game, ctx, *, targets: list[Ref], name: str,
            shikigami: int | None = None, add: int = 0, mult: int = 1) -> None:
    """登记牌手级灵咒数值修饰条目（targets 忽略；大岳丸基础/觉醒能力）。

    写入控制者 ext["inv_mod"]（{"name","shikigami"?,"add","mult"}，engine
    _refresh_invocation_mods 据以重算灵咒条目 mod_power/mod_health 修饰层）并
    立即重算。条目带 holder=来源式神座次、scope="ability"——能力离场（气绝/
    变形/觉醒换绑）经 _clear_ability_card_auras 统一清除并重算；能力进场
    （对局开始/升至 1 级/复活/觉醒后）经 on_ability_enter 块重新登记（数据侧
    写法同萤草形态光环：when=on_ability_enter + condition {target_shikigami: self}）。
    """
    if ctx.source is None or ctx.source.shikigami is None:
        raise ValueError("inv_mod 需要来源式神（能力块登记通道）")
    p = game.state.players[ctx.controller]
    entry: dict = {"name": str(name), "add": int(add), "mult": int(mult),
                   "holder": [ctx.source.player, ctx.source.shikigami],
                   "scope": "ability"}
    if shikigami is not None:
        entry["shikigami"] = int(shikigami)  # 持有者式神数据 id 限定（结附于大岳丸时）
    p.ext.setdefault("inv_mod", []).append(entry)
    game._refresh_invocation_mods(ctx.controller)
    game._log(f"{p.name} 的灵咒修饰生效（【{name}】"
              f"{'×' + str(int(mult)) if int(mult) != 1 else f'{int(add):+d}'}）")


@action("inv_bonus_on_kill")
def inv_bonus_on_kill(game, ctx, *, targets: list[Ref], inv: str,
                      add: int = 1) -> None:
    """登记牌手级"结附灵咒击杀加成"规则（targets 忽略；觉醒·大岳丸"当结附
    '八尺琼曲玉'的己方式神击杀敌方式神时，'八尺琼曲玉'效果+1"）。

    写入控制者 ext["inv_bonus_on_kill"] 条目 {"inv","add"}——使用时赋予牌手、
    可叠加（多次使用各记一条）、不随来源式神气绝失效（牌手宿主 CLEAR_NEVER）。
    触发钩子在 check_defeated 击杀账本段：来源式神结附该灵咒且击杀敌方式神时，
    其身上该灵咒条目 bonus += add 并重算修饰层。"""
    p = game.state.players[ctx.controller]
    p.ext.setdefault("inv_bonus_on_kill", []).append(
        {"inv": str(inv), "add": int(add)})
    game._register_ability_display(p, "inv_bonus_on_kill", ctx, stackable=True)
    game._log(f"{p.name} 获得击杀加成规则（【{inv}】效果 +{int(add)}）")


@action("inv_attach_bonus")
def inv_attach_bonus(game, ctx, *, targets: list[Ref], name: str,
                     add: int = 1) -> None:
    """登记牌手级"结附灵咒数量增幅"规则（targets 忽略；觉醒·巫蛊师"当结附'蛊蚀'
    时，数量额外+1"）。

    写入控制者 ext["inv_attach_bonus"] 条目 {"name","add"}——使用时赋予牌手、
    可叠加、不随来源式神气绝失效（牌手宿主 CLEAR_NEVER，同 inv_bonus_on_kill
    通道）。engine.attach_invocation 按**来源牌手**读取叠加（巫蛊师方的结附
    才+1；裁决13：仅'结附'动作触发——增殖的存量+1 走 inv_count_mod 不吃增幅）。
    """
    p = game.state.players[ctx.controller]
    p.ext.setdefault("inv_attach_bonus", []).append(
        {"name": str(name), "add": int(add)})
    game._log(f"{p.name} 获得结附增幅（【{name}】数量 +{int(add)}）")


@action("inv_count_mod")
def inv_count_mod(game, ctx, *, targets: list[Ref], name: str, add: int = 1) -> None:
    """灵咒存量增减（targets = 式神 Ref 列表；增殖"使所有结附'蛊蚀'敌方式神上的
    '蛊蚀'数量+1"）：直接按条目追加/移除，不是'结附'动作——不发
    on_invocation_attached 事件、不吃 inv_attach_bonus 增幅（裁决13）、不做
    唯一性移除（限 unique=none 的可叠加灵咒）。

    追加的条目来源牌手 = 控制者；新条目的能力同步登记，但不发结附事件。
    变化后重算 inv_mod 修饰层并做致死检查（生命上限 ≤ 0 气绝，裁决12——
    存量变化同样改变上限，检查口径同结附）。
    """
    idef = game.db.invocations.get(str(name))
    if idef is None:
        raise ValueError(f"未定义的灵咒: {name}（db.invocations 注册）")
    if idef.unique not in (None, "none"):
        raise ValueError("inv_count_mod 仅用于可叠加（unique=none）灵咒")
    touched: set[int] = set()
    for ref in targets:
        if ref.shikigami is None:
            continue
        s = game.state.players[ref.player].shikigami[ref.shikigami]
        if not s.in_play:
            continue
        before = sum(1 for e in s.invocations if e["name"] == idef.name)
        if add > 0:
            for _ in range(int(add)):
                invocation = {"name": idef.name, "player": ctx.controller,
                              "source": ctx.source, "uid": game.state.next_uid, "bonus": 0,
                              "power": idef.power, "health": idef.health}
                s.invocations.append(invocation)
                game._register_invocation_triggers(ref, invocation)
                game.state.next_uid += 1
        else:
            mine = [e for e in s.invocations if e["name"] == idef.name]
            for e in mine[:int(-add)]:
                game._remove_invocation(s, e, reason="数量减少", ref=ref, ctx=ctx)
        touched.add(ref.player)
        after = sum(1 for e in s.invocations if e["name"] == idef.name)
        if after != before:
            game._log(f"{game.db.shikigami[s.id].name} 的灵咒【{idef.name}】数量 "
                      f"{after - before:+d}（现有 {after} 个）")
    for pi in touched:
        game._refresh_invocation_mods(pi)
    for ref in targets:
        if ref.shikigami is not None and ref.player in touched:
            game._invocation_lethality(ref)


@action("inv_transfer_on_defeat")
def inv_transfer_on_defeat(game, ctx, *, targets: list[Ref], name: str) -> None:
    """魔蛊毒爆"若本回合该式神气绝，将其上所有'蛊蚀'随机转移到其他敌方式神上"
    （targets = 选择的敌方式神，恰一个）：登记控制者牌手级半回合能力
    ext["inv_transfer_on_defeat"] = {"victim": [pi, si], "inv": 灵咒名}——
    视作赋予目标式神的一次性能力（裁决13）：消耗点 = engine.check_defeated
    气绝事件发出后，由该敌方式神侧触发（来源牌手=气绝者所属方——不吃登记方
    inv_attach_bonus 增幅、严格等量），移除前快照计数（不论来源敌我）一次性
    结附等量于随机合法敌方式神（帷幕可、气绝不可、无合法目标不转移）。
    半回合边界随 EXT_KEYS 登记清除。"""
    ref = next((r for r in targets if r.shikigami is not None), None)
    if ref is None:
        raise ValueError("inv_transfer_on_defeat 需要式神目标")
    p = game.state.players[ctx.controller]
    p.ext["inv_transfer_on_defeat"] = {"victim": [ref.player, ref.shikigami],
                                       "inv": str(name)}
    game._log(f"{p.name} 登记的灵咒【{name}】转移能力生效（本回合）")


@action("cast_ledger")
def cast_ledger(game, ctx, *, targets: list[Ref], ext: str = "talisman_ledger") -> None:
    """按账本首次记录顺序，对目标真实自动使用各主牌默认的法术后代。"""
    ledger = game.state.players[ctx.controller].ext.get(ext) or []
    cast_ctx = ExecContext(controller=ctx.controller, source=ctx.source,
                           chosen=list(targets))
    for cid in list(ledger):
        auto_use(game, cast_ctx, targets=targets, card_id=int(cid),
                 inherit_target=True, origin_id=int(cid))


@action("redirect_to_invocation")
def redirect_to_invocation(game, ctx, *, targets: list[Ref], name: str) -> None:
    """伤害改为结附等量灵咒（缚蝶蛊狱"所有式神受到的伤害都改为结附等量的'蛊蚀'"；
    targets 忽略）：挂伤害事件"护甲计算后"批次（on_after_shield，insert，
    优先级 1——"伤害改为非伤害"类，竹取物语 redirect_to_field 同挂点）的幻境
    能力块；受伤者须为式神（双方均受影响，裁决15——牌手受伤由能力 condition
    victim_kind=shikigami 滤除）。

    改结量 = 当前伤害值（等量个灵咒条目，一次结附动作）；伤害事件 amount 归零
    终止伤害（裁决15"终止伤害事件"）。结附来源牌手 = 幻境控制者。首个同名
    生效：触发来源幻境（ctx.field）在队列中存在更靠前的同名幻境时本块空操作
    （同 redirect_to_field 的首个同名代受口径）。
    """
    ev = (ctx.event or {}).get("damage")
    ph = ctx.field
    if ev is None or ph is None:
        raise ValueError("redirect_to_invocation 须挂伤害事件批次的幻境能力块")
    p = game.state.players[ctx.controller]
    for x in p.fields:
        if x is ph:
            break
        if x.card.id == ph.card.id:
            return  # 首个同名生效：靠后的不改结
    if not any(x is ph for x in p.fields):
        return  # 来源幻境已离场
    vic = ev.victim
    if vic is None or vic.shikigami is None:
        return  # 牌手受伤不改结（数据侧 condition 已滤，双保险）
    amt = int(ev.amount)
    if amt <= 0:
        return
    ev.amount = 0  # 终止伤害（裁决15）
    vs = game.state.players[vic.player].shikigami[vic.shikigami]
    game._log(f"【{game.db.cards[ph.card.id].name}】：{amt} 点伤害改为结附 "
              f"{amt} 个灵咒【{name}】（{game.db.shikigami[vs.id].name}）")
    game.attach_invocation(str(name), player=ctx.controller, source=ctx.source,
                           target=vic, count=amt)


@action("choose_once_effect")
def choose_once_effect(game, ctx, *, targets: list[Ref], ledger: str,
                       choices: list[dict], chooser: str = "controller",
                       own_turn_only: bool = False) -> None:
    """从尚未选过的参数化效果块中选择一项；账本按作答牌手全局去重。"""
    pi = ((ctx.event or {}).get("player") if chooser == "event_player" else ctx.controller)
    if not isinstance(pi, int):
        return
    if own_turn_only and game.state.active != pi:
        return
    used = game.state.players[pi].ext.setdefault(ledger, [])
    options = [c for c in choices if c.get("id") not in used]
    if not options:
        return
    game.state.pending_choice = {
        "kind": "effect_pick", "player": pi, "ledger": ledger,
        "options": [c["id"] for c in options],
        "previews": [{"label": c.get("label", c["id"])} for c in options],
        "choices": options,
    }
    game._log(f"{game.state.players[pi].name} 选择一项尚未生效过的效果")


@action("attach_deck_invocation")
def attach_deck_invocation(game, ctx, *, targets: list[Ref], name: str,
                           count: int = 1, side: str = "enemy",
                           field_bonus: str | None = None) -> None:
    """牌库结附灵咒（食梦貘"将一张'梦魇'置入敌方牌库"；targets 忽略）：随机选
    指定侧牌库中 N 张**未结附该灵咒**的牌各结附一个（牌级灵咒，"抽到触发"走
    InvocationDef.draw_trigger；牌离库非入手时由 move_card 静默移除）。
    side="enemy"（缺省）= 敌方牌库；"self"= 己方牌库。未标记牌不足 N 张时按实际
    张数结附；来源所属牌手 = ctx.controller（惊梦账本/结算控制者口径）。
    field_bonus 显式给出幻境名时，控制者场上每个同名幻境使本次额外结附一张；
    其它结附路径不读取该加成。"""
    pi = ctx.controller if side == "self" else 1 - ctx.controller
    p = game.state.players[pi]
    if field_bonus is not None:
        count = int(count) + sum(
            1 for f in game.state.players[ctx.controller].fields
            if game.db.cards[f.card.id].name == field_bonus)
    pool = [c for c in p.deck
            if not any(e["name"] == name for e in c.invocations)]
    if not pool:
        game._log(f"{p.name} 的牌库中没有可结附【{name}】的牌")
        return
    game.rng.shuffle(pool)
    for card in pool[:max(0, int(count))]:
        game.attach_invocation(str(name), player=ctx.controller, source=ctx.source,
                               card=card)


@action("choose_invocation")
def choose_invocation(game, ctx, *, targets: list[Ref], names: list[str],
                      target: str = "self") -> None:
    """选择结附灵咒（鬼切"选择一张'鬼斩'牌结附"；targets 忽略）：从 names 中剔除
    目标已结附的同名灵咒——0 个候选空操作、1 个直接结附、>1 个挂起交互
    （pending kind="invocation_pick"，作答由 Game._cmd_invocation_pick_choose 处理）。
    target="self"（缺省）= 来源式神；"chosen"= 卡牌选择目标。结附来源所属牌手 =
    ctx.controller。"""
    if target == "self":
        ref = ctx.source
    elif target == "chosen":
        ref = (ctx.chosen or [None])[0]
    else:
        raise ValueError(f"未知 choose_invocation 目标: {target}")
    if ref is None or ref.shikigami is None:
        raise ValueError("choose_invocation 需要来源/选择目标式神")
    s = game.state.players[ref.player].shikigami[ref.shikigami]
    held = {e["name"] for e in s.invocations}
    options = [str(n) for n in names if str(n) not in held]
    if not options:
        game._log(f"{game.db.shikigami[s.id].name} 的候选灵咒均已结附")
        return
    if len(options) == 1:
        game.attach_invocation(options[0], player=ctx.controller, source=ctx.source,
                               target=ref)
        return
    game._open_invocation_pick(ctx.controller, options, ref, ctx.source)


@action("detach_invocation")
def detach_invocation(game, ctx, *, targets: list[Ref], names: list[str] | None = None,
                      target: str = "self", all: bool = False,
                      from_targets: bool = False) -> None:
    """移除目标式神身上 names 列出的灵咒条目；all=True 时移除全部。
    target 取值同 choose_invocation；from_targets=True 改用本步解析的首个目标。"""
    if from_targets:
        ref = targets[0] if targets else None
    elif target == "self":
        ref = ctx.source
    elif target == "chosen":
        ref = (ctx.chosen or [None])[0]
    else:
        raise ValueError(f"未知 detach_invocation 目标: {target}")
    if ref is None or ref.shikigami is None:
        return
    s = game.state.players[ref.player].shikigami[ref.shikigami]
    wanted = {str(n) for n in (names or [])}
    for e in list(s.invocations):
        if all or e["name"] in wanted:
            game._remove_invocation(s, e, reason="效果移除", ref=ref, ctx=ctx)


@action("announce_invocation")
def announce_invocation(game, ctx, *, targets: list[Ref], name: str | None = None,
                        target_from: str | None = None) -> None:
    """灵咒能力触发宣告（鬼斩三形态能力块首步；targets 忽略）：发
    on_invocation_trigger（即时时机——响应窗在该灵咒能力后续步骤前打开）。
    payload：player=持有者方、invocation=灵咒名（缺省取 ctx.source 式神该能力
    所属灵咒名，须显式给出）、holder=来源式神 Ref、target=target_from 指定的
    事件字段（Ref/int 座次经 launch_attack 同口径解析；缺省 None）。
    """
    if ctx.source is None or ctx.source.shikigami is None:
        raise ValueError("announce_invocation 需要来源式神（灵咒持有者）")
    inv = str(name) if name else None
    if inv is None:
        s = game.state.players[ctx.source.player].shikigami[ctx.source.shikigami]
        held = [e["name"] for e in s.invocations]
        if len(held) != 1:
            raise ValueError("announce_invocation 缺省 name 要求持有者恰结附一个灵咒")
        inv = held[0]
    tgt: Ref | None = None
    if target_from:
        val = (ctx.event or {}).get(target_from)
        if isinstance(val, Ref):
            tgt = val
        elif isinstance(val, int):
            epl = (ctx.event or {}).get("player")
            if isinstance(epl, int):
                tgt = Ref(player=epl, shikigami=val)
    game.emit("on_invocation_trigger", player=ctx.source.player, invocation=inv,
              holder=ctx.source, target=tgt)


@action("counter_on_kill")
def counter_on_kill(game, ctx, *, targets: list[Ref]) -> None:
    """反制登记（罗城门"若击杀式神，则无效化其使用的牌"；targets 忽略）：挂账
    game._counter_watches {"attacker": 来源式神 Ref}——本次响应结算后，若来源式神
    击杀任一式神（check_defeated 同步钩子）且存在进行中的出牌
    （_active_play_marker 非空），则该次使用无效化（nullified 置位，同魔音扰心
    通道），条目消耗；战斗终止点清除该攻击者的残留条目。"""
    if ctx.source is None or ctx.source.shikigami is None:
        raise ValueError("counter_on_kill 需要来源式神")
    game._counter_watches.append({"attacker": ctx.source})
    game._log(f"{game.db.shikigami[game.state.players[ctx.source.player].shikigami[ctx.source.shikigami].id].name} 的反制已就绪")


@action("redirect_deck_invocation")
def redirect_deck_invocation(game, ctx, *, targets: list[Ref], name: str,
                             cap: int = 3) -> None:
    """受伤改为移除牌库标记牌（支配者"受到伤害时……改为移除至多3张'梦魇'"；
    targets 忽略）：挂伤害事件"护甲计算后"批次（on_after_shield，insert，
    优先级 1，redirect_to_invocation 同挂点）的形态能力块；**敌方**牌库中存在
    结附该灵咒的牌时，当前伤害值归零终止（ev.amount=0），并**随机**移除其中
    min(伤害值, cap) 张入**墓地**（定案：伤害>3 按 3 计；不足则全移除；
    无标记牌空操作伤害照常）。移除后敌方牌库标记数减少，enemy_deck_invocation
    光环即时降身材——受害者上限降低钳当前生命、上限不大于 0 即气绝
    （_invocation_lethality 同口径；已觉醒保留的永久身材不受影响）。
    """
    ev = (ctx.event or {}).get("damage")
    if ev is None:
        raise ValueError("redirect_deck_invocation 须挂伤害事件批次的能力块")
    amt = int(ev.amount)
    if amt <= 0:
        return
    p = game.state.players[1 - ctx.controller]
    marked = [c for c in p.deck
              if any(e["name"] == name for e in c.invocations)]
    if not marked:
        return  # 敌方牌库无标记牌：空操作
    ev.amount = 0  # 终止伤害
    n = min(amt, int(cap), len(marked))
    game._log(f"{amt} 点伤害改为移除 {n} 张结附【{name}】的牌")
    for card in game.rng.sample(marked, n):
        game.move_card(p, card, "graveyard", reason="梦魇移除")
    vic = ev.victim
    if vic is not None and vic.shikigami is not None:
        game._invocation_lethality(vic)  # 光环降身材致死检查（支配者形态归零气绝）



@action("pick_generate")
def pick_generate(game, ctx, *, targets: list[Ref], pool: list[int],
                  unique_ext: str | None = None, zone: str = "hand") -> None:
    """从指定牌池选择一张生成入手（三目委托线索，targets 忽略）。

    pool 为卡牌数据 id 列表；unique_ext 给出时剔除控制者 PlayerState.ext[unique_ext]
    已记录的 id（觉醒·三目"不可重复"——本局已获得过的线索不再入选），选中后记入。
    候选为空 → 空操作；1 张 → 直接生成；>1 张 → 挂起交互（pending_choice
    kind="pick_generate"，作答由 Game._cmd_pick_generate_choose 处理）。
    """
    from core.model import CardInstance
    p = game.state.players[ctx.controller]
    seen = set(p.ext.get(unique_ext, [])) if unique_ext else set()
    options = [int(cid) for cid in pool if int(cid) not in seen]
    if not options:
        game._log("没有可生成的牌（线索已全部获得过）")
        return
    if len(options) > 1 and zone == "hand":
        game._open_pick_generate(
            ctx.controller, options, unique_ext,
            appearance_source=game._appearance_source_id(ctx))
        return
    cid = options[0]
    cdef = game.db.cards[cid]
    inst = CardInstance(
            uid=game.state.next_uid, id=cid, generated=True,
            appearance_source=game._appearance_source_id(ctx))
    game.state.next_uid += 1
    cdef = game._materialize(p, inst, cdef)  # 生成点统一快照
    game.move_card(p, inst, zone, reason="generate", public=True)  # 单候选结果确定且公开
    if unique_ext:
        p.ext.setdefault(unique_ext, []).append(cid)


@action("quest_complete")
def quest_complete(game, ctx, *, targets: list[Ref], mode: str = "choose") -> None:
    """使一张紧急委托的委托条件视为达成（委托整理/休暇，targets 忽略）。

    候选 = 控制者手牌中 tags 含 "urgent_quest" 且尚未标记的实例；选中实例
    mods["quest_done"] 置位（_play_condition_met 读取——[条件]使用前提视为满足）。
    mode="random"（休暇"随机"）：rng 随机一张；mode="choose"（委托整理）：
    1 张直接标记，多张挂起交互（pending_choice kind="quest_complete_pick"）。
    无候选 → 空操作。
    """
    if mode not in ("choose", "random"):
        raise ValueError(f"未知 quest_complete 模式: {mode}")
    p = game.state.players[ctx.controller]
    options = [c for c in p.hand
               if "urgent_quest" in game.db.cards[c.id].tags
               and not c.mods.get("quest_done")]
    if not options:
        game._log("手牌中没有未完成的紧急委托")
        return
    if mode == "random":
        card = game.rng.choice(options)
        card.mods["quest_done"] = True
        game._log(f"{p.name} 的【{game.db.cards[card.id].name}】委托条件视为达成")
        return
    if len(options) > 1:
        game._open_quest_complete_pick(ctx.controller, [c.uid for c in options])
        return
    card = options[0]
    card.mods["quest_done"] = True
    game._log(f"{p.name} 的【{game.db.cards[card.id].name}】委托条件视为达成")


@action("override_damage")
def override_damage(game, ctx, *, targets: list[Ref], to: int) -> None:
    """伤害覆写（二帚流"伤害改为1"；targets 忽略）：把事件中可变伤害对象的数值
    直接改写为定值（区别于 cap_damage 的封顶——不比较原值大小）。
    须挂在伤害时点批次（on_damage_start 等 payload 含 damage 的事件）上。"""
    ev = (ctx.event or {}).get("damage")
    if ev is None:
        return
    previous = ev.amount
    ev.amount = int(to)
    if previous > 0 and ev.amount == 0:
        game._visual_damage_zero(ev)


@action("multi_strike")
def multi_strike(game, ctx, *, targets: list[Ref], times: int = 2) -> None:
    """多段攻击（二帚流"额外攻击4次"；targets 忽略）：本战斗交战阶段后追加
    times-1 段攻击（反击只一段、与首段并行；后续段依次单独结算，被攻击者气绝
    按贯通规则处理）。

    战斗牌流程会提取本步（times 参数）并绑定该次战斗上下文（_battle_strikes）；
    作为普通 step 执行时（响应战斗牌插入使用路径不提取）登记到当前战斗，
    无战斗上下文则不生效。
    """
    if game._battle_stack:
        game._battle_strikes[game._battle_stack[-1]] = int(times)
