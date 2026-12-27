"""战斗主题测试：战斗关键字（原 test_combat_keywords.py）+ 攻击后到期强化与觉醒（原 test_attack_buffs_awaken.py）。

对应 docs/rules.md 第四章（战斗流程）、第五章（伤害事件完整流程）、
"直到攻击后"（起弓/离/无我）与第十三章（觉醒替换）；
残心的 keep_attack_buffs、觉醒·兵俑的 keep_shield 同为第二批落地机制。
测试辅助卡使用衍生号段（51+，token=True）。
"""
from core.actions import ACTIONS
from core.engine import IllegalAction
from core.model import Ref
from tests import factories as F
from tests.factories import CHOOSE_ENEMY, give, move, pass_turns, play

import pytest

T = F.T
SELF = T(kind="self")
ENEMY_PLAYER = T(kind="all", pool="enemy_player")


# ==========================================================================
# 战斗关键字（原 test_combat_keywords.py）
# ==========================================================================

def test_negative_power_combat_damage_clamped_to_zero(db, make_game):
    """有效力量可以为负以保留增减益账本，但攻击与反击的战斗伤害最低按 0 计算。"""
    g = make_game()
    move(g, 1, 0)
    attacker = g.state.players[0].shikigami[0]
    defender = g.state.players[1].shikigami[0]
    attacker.temp_power = -attacker.eff_power - 2
    defender.temp_power = -defender.eff_power - 1
    attacker_health, defender_health = attacker.health, defender.health
    assert attacker.eff_power < 0 and defender.eff_power < 0
    g.apply({"op": "assault", "index": 0})
    assert attacker.health == attacker_health
    assert defender.health == defender_health
    assert attacker.eff_power < 0 and defender.eff_power < 0  # 钳制不回写力量账本


# ---------- 连击 / 先攻 ----------

def test_combo_kill_second_strike_still_resolves(db, make_game):
    """连击：先攻阶段消灭被攻击者后仍执行第二段；无贯通时第二段继续以原角色为目标，
    气绝伤害拦截/转化照常，战斗后时机不提前终止。"""
    g = make_game()
    move(g, 1, 0)
    b = g.state.players[1].shikigami[0]
    b.health = 1
    a = g.state.players[0].shikigami[0]
    a.keywords.append("combo")
    g.history.clear()
    g.apply({"op": "assault", "index": 0})
    assert b.defeated
    assert a.health == 4  # 未吃反击
    assert g.current.quest_counts["attack"] == 2
    assert "on_after_assault" in g.history


def test_combo_kill_revive_second_strike_original(db, make_game, monkeypatch):
    """连击第一段击杀的被攻击者在求值点前已复活：战斗继续，第二段打回原目标
    （反击照常）。复活通道经 check_defeated 钩子模拟（桃花妖类）。"""
    g = make_game()
    move(g, 1, 0)
    b = g.state.players[1].shikigami[0]
    b.health = 1
    a = g.state.players[0].shikigami[0]
    a.keywords.append("combo")
    orig = type(g).check_defeated
    revived = {"done": False}

    def revive_after_defeat(self, ref, source=None, reason=None, visual_group=None):
        orig(self, ref, source=source, reason=reason, visual_group=visual_group)
        if ref.player == 1 and ref.shikigami == 0 and b.defeated and not revived["done"]:
            revived["done"] = True
            g._revive(g.state.players[1], 1, 0)  # 气绝后复活（桃花妖类通道）

    monkeypatch.setattr(type(g), "check_defeated", revive_after_defeat)
    g.apply({"op": "assault", "index": 0})
    assert revived["done"]
    assert not b.defeated
    assert b.health == 1  # 复活回满 4，第二段打回原目标 3
    assert a.health == 1  # 交战阶段反击 3


def test_combo_piercing_retarget_player(db, make_game):
    """连击+贯通：先攻阶段消灭被攻击者后，交战阶段被攻击者改为敌方牌手。"""
    g = make_game()
    move(g, 1, 0)
    pl = g.state.players[1]
    pl.shield = 0
    b = pl.shikigami[0]
    b.health = 1
    a = g.state.players[0].shikigami[0]
    a.keywords.extend(["combo", "piercing"])
    g.apply({"op": "assault", "index": 0})
    assert b.defeated
    assert pl.health == 25  # 先攻贯通溢出 2（3 - 当前生命 1）+ 交战阶段打敌方牌手 3
    assert a.health == 4


def test_combo_piercing_explicit_retarget_player(db, make_game, monkeypatch):
    """显式改目标的连击贯通：最终目标先攻气绝后，第二段改打对应牌手且不重新随机。"""
    cid = 10010151
    db.cards[cid] = F.card(
        cid, shikigami=100101, level=1, token=True, card_type="combat",
        keywords=["combo", "piercing"],
        temp_grants=[F.block(F.Step(op="battle_retarget", target=SELF),
                             when="on_before_battle_prep")])
    game = make_game()
    pa, pb = game.state.players
    pb.shield = 0
    pb.shikigami[1].level = 1
    original = pb.shikigami[0]
    final = pb.shikigami[1]
    final.health = 1
    move(game, 1, 0)
    final_ref = Ref(player=1, shikigami=1)
    choices = []

    def choose_final(pool):
        assert final_ref in pool
        choices.append(final_ref)
        return final_ref

    monkeypatch.setattr(game.rng, "choice", choose_final)

    play(game, 0, cid)

    assert choices == [final_ref]
    assert final.defeated and original.health == original.max_health
    assert pb.health == 25  # 先攻贯通溢出 2，连击第二段对牌手 3
    assert pa.shikigami[0].health == 1  # 交战阶段仍受原交战目标反击 3


def test_combo_hits_player_twice(db, make_game):
    """连击对牌手：先攻与交战阶段各造成一次伤害。"""
    g = make_game()
    pl = g.state.players[1]
    pl.shield = 0
    a = g.state.players[0].shikigami[0]
    a.keywords.append("combo")
    g.apply({"op": "assault", "index": 0})
    assert pl.health == 24  # 两击各 3


def test_initiative_skips_clash(db, make_game):
    """先攻 initiative：先攻阶段造成伤害，交战阶段不再造成（仍吃反击）。"""
    g = make_game()
    move(g, 1, 0)
    a = g.state.players[0].shikigami[0]
    b = g.state.players[1].shikigami[0]
    a.keywords.append("initiative")
    g.apply({"op": "assault", "index": 0})
    assert b.health == 1  # 先攻阶段 3
    assert a.health == 1  # 交战阶段反击 3，先攻方不再攻击


# ---------- 贯通 / 穿刺 / 远程 ----------

def test_piercing_overflow(db, make_game):
    """贯通：伤害超过当前生命的部分改对敌方牌手造成（同队列新事件）。"""
    g = make_game()
    move(g, 1, 0)
    pl = g.state.players[1]
    pl.shield = 0
    b = pl.shikigami[0]
    b.health = 2
    a = g.state.players[0].shikigami[0]
    a.temp_power = 2  # 有效力量 5
    a.keywords.append("piercing")
    g.apply({"op": "assault", "index": 0})
    assert b.defeated      # 吃 2
    assert pl.health == 27  # 溢出 3


def test_piercing_ability_damage_overflow(db, make_game):
    """贯通（伤害原因）：式神持有的贯通传导至其基础/觉醒/形态能力伤害——能力伤害溢出。"""
    db.shikigami[100101].ability = F.block(
        F.dmg(5, F.T(kind="all", pool="enemy_shikigami")),
        when="on_turn_end", condition={"player": "self"}, timing="queue", mode="atomic")
    g = make_game()
    a = g.state.players[0].shikigami[0]
    a.keywords.append("piercing")
    pl = g.state.players[1]
    pl.shield = 0
    b = pl.shikigami[0]
    b.health = 2
    g.apply({"op": "end_turn"})
    assert b.defeated
    assert pl.health == 27  # 溢出 3


def test_piercing_spell_damage_no_overflow(db, make_game):
    """贯通（伤害原因）：式神持有的贯通不传导至其法术牌伤害——无溢出；
    牌面步骤显式声明 piercing 的法术伤害才溢出。"""
    db.cards[10010151] = F.card(10010151, steps=[F.dmg(5)], token=True,
                                target=CHOOSE_ENEMY)
    db.cards[10010152] = F.card(
        10010152, token=True, target=CHOOSE_ENEMY,
        steps=[F.Step(op="damage", amount=5, piercing=True)])
    g = make_game()
    a = g.state.players[0].shikigami[0]
    a.keywords.append("piercing")
    pl = g.state.players[1]
    pl.shield = 0
    b = pl.shikigami[0]
    b.health = 2
    g.apply({"op": "play_card", "uid": give(g, 0, 10010151).uid,
             "target": Ref(player=1, shikigami=0)})
    assert b.defeated
    assert pl.health == 30  # 法术伤害不继承贯通：无溢出
    # 显式声明贯通的法术：同一情形溢出
    g2 = make_game()
    g2.state.players[0].shikigami[0].keywords.append("piercing")
    pl2 = g2.state.players[1]
    pl2.shield = 0
    b2 = pl2.shikigami[0]
    b2.health = 2
    g2.apply({"op": "play_card", "uid": give(g2, 0, 10010152).uid,
              "target": Ref(player=1, shikigami=0)})
    assert b2.defeated
    assert pl2.health == 27  # 溢出 3


def test_piercing_combat_card_overflow(db, make_game):
    """贯通（伤害原因）：战斗牌本身的效果伤害不继承贯通，但其发起的战斗继承。"""
    db.cards[10010153] = F.card(10010153, card_type="combat", token=True, steps=[])
    g = make_game()
    move(g, 1, 0)
    pl = g.state.players[1]
    pl.shield = 0
    b = pl.shikigami[0]
    b.health = 2
    a = g.state.players[0].shikigami[0]
    a.keywords.append("piercing")
    g.apply({"op": "play_card", "uid": give(g, 0, 10010153).uid})
    assert b.defeated       # 战斗伤害 3 吃 2
    assert pl.health == 29  # 溢出 1


def test_distribute_damage_flow(db, make_game):
    """随机分配伤害：总计 x 点逐 1 点随机分配；已标记气绝（生命≤0）目标不再是合法
    目标（无合法目标则后续重复落空）；气绝事件延后到效果结束后统一结算。"""
    db.cards[10010154] = F.card(
        10010154, token=True,
        steps=[F.Step(op="distribute_damage", amount=5, pool="enemy_shikigami")])
    # 单一目标 2 血：吃 2 点标记气绝后退出分配，第 3 点起落空
    g = make_game()
    pl = g.state.players[1]
    b = pl.shikigami[0]
    b.health = 2
    g.apply({"op": "play_card", "uid": give(g, 0, 10010154).uid})
    assert b.health == 0   # 不会被打成负数（标记气绝后不再是合法目标）
    assert b.defeated      # 效果结束后气绝事件已统一结算
    # 双目标分配：总伤害 5 全部分配完毕、无目标生命被打成负数
    g2 = make_game()
    pl2 = g2.state.players[1]
    pl2.shikigami[1].level = 1
    h0, h1 = pl2.shikigami[0].health, pl2.shikigami[1].health
    g2.apply({"op": "play_card", "uid": give(g2, 0, 10010154).uid})
    lost = (h0 - pl2.shikigami[0].health) + (h1 - pl2.shikigami[1].health)
    assert lost == 5       # 5 点全部分配（两目标总生命足够）
    assert pl2.shikigami[0].health >= 0 and pl2.shikigami[1].health >= 0


def test_pierce_strips_shield(db, make_game):
    """穿刺：造成伤害前移除受伤者所有护甲（经护甲变化事件）。"""
    g = make_game()
    move(g, 1, 0)
    b = g.state.players[1].shikigami[0]
    b.shield = 3
    a = g.state.players[0].shikigami[0]
    a.keywords.append("pierce")
    g.apply({"op": "assault", "index": 0})
    assert b.shield == 0
    assert b.health == 1  # 护甲被移除后吃满 3
    assert a.health == 1  # 反击照常


def test_pierce_strips_barrier(db, make_game):
    """穿刺：造成伤害前同时移除受伤者的所有屏障实例，此后正常受伤。"""
    g = make_game()
    move(g, 1, 0)
    b = g.state.players[1].shikigami[0]
    b.shield = 3
    b.one_shot_keywords.append("barrier")
    a = g.state.players[0].shikigami[0]
    a.keywords.append("pierce")
    g.apply({"op": "assault", "index": 0})
    assert b.shield == 0
    assert "barrier" not in b.one_shot_keywords
    assert b.health == 1  # 屏障已被剥离，不再经伤害管线批次 3 抵消


def test_pierce_applies_to_effect_damage(db, make_game):
    """穿刺：适用于任意来源伤害（含非战斗）——效果伤害同样在造成伤害前移除护甲/屏障。"""
    g = make_game()
    a = g.state.players[0].shikigami[0]
    a.keywords.append("pierce")
    b = g.state.players[1].shikigami[0]
    b.shield = 3
    b.one_shot_keywords.append("barrier")
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 2, Ref(player=0, shikigami=0))
    assert b.shield == 0
    assert "barrier" not in b.one_shot_keywords
    assert b.health == 2  # 护甲/屏障被剥离，2 点全吃


def test_pierce_strips_despite_immunity(db, make_game):
    """穿刺：即使受伤者免疫此次伤害，护甲/屏障仍被移除（与伤害是否生效无关）。"""
    g = make_game()
    a = g.state.players[0].shikigami[0]
    a.keywords.append("pierce")
    b = g.state.players[1].shikigami[0]
    b.shield = 3
    b.one_shot_keywords.append("barrier")
    g._battle_stack.append(1)
    b.immunities.append({"kind": "combat_damage", "battle": 1, "nested": False})
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 5, Ref(player=0, shikigami=0),
                        kind="combat")
    assert b.shield == 0
    assert "barrier" not in b.one_shot_keywords
    assert b.health == 4  # 免疫：未受伤


def test_pierce_armor_strips_shield_keeps_barrier(db, make_game):
    """仅护甲穿刺（保留变体）：造成伤害前只移除受伤者护甲、不动屏障——
    屏障仍在批次 3 正常抵消本次伤害（抵消后一次性消耗）。"""
    g = make_game()
    move(g, 1, 0)
    b = g.state.players[1].shikigami[0]
    b.shield = 3
    b.one_shot_keywords.append("barrier")
    a = g.state.players[0].shikigami[0]
    a.keywords.append("pierce_armor")
    g.apply({"op": "assault", "index": 0})
    assert b.shield == 0
    assert b.health == 4  # 屏障未被移除：本次攻击伤害被抵消
    assert "barrier" not in b.one_shot_keywords  # 屏障一次性：抵消后消耗
    assert a.health == 1  # 反击照常


def test_remote_no_counter_no_move(db, make_game):
    """远程：不受反击伤害，且不进入战斗区。"""
    g = make_game()
    move(g, 1, 0)
    pa = g.state.players[0]
    a = pa.shikigami[0]
    a.keywords.append("remote")
    g.apply({"op": "assault", "index": 0})
    b = g.state.players[1].shikigami[0]
    assert b.health == 1           # 攻击生效
    assert a.health == 4           # 不吃反击
    assert pa.combat_index is None  # 远程不移动


# ---------- 不屈 / 迅捷 / 屏障 ----------

def test_unyielding_preserves_original_damage_amount(db, make_game):
    """不屈只限制生命扣减；原伤害量仍用于 dealt、日志、事件、记账与吸血。"""
    import json

    entries = []
    g = make_game(trace_sink=entries.append)
    pa, pb = g.state.players
    source = pa.shikigami[0]
    source.keywords.append("lifesteal")
    pa.health = 20
    shiki = pb.shikigami[0]
    shiki.health = 3
    shiki.one_shot_keywords.append("unyielding")
    entries.clear()

    dealt = g.deal_to_shikigami(
        Ref(player=1, shikigami=0), 5, Ref(player=0, shikigami=0))
    g._drain_queue()
    damage_event = next(
        json.loads(entry["message"])["payload"]
        for entry in entries if entry.get("summary") == "on_damage")

    assert shiki.health == 1
    assert dealt == 5
    assert damage_event["amount"] == 5
    damage_visual = next(entry for entry in g.state.timeline
                         if entry.get("v") == "damage"
                         and (entry.get("p"), entry.get("s")) == (1, 0))
    assert damage_visual["amount"] == 5
    assert shiki.ext["damage_taken_turn"] == 5
    assert any("受到 5 点伤害（生命 3→1）" in line
               for line in g.state.settle_log)
    assert pa.health == 25


def test_unyielding_one_shot_consumed(db, make_game):
    """不屈（一次性）：生命>1 受致命伤害保留 1 点生命，全部一次性不屈一并消耗。"""
    g = make_game()
    b = g.state.players[1].shikigami[0]
    b.health = 3
    b.one_shot_keywords.extend(["unyielding", "unyielding"])  # 复数不屈同时触发
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 5, None)
    assert b.health == 1 and not b.defeated
    assert "unyielding" not in b.one_shot_keywords


def test_unyielding_continuous_retrigger(db, make_game):
    """不屈（持续性）：触发后不移除，回血后可再次触发。"""
    g = make_game()
    b = g.state.players[1].shikigami[0]
    b.health = 3
    b.keywords.append("unyielding")
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 5, None)
    assert b.health == 1
    assert "unyielding" in b.keywords  # 持续不屈不移除
    b.health = 3  # 效果恢复了剩余生命
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 5, None)
    assert b.health == 1  # 再次触发
    assert "unyielding" in b.keywords


def test_unyielding_ignored_at_1_hp(db, make_game):
    """不屈：生命 = 1 时不触发，致命伤害照常气绝（不屈随气绝清除）。"""
    g = make_game()
    b = g.state.players[1].shikigami[0]
    b.health = 1
    b.one_shot_keywords.append("unyielding")
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 3, None)
    assert b.defeated
    assert "unyielding" not in b.one_shot_keywords  # 气绝清除，非触发消耗


def test_haste_free_assault(db, make_game):
    """迅捷：出击不消耗鬼火、移除一个一次性迅捷；出击次数照扣。"""
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 0  # 无鬼火也可出击
    a = pa.shikigami[0]
    a.one_shot_keywords.append("haste")
    g.apply({"op": "assault", "index": 0})
    assert pa.orb == 0
    assert pa.assaults_left == 0
    assert "haste" not in a.one_shot_keywords


def test_barrier_zeroes_damage(db, make_game):
    """屏障（一次性）：护甲计算前将伤害值改为 0 并移除一个屏障实例。"""
    cid = 10010152
    db.cards[cid] = F.card(cid, steps=[F.dmg(3)], target=CHOOSE_ENEMY, token=True)
    g = make_game()
    b = g.state.players[1].shikigami[0]
    b.one_shot_keywords.append("barrier")
    pa = g.state.players[0]
    pa.orb = 2
    c = give(g, 0, cid)
    g.apply({"op": "play_card", "uid": c.uid, "target": Ref(player=1, shikigami=0)})
    assert b.health == 4
    assert "barrier" not in b.one_shot_keywords
    assert "on_damage" not in g.history  # 伤害值 0：终止结算
    c2 = give(g, 0, cid)
    g.apply({"op": "play_card", "uid": c2.uid, "target": Ref(player=1, shikigami=0)})
    assert b.health == 1  # 屏障已消耗，正常受伤


# ---------- 关键字多重集 / 授予通路 ----------

def test_keyword_multiset_grant(db, make_game):
    """多重集：战斗后只移除战斗牌授予的那个实例，式神原有同名关键字保留。"""
    cid = 10010153
    db.cards[cid] = F.card(cid, card_type="combat", keywords=["piercing"], steps=[], token=True)
    g = make_game()
    a = g.state.players[0].shikigami[0]
    a.keywords.append("piercing")  # 式神原本就具有贯通
    c = give(g, 0, cid)
    g.apply({"op": "play_card", "uid": c.uid})
    assert a.keywords.count("piercing") == 1


def test_scoped_combat_immunity(db, make_game):
    """作用域战斗伤害免疫：免疫本战斗的反击；effect 伤害不免疫；战后条目清除。"""
    cid = 10010154
    db.cards[cid] = F.card(
        cid, card_type="combat",
        steps=[F.Step(op="battle_immunity", target=T(kind="self"), nested=True)],
        token=True)
    # B 1 号（100102）能力：（被）攻击时对攻击者造成 1 点效果伤害——不应被免疫
    db.shikigami[100102].ability = F.EffectBlock(
        when="on_before_assault",
        steps=[F.Step(op="damage", amount=1, target=T(kind="context", key="attacker"))],
    )
    g = make_game()
    pb = g.state.players[1]
    pb.shikigami[1].level = 1  # 能力持有者在场
    g._register_ability_countdown(1, 1)
    move(g, 1, 1)
    a = g.state.players[0].shikigami[0]
    c = give(g, 0, cid)
    g.apply({"op": "play_card", "uid": c.uid})
    b = pb.shikigami[1]  # 1/6
    assert b.health == 3   # 吃攻击 3
    assert a.health == 3   # effect 伤害 1 不免疫；反击（1 攻）被免疫
    assert a.immunities == []  # 战斗结束条目清除


class _ImmunitySpy(list):
    """捕获 append 的免疫条目（战斗内授予的 nested 键断言用）。"""

    def __init__(self, seen: list) -> None:
        self._seen = seen

    def append(self, entry) -> None:
        self._seen.append(dict(entry))
        super().append(entry)


def test_battle_immunity_nested_kept_in_inserted_battle(gdb):
    """雪童子基础/觉醒能力（全卡盘点(9)）：与眩晕角色交战获得的战斗免疫 nested=True——
    本战斗内有插入进行的嵌套战斗时，仍保有外层战斗获得的免疫（[连击]挂式神实例、
    外层战斗终止点才移除，天然保有）。嵌套战斗内免疫生效机制见 test_countdown.py
    的嵌套必杀/免疫用例。"""
    team = [100122, 100112, 100116, 100115]
    # 基础能力：交战对方眩晕 → 免疫（双向）
    g = F.mk_game(gdb.at_date(20191212), team=team)
    pa, pb = F.battle_setup(g, {0: 1})
    b = pb.shikigami[0]
    b.stuns.append({"kind": "normal", "turn": 0})
    move(g, 1, 0)
    a = pa.shikigami[0]
    seen: list[dict] = []
    a.immunities = _ImmunitySpy(seen)
    g.apply({"op": "assault", "index": 0})
    assert seen and seen[0].get("nested") is True    # 免疫覆盖本战斗内的嵌套战斗
    assert a.health == 4                             # 反击被免疫（雪童子 3/4）
    assert not a.immunities                          # 战斗终止点清除
    # 觉醒版同口径（仅主动攻击眩晕角色：连击 + nested 免疫）
    g = F.mk_game(gdb.at_date(20191212), team=team)
    pa, pb = F.battle_setup(g, {0: 3})
    b = pb.shikigami[0]
    b.health = 20
    b.stuns.append({"kind": "normal", "turn": 0})
    move(g, 1, 0)
    play(g, 0, 10012208)                             # 觉醒·雪童子（+1/+2 → 4/6）
    a = pa.shikigami[0]
    seen = []
    a.immunities = _ImmunitySpy(seen)
    g.apply({"op": "assault", "index": 0})
    assert seen and seen[0].get("nested") is True
    assert b.health == 12                            # 4 攻 × [连击] 2 段
    assert a.health == 6                             # 免疫反击
    # 裁决①：觉醒口径与基础能力同为双向——眩晕敌方式神被驱动攻击觉醒雪童子的
    # 场合同样免疫（来打我呀 10011706 型 launch_attack 不查眩晕，正合眩晕中发起攻击）
    team2 = [100122, 100117, 100112, 100121]
    g = F.mk_game(gdb.at_date(20191212), team=team2)
    pa, pb = F.battle_setup(g, {0: 3, 1: 2})
    b = pb.shikigami[0]
    b.health = 20
    b.stuns.append({"kind": "normal", "turn": 0})
    play(g, 0, 10012208)                             # 觉醒·雪童子（+1/+2 → 4/6）
    move(g, 0, 0)                                    # 雪童子驻留战斗区
    a = pa.shikigami[0]
    seen = []
    a.immunities = _ImmunitySpy(seen)
    play(g, 0, 10011706, target=Ref(player=1, shikigami=0))  # 驱动眩晕的 b 攻击
    assert seen and seen[0].get("nested") is True    # 被攻击侧也获得 nested 免疫
    assert a.health == 6                             # 免疫眩晕敌方式神的攻击伤害


def test_form_keyword_grant(db, make_game):
    """形态授予：结附期间持有形态牌关键字，形态离场按实例移除。"""
    cid, cid2 = 10010155, 10010156
    db.cards[cid] = F.card(cid, card_type="form", keywords=["combo"],
                           form_power=3, form_health=5, token=True)
    db.cards[cid2] = F.card(cid2, card_type="form", form_power=2, form_health=4, token=True)
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 2
    a = pa.shikigami[0]
    c = give(g, 0, cid)
    g.apply({"op": "play_card", "uid": c.uid})
    assert "combo" in a.keywords
    c2 = give(g, 0, cid2)
    g.apply({"op": "play_card", "uid": c2.uid})  # 替换形态
    assert "combo" not in a.keywords


# ---------- 伤害管线时点批次 ----------

def test_damage_pipeline_batches(db, make_game):
    """伤害批次顺序与监听者改伤害值：on_before_shield 的监听者可改写 damage.amount。"""

    def _set_damage(game, ctx, *, targets, value):
        ctx.event["damage"].amount = value

    ACTIONS["test_set_damage"] = _set_damage
    db.shikigami[100102].ability = F.EffectBlock(
        when="on_before_shield",
        steps=[F.Step(op="test_set_damage", value=1)],
    )
    g = make_game()
    pb = g.state.players[1]
    pb.shikigami[1].level = 1  # 能力持有者在场（1/6）
    g._register_ability_countdown(1, 1)
    g.deal_to_shikigami(Ref(player=1, shikigami=1), 3, None)
    assert pb.shikigami[1].health == 5  # 伤害被监听者改为 1
    batches = ["on_damage_start", "on_before_shield", "on_after_shield",
               "on_before_health", "on_damage"]
    seen = [e for e in g.history if e in batches]
    assert seen == batches


# ==========================================================================
# 攻击后到期强化（attack_buff）与觉醒（原 test_attack_buffs_awaken.py）
# ==========================================================================

def _attack_buff_card(db, cid: int, power: int = 0, keywords=()) -> None:
    """起弓/离/无我型法术牌：[瞬发] + 攻击后到期强化。"""
    db.cards[cid] = F.card(
        cid, keywords=["fast"],
        steps=[F.Step(op="attack_buff", power=power, keywords=list(keywords), target=SELF)],
        token=True)


def _bailang_base_ability(db) -> None:
    """白狼基础能力：己方回合战斗伤害 → 敌方牌手 -2（即时时机）。"""
    db.shikigami[100101].ability = F.EffectBlock(
        when="on_damage", timing="insert",
        condition={"source_shikigami": "self", "victim_side": "enemy",
                   "victim_kind": "shikigami", "kind": "combat", "active": "self"},
        steps=[F.Step(op="damage", amount=2, target=ENEMY_PLAYER)],
    )


def _awaken_bailang(db, cid: int = 10010157) -> int:
    """觉醒·白狼：+2/+2 永久修正 + 任意伤害版白狼能力（-4）。"""
    db.cards[cid] = F.card(
        cid, level=3, subtype="awaken",
        steps=[F.Step(op="buff_power", amount=2, perm=True, target=SELF),
               F.Step(op="buff_health", amount=2, perm=True, target=SELF)],
        abilities=[F.EffectBlock(
            when="on_damage", timing="insert",
            condition={"source_shikigami": "self", "victim_side": "enemy",
                       "victim_kind": "shikigami", "active": "self"},
            steps=[F.Step(op="damage", amount=4, target=ENEMY_PLAYER)],
        )],
        token=True)
    return cid


# ---------- 攻击后到期强化 ----------

def test_attack_buff_consumed_after_own_attack(db, make_game):
    """起弓型强化：自身出击的战斗终止点核销力量与授予的关键字。"""
    cid = 10010151
    _attack_buff_card(db, cid, power=1, keywords=["pierce"])
    g = make_game()
    move(g, 1, 0)
    a = g.state.players[0].shikigami[0]
    g.apply({"op": "play_card", "uid": give(g, 0, cid).uid})
    assert a.temp_power == 1
    assert "pierce" in a.keywords
    assert len(a.attack_buffs) == 1
    g.apply({"op": "assault", "index": 0})
    assert a.temp_power == 0
    assert "pierce" not in a.keywords
    assert a.attack_buffs == []


def test_attack_buff_kept_when_attacked(db, make_game):
    """作为被攻击者的战斗不核销：强化保留到自身下一次攻击后。"""
    cid = 10010151
    _attack_buff_card(db, cid, power=1)
    g = make_game()
    a = g.state.players[0].shikigami[0]
    g.apply({"op": "play_card", "uid": give(g, 0, cid).uid})
    move(g, 0, 0)  # 驻留战斗区，成为敌方出击的被攻击者
    g.apply({"op": "end_turn"})
    g.apply({"op": "assault", "index": 0})
    assert a.temp_power == 1
    assert len(a.attack_buffs) == 1


def test_attack_buff_haste_free_assault_full_consume(db, make_game):
    """无我型强化：迅捷免鬼火出击（次数照扣），战斗后全部强化一并核销。"""
    cid = 10010151
    _attack_buff_card(db, cid, power=3, keywords=["unyielding", "piercing", "haste"])
    g = make_game()
    pa = g.state.players[0]
    a = pa.shikigami[0]
    g.apply({"op": "play_card", "uid": give(g, 0, cid).uid})
    pa.orb = 0  # 迅捷：无鬼火也可出击
    g.apply({"op": "assault", "index": 0})
    assert pa.assaults_left == 0
    assert a.temp_power == 0
    assert "haste" not in a.one_shot_keywords
    assert "unyielding" not in a.one_shot_keywords
    assert "piercing" not in a.keywords
    assert a.attack_buffs == []


def test_keep_attack_buffs_survives_until_form_replaced(db, make_game):
    """残心：持有 keep_attack_buffs 时攻击后不核销；形态替换失去后，下一次攻击核销。"""
    buff_cid, form_cid, plain_cid = 10010151, 10010152, 10010153
    _attack_buff_card(db, buff_cid, power=1, keywords=["pierce"])
    db.cards[form_cid] = F.card(form_cid, card_type="form", keywords=["keep_attack_buffs"],
                                form_power=3, form_health=5, token=True)
    db.cards[plain_cid] = F.card(plain_cid, card_type="form",
                                 form_power=2, form_health=4, token=True)
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 4
    a = pa.shikigami[0]
    g.apply({"op": "play_card", "uid": give(g, 0, form_cid).uid})
    g.apply({"op": "play_card", "uid": give(g, 0, buff_cid).uid})
    g.apply({"op": "assault", "index": 0})
    assert a.temp_power == 1
    assert len(a.attack_buffs) == 1
    assert "pierce" in a.keywords
    g.apply({"op": "play_card", "uid": give(g, 0, plain_cid).uid})  # 替换形态，失去残心
    assert "keep_attack_buffs" not in a.keywords
    g.apply({"op": "end_turn"})
    g.apply({"op": "end_turn"})
    g.apply({"op": "assault", "index": 0})
    assert a.temp_power == 0
    assert a.attack_buffs == []
    assert "pierce" not in a.keywords


def test_attack_buff_cleared_on_defeat(db, make_game):
    """气绝清账：临时力量与挂账随气绝一并清空。"""
    cid = 10010151
    _attack_buff_card(db, cid, power=3, keywords=["piercing"])
    g = make_game()
    a = g.state.players[0].shikigami[0]
    g.apply({"op": "play_card", "uid": give(g, 0, cid).uid})
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 99, None)
    assert a.defeated
    assert a.temp_power == 0
    assert a.attack_buffs == []


# ---------- 白狼基础能力 ----------

def test_base_ability_on_combat_damage(db, make_game):
    """白狼基础能力：己方回合对敌方式神造成战斗伤害，即时对敌方牌手造成 2。"""
    _bailang_base_ability(db)
    g = make_game()
    move(g, 1, 0)
    pl = g.state.players[1]
    pl.shield = 0
    g.apply({"op": "assault", "index": 0})
    assert pl.shikigami[0].health == 1  # 吃 3 战斗伤害
    assert pl.health == 28              # 能力 -2（反击伤害来源非白狼，不再触发）


def test_base_ability_ignores_effect_damage(db, make_game):
    """白狼基础能力：法术（effect 伤害）不触发。"""
    _bailang_base_ability(db)
    cid = 10010154
    db.cards[cid] = F.card(cid, steps=[F.dmg(3)], target=CHOOSE_ENEMY, token=True)
    g = make_game()
    pl = g.state.players[1]
    pl.shield = 0
    g.apply({"op": "play_card", "uid": give(g, 0, cid).uid,
             "target": Ref(player=1, shikigami=0)})
    assert pl.shikigami[0].health == 1
    assert pl.health == 30  # 未触发


def test_base_ability_active_self_only(db, make_game):
    """白狼基础能力：非己方回合不触发（active: self 限定）。"""
    _bailang_base_ability(db)
    g = make_game()
    pl = g.state.players[1]
    pl.shield = 0
    g.apply({"op": "end_turn"})  # 进入 B 的回合
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 3, Ref(player=0, shikigami=0), kind="combat")
    assert pl.shikigami[0].health == 1
    assert pl.health == 30  # 未触发


# ---------- 觉醒 ----------

def test_awaken_replaces_ability_and_perm_stats(db, make_game):
    """觉醒·白狼：+2/+2 永久修正；能力替换为任意伤害版（法术伤害也触发，伤害 4）。"""
    _bailang_base_ability(db)
    cid = _awaken_bailang(db)
    dmg_cid = 10010154
    db.cards[dmg_cid] = F.card(dmg_cid, steps=[F.dmg(3)], target=CHOOSE_ENEMY, token=True)
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 3
    a = pa.shikigami[0]
    a.level = 3
    pl = g.state.players[1]
    pl.shield = 0
    g.apply({"op": "play_card", "uid": give(g, 0, cid).uid})
    assert a.perm_power == 2 and a.perm_health == 2
    assert a.health == 6
    assert a.awakened == cid
    assert "on_awakened" in g.history
    # 法术伤害也触发觉醒能力（无 kind 限定）
    g.apply({"op": "play_card", "uid": give(g, 0, dmg_cid).uid,
             "target": Ref(player=1, shikigami=0)})
    assert pl.health == 26  # 觉醒能力 -4
    # 战斗伤害触发的是 -4 的觉醒版，而非 -2 的基础版
    move(g, 1, 0)
    g.apply({"op": "assault", "index": 0})
    assert pl.health == 22


def test_awaken_persists_through_revive(db, make_game):
    """觉醒状态气绝/复活保留：永久修正与觉醒能力在复活后仍生效。"""
    cid = _awaken_bailang(db)
    g = make_game()
    a = g.state.players[0].shikigami[0]
    a.level = 3
    g.apply({"op": "play_card", "uid": give(g, 0, cid).uid})
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 99, None)
    assert a.defeated
    assert a.awakened == cid  # 气绝不清觉醒状态
    a.revive_countdown = 0
    g.apply({"op": "end_turn"})
    g.apply({"op": "end_turn"})  # A 回合开始：复活
    assert not a.defeated
    assert a.health == 6  # 永久生命修正保留（4 + 2）
    pl = g.state.players[1]
    pl.shield = 0
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 2, Ref(player=0, shikigami=0), kind="combat")
    assert pl.health == 26  # 觉醒能力仍触发（-4）


def test_awaken_rebind_and_stats_survive_inserted_defeat(db, make_game, monkeypatch):
    """普通式神在觉醒牌插入结算中气绝，仍保留能力替换并获得永久身材。"""
    cid = _awaken_bailang(db)
    g = make_game()
    a = g.state.players[0].shikigami[0]
    a.level = 3
    original_emit = g.emit
    defeated = False

    def emit(name, **payload):
        nonlocal defeated
        if name == "on_awakened" and not defeated:
            defeated = True
            a.health = 0
            g.check_defeated(Ref(player=0, shikigami=0))
        return original_emit(name, **payload)

    monkeypatch.setattr(g, "emit", emit)
    g.apply({"op": "play_card", "uid": give(g, 0, cid).uid})

    assert a.defeated
    assert a.awakened == cid
    assert (a.perm_power, a.perm_health) == (2, 2)


def test_awaken_shield_kept_and_stacked(db, make_game):
    """觉醒·兵俑：打出 +3 护甲且不再于己方回合开始移除；之后每己方回合开始 +3（替换基础 +2）。"""
    db.shikigami[100102].ability = F.EffectBlock(  # 基础能力（应被觉醒替换）
        when="on_turn_start", condition={"player": "self"},
        steps=[F.Step(op="gain_shield", amount=2, target=SELF)],
    )
    cid = 10010256
    db.cards[cid] = F.card(
        cid, shikigami=100102, level=2, subtype="awaken",
        steps=[F.Step(op="gain_shield", amount=3, target=SELF),
               F.Step(op="keep_shield", target=SELF)],
        abilities=[F.EffectBlock(
            when="on_turn_start", condition={"player": "self"},
            steps=[F.Step(op="gain_shield", amount=3, target=SELF)],
        )],
        token=True)
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 2
    s = pa.shikigami[1]
    s.level = 2
    g.apply({"op": "play_card", "uid": give(g, 0, cid).uid})
    assert s.shield == 3
    assert s.keep_shield
    assert s.awakened == cid
    g.apply({"op": "end_turn"})
    g.apply({"op": "end_turn"})  # A 第 2 回合开始：护甲不清除且 +3（若基础能力仍在只 +2）
    assert s.shield == 6


# ==========================================================================
# 额外攻击 launch_attack / 反击贯通 counter_piercing（凤凰火/山童底层）
# ==========================================================================

def _launch_spell(db, cid=10010155, sid=100101, **kw):
    """额外攻击法术：令来源（或按 id 指定）式神发起一次攻击。"""
    db.cards[cid] = F.card(cid, shikigami=sid, token=True,
                           steps=[F.Step(op="launch_attack", **kw)])
    return cid


def test_launch_attack_basic(db, make_game):
    """launch_attack：不耗鬼火/出击次数，准备区自动进战斗区，空战斗区时攻击牌手。"""
    _launch_spell(db)
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    pb.shield = 0                         # 清掉后手补偿护甲，便于观察数值
    F.play(g, 0, 10010155)
    assert pa.orb == 8                    # 只付卡牌费用，攻击本身不耗鬼火
    assert pa.assaults_left == 1          # 出击次数未消耗
    assert pa.combat_index == 0           # 准备区自动进战斗区
    assert pb.health == 27                # 3 力量攻击牌手


def test_launch_attack_with_counter(db, make_game):
    """launch_attack 走正常战斗流程：敌方战斗区有式神时照常吃反击。"""
    _launch_spell(db)
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    move(g, 1, 0)
    F.play(g, 0, 10010155)
    assert pb.shikigami[0].health == 1    # 4 - 3
    assert pa.shikigami[0].health == 1    # 4 - 3（反击）


def test_launch_attack_by_id(db, make_game):
    """launch_attack(shikigami=int)：按数据 id 定位控制者的式神（协战羁绊式）。"""
    _launch_spell(db, cid=10010156, shikigami=100102)
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    pb.shield = 0
    pa.shikigami[1].level = 1
    F.play(g, 0, 10010156)
    assert pa.combat_index == 1           # 100102（1/6）发起攻击并进战斗区
    assert pb.health == 29                # 1 力量攻击牌手


def test_launch_attack_noop(db, make_game):
    """launch_attack 空操作路径：气绝/未出战（id 不在队）不发起攻击。"""
    _launch_spell(db, cid=10010156, shikigami=100102)
    _launch_spell(db, cid=10010157, shikigami=100199)
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    s = pa.shikigami[1]
    s.level = 1
    s.defeated = True
    F.play(g, 0, 10010156)                # 目标式神气绝：空操作
    F.play(g, 0, 10010157)                # 目标式神未出战：空操作
    assert pa.combat_index is None
    assert pb.health == 30


def _cp_combat_card(db, cid=10010157, steps=()):
    """测试用战斗牌（0 战力/护甲），steps 可带 counter_piercing。"""
    db.cards[cid] = F.card(cid, shikigami=100101, card_type="combat",
                           token=True, steps=list(steps))
    return cid


def test_counter_piercing_overflow_to_player(db, make_game):
    """反击贯通：本战斗反击伤害具有贯通，击杀攻击者后溢出传导至攻击方牌手。"""
    _cp_combat_card(db, steps=[F.Step(op="counter_piercing")])
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    move(g, 1, 0)
    pb.shikigami[0].perm_power = 5        # 反击 8 伤 > 攻击者 4 生命
    F.play(g, 0, 10010157)
    assert pa.shikigami[0].defeated       # 贯通修正：反击伤害锁为当前生命 4
    assert pa.health == 26                # 溢出 4 传导牌手


def test_counter_no_piercing_default(db, make_game):
    """负面对照：未登记 counter_piercing 时反击不贯通（rules.md 第五章步骤3 默认排除）。"""
    _cp_combat_card(db)
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    move(g, 1, 0)
    pb.shikigami[0].perm_power = 5
    F.play(g, 0, 10010157)
    assert pa.shikigami[0].defeated       # 反击 8 伤击杀（无贯通修正）
    assert pa.health == 30                # 溢出归零，不传导牌手


def test_counter_piercing_outside_battle_noop(db, make_game):
    """counter_piercing 无战斗上下文时为空操作（非战斗牌主动使用）。"""
    db.cards[10010158] = F.card(10010158, token=True,
                                steps=[F.Step(op="counter_piercing")])
    g = make_game()
    F.play(g, 0, 10010158)
    assert not g._battle_counter_piercing


def test_counter_piercing_response_insert(db, make_game):
    """响应插入使用的战斗牌：counter_piercing 作为普通动作登记到被插入的战斗。"""
    db.cards[10010159] = F.card(
        10010159, shikigami=100101, card_type="combat", keywords=["trigger"],
        token=True, when="on_before_assault",
        steps=[F.Step(op="counter_piercing")])
    g = make_game()
    pa, pb = g.state.players
    F.pass_turns(g, 1)                    # → B 第 1 回合
    move(g, 1, 0)                         # B0（100101 3/4）驻留战斗区到 A 回合
    pb.shikigami[0].perm_power = 5        # 反击 8 伤 > 攻击者 4 生命
    pb.orb = 1
    give(g, 1, 10010159)                  # 响应牌属于 B0：插入使用不把战斗区换人
    F.pass_turns(g, 1)                    # → A 第 2 回合
    g.apply({"op": "assault", "index": 0})
    assert g.state.players[1].graveyard[-1].id == 10010159  # 响应牌已使用
    assert pa.shikigami[0].defeated       # 反击击杀攻击者
    assert pa.health == 26                # 反击贯通：溢出 4 传导牌手


# ==========================================================================
# 有目标的战斗：追猎 / 直击 / 帷幕 / 强制进场 / 战斗结束追加攻击
# ==========================================================================

def _hunt_combat_card(db, cid=10010161):
    """合成追猎战斗牌：+1 战力，须选择一名敌方式神为战斗目标。"""
    db.cards[cid] = F.card(
        cid, shikigami=100101, card_type="combat", level=1, token=True,
        keywords=["hunt"], target=F.T(kind="choose", pool="enemy_shikigami"),
        steps=[F.Step(op="buff_power", amount=1, target=F.T(kind="self"))])
    return cid


def _followup_card(db, cid=10010162, blocks=1):
    """合成追加攻击战斗牌：+2 战力、贯通；"若自身消灭敌方式神"登记战斗结束追加攻击。"""
    blk = F.EffectBlock(
        when="on_shikigami_defeated",
        condition={"source_shikigami": "self", "victim_side": "enemy"},
        steps=[F.Step(op="followup_attack")])
    db.cards[cid] = F.card(
        cid, shikigami=100101, card_type="combat", level=1, token=True,
        keywords=["piercing"], temp_grants=[blk] * blocks,
        steps=[F.Step(op="buff_power", amount=2, target=F.T(kind="self"))])
    return cid


def _force_enter_card(db, cid=10010163):
    """合成强制进场法术：选择 1 名敌方准备区式神移入其战斗区。"""
    db.cards[cid] = F.card(
        cid, shikigami=100101, token=True,
        target=F.T(kind="choose", pool="enemy_bench"),
        steps=[F.Step(op="force_enter_combat")])
    return cid


def _lock_form(db, cid=10010164):
    """合成尘缚锁定形态（tags=combat_lock）。"""
    db.cards[cid] = F.card(
        cid, shikigami=100101, card_type="form", level=1, token=True,
        form_power=3, form_health=5, tags=["combat_lock"])
    return cid


def _veil_spell(db, cid=10010165):
    """合成 choose 敌方式神伤害法术（帷幕目标过滤用）。"""
    db.cards[cid] = F.card(
        cid, shikigami=100101, token=True,
        target=F.T(kind="choose", pool="enemy_shikigami"),
        steps=[F.Step(op="damage", amount=2)])
    return cid


def _veil_cancel_spell(db, cid=10010166):
    """合成"先授予帷幕再伤害"法术（结算时目标获帷幕 → 取消目标效果用）。"""
    db.cards[cid] = F.card(
        cid, shikigami=100101, token=True,
        target=F.T(kind="choose", pool="enemy_shikigami"),
        steps=[F.Step(op="grant_keyword", keyword="veil"),
               F.Step(op="damage", amount=2)])
    return cid


# ---------- 追猎 ----------

def test_hunt_assault_targeting(db, make_game):
    """追猎出击：可任选合法敌方式神为目标（含准备区），该场战斗以其为被攻击者；
    发起者无远程照常移入战斗区、反击来自选定目标。"""
    g = make_game()
    pa, pb = g.state.players
    a, b0, b1 = pa.shikigami[0], pb.shikigami[0], pb.shikigami[1]
    b1.level = 1
    move(g, 1, 0)  # B0 驻留战斗区
    a.keywords.append("hunt")
    g.apply({"op": "assault", "index": 0, "target": {"player": 1, "shikigami": 1}})
    assert b1.health == 3        # 6 - 3：被攻击者为选定的准备区式神
    assert b0.health == 4        # 战斗区式神未受伤
    assert a.health == 3         # 反击来自 B1（1 攻）
    assert pa.combat_index == 0  # 无远程照常移入战斗区


def test_hunt_assault_target_restrictions(db, make_game):
    """追猎目标限制：无追猎出击不能选择目标；帷幕敌方式神不可选；
    不选目标 = 默认无目标战斗（打敌方战斗区式神）。"""
    g = make_game()
    pa, pb = g.state.players
    b0, b1 = pb.shikigami[0], pb.shikigami[1]
    b1.level = 1
    move(g, 1, 0)
    with pytest.raises(IllegalAction):  # 无追猎不能选择出击目标
        g.apply({"op": "assault", "index": 0, "target": {"player": 1, "shikigami": 1}})
    pa.shikigami[0].keywords.append("hunt")
    b1.keywords.append("veil")
    with pytest.raises(IllegalAction):  # 帷幕敌方式神不可选
        g.apply({"op": "assault", "index": 0, "target": {"player": 1, "shikigami": 1}})
    g.apply({"op": "assault", "index": 0})  # 不选 = 默认无目标战斗
    assert b0.health == 1
    assert b1.health == 6


def test_hunt_combat_card_targeting(db, make_game):
    """追猎战斗牌：主动使用必须选择合法敌方式神为目标，该场战斗以其为被攻击者；
    不给目标 / 目标持帷幕（无合法目标）则不能使用。"""
    cid = _hunt_combat_card(db)
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    b0, b1 = pb.shikigami[0], pb.shikigami[1]
    b1.level = 1
    move(g, 1, 0)
    with pytest.raises(IllegalAction):  # 追猎战斗牌必须选择目标
        play(g, 0, cid)
    b1.keywords.append("veil")
    with pytest.raises(IllegalAction):  # 帷幕目标不合法
        play(g, 0, cid, target={"player": 1, "shikigami": 1})
    b1.keywords.clear()
    play(g, 0, cid, target={"player": 1, "shikigami": 1})
    a = pa.shikigami[0]
    assert b1.health == 2        # 6 - (3+1 战力)
    assert b0.health == 4        # 战斗区式神未受伤
    assert a.health == 3         # B1 反击 1
    assert pa.combat_index == 0  # 无远程照常入战斗区


# ---------- 直击 ----------

def test_direct_hit_player_and_hunt_override(db, make_game):
    """直击：无目标的战斗在确定目标前 1 被攻击者改为敌方牌手（无视战斗区式神）；
    追猎已选定目标时直击被覆盖。"""
    g = make_game()
    pa, pb = g.state.players
    pb.shield = 0
    a, b0 = pa.shikigami[0], pb.shikigami[0]
    move(g, 1, 0)
    a.keywords.append("direct")
    g.apply({"op": "assault", "index": 0})
    assert pb.health == 27  # 直击打脸 3
    assert b0.health == 4   # 战斗区式神未受伤
    # 追猎选定目标覆盖直击
    g2 = make_game()
    pa2, pb2 = g2.state.players
    a2, bb1 = pa2.shikigami[0], pb2.shikigami[1]
    bb1.level = 1
    move(g2, 1, 0)
    a2.keywords.extend(["direct", "hunt"])
    g2.apply({"op": "assault", "index": 0, "target": {"player": 1, "shikigami": 1}})
    assert bb1.health == 3    # 选定目标受伤
    assert pb2.health == 30   # 直击未生效，牌手未受伤


# ---------- 帷幕 ----------

def test_veil_targeting_filter_and_cancel(db, make_game):
    """帷幕：不能成为敌方用牌的合法目标（choose 过滤）；已确定的目标在结算时
    获得帷幕 → 取消目标相关效果。"""
    dmg_cid = _veil_spell(db)
    cancel_cid = _veil_cancel_spell(db)
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    b0, b1 = pb.shikigami[0], pb.shikigami[1]
    b1.level = 1
    b0.keywords.append("veil")
    inst = give(g, 0, dmg_cid)
    assert Ref(player=1, shikigami=0) not in g.legal_targets(0, inst)  # 帷幕过滤
    with pytest.raises(IllegalAction):
        g.apply({"op": "play_card", "uid": inst.uid,
                 "target": {"player": 1, "shikigami": 0}})
    g.apply({"op": "play_card", "uid": inst.uid,
             "target": {"player": 1, "shikigami": 1}})  # 无帷幕者可正常指定
    assert b1.health == 4
    play(g, 0, cancel_cid, target={"player": 1, "shikigami": 1})
    assert "veil" in b1.keywords
    assert b1.health == 4  # 结算时目标已持帷幕：伤害步骤被取消


def test_veil_battle_recheck(db, make_game):
    """帷幕的战斗发起前再校验：有目标的出击目标持帷幕 → 不发起战斗；
    有目标的非出击战斗目标持帷幕 → 改为无目标战斗。"""
    g = make_game()
    pa, pb = g.state.players
    pb.shield = 0
    a, b0, b1 = pa.shikigami[0], pb.shikigami[0], pb.shikigami[1]
    b1.level = 1
    move(g, 1, 0)
    b1.keywords.append("veil")
    atk = Ref(player=0, shikigami=0)
    g._resolve_combat(atk, a, target=Ref(player=1, shikigami=1), origin="assault")
    assert b1.health == 6 and b0.health == 4  # 出击：不发起战斗
    assert pa.combat_index is None            # 未移入战斗区
    g._resolve_combat(atk, a, target=Ref(player=1, shikigami=1), origin="effect")
    assert b0.health == 1   # 非出击战斗：改为无目标战斗，打战斗区式神
    assert b1.health == 6


# ---------- 强制进场 ----------

def test_force_enter_combat_move_and_lock(db, make_game):
    """强制进场：将敌方准备区式神移入其战斗区（驻守者退回准备区）；
    尘缚之阵锁定下（移入会替换被锁战斗区式神）效果无效。"""
    cid = _force_enter_card(db)
    form_cid = _lock_form(db)
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    pb.shikigami[1].level = 1
    move(g, 1, 0)
    play(g, 0, cid, target={"player": 1, "shikigami": 1})
    assert pb.combat_index == 1          # B1 被移入战斗区
    assert not pb.shikigami[0].defeated  # B0 退回准备区（未气绝）
    # 尘缚之阵锁定：A 战斗区结附锁定形态 + B 战斗区有式神 → 强制进场无效
    g2 = make_game()
    pa2, pb2 = g2.state.players
    pa2.orb = 9
    pb2.shikigami[1].level = 1
    play(g2, 0, form_cid)  # A0 结附尘缚锁定形态
    move(g2, 0, 0)
    move(g2, 1, 0)
    play(g2, 0, cid, target={"player": 1, "shikigami": 1})
    assert pb2.combat_index == 0  # 锁定：敌方战斗区未变化


# ---------- 战斗结束追加攻击 ----------

def test_followup_attack_after_battle(db, make_game):
    """战斗结束追加攻击：自身消灭敌方式神触发登记，整场战斗结束后对生命最低
    敌方式神发起有目标战斗；追加攻击不享受原战斗牌的战力/关键字加成。"""
    cid = _followup_card(db)
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    pb.shield = 0
    b0, b1 = pb.shikigami[0], pb.shikigami[1]
    b1.level = 1
    move(g, 1, 0)
    b0.health = 1  # 主战贯通击杀：触发追加攻击登记
    b1.health = 2  # 生命最低的敌方式神
    play(g, 0, cid)
    assert b0.defeated
    assert pb.health == 26  # 主战贯通溢出 4（3+2 战力 - 1）
    assert b1.defeated      # 追加攻击击杀：伤害 3（无 +2 战力）
    assert pb.health == 26  # 追加攻击无贯通：溢出 1 不传导牌手


def test_followup_attack_chain(db, make_game):
    """战斗结束追加攻击可多次登记、战斗结束后依次结算（每次重新选取生命最低目标）。"""
    cid = _followup_card(db, blocks=2)  # 两块相同临时触发：一次消灭登记两次
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    pb.shield = 0
    b0, b1, b2 = pb.shikigami[0], pb.shikigami[1], pb.shikigami[2]
    b1.level = b2.level = 1
    move(g, 1, 0)
    pa.shikigami[0].health = 9  # 抬高攻击者生命：两次追加的反击不致死
    b0.health = 1
    b1.health = 2  # 追加①目标（生命最低）
    play(g, 0, cid)
    assert b0.defeated
    assert b1.defeated      # 追加①击杀生命最低
    assert b2.health == 3   # 追加②改打新的生命最低 B2（6 - 3，无战力加成）


# ==========================================================================
# 真实数据：茨木童子战斗牌（鬼之手联动 / 地狱之手追猎追加攻击 / 迁怒）
# 队伍 [茨木童子, 纸人武士, 天邪鬼军团, 白狼]；茨木 0 号位开局自动 1 级，
# 对局开始批次基础能力已 perm+1（裸 eff 4）。
# ==========================================================================

CM_TEAM = [100103, 100001, 100002, 100105]  # 派系 ≤2（红莲×3 + 青岚）；含未加入式神
# （纸人武士/天邪鬼军团）作测试棋子，real_game 调用处均传 check_deck=False 跳过构筑校验


def test_force_enter_combat_pulls_bench_then_battle(real_game):
    """鬼之手：敌方战斗区为空时选取一名敌方准备区式神移入战斗区（裁决(6)：效果
    需选取目标，战斗本身仍是无目标战斗），新进场者随即成为被攻击者。"""
    g = real_game(CM_TEAM, check_deck=False)
    pa, pb = F.battle_setup(g)
    play(g, 0, 10010301, target=Ref(player=1, shikigami=1))   # 选取 B 纸人（4 命）
    assert pb.shikigami[1].defeated            # 被移入战斗区并成为被攻击者：4 - 4 气绝
    for i in (0, 2, 3):
        assert pb.shikigami[i].health == pb.shikigami[i].max_health


def test_force_enter_combat_direct_hits_player(real_game):
    """鬼之手+直击（裁决(6) 测试例）：敌方空场，直击茨木用鬼之手移敌方式神至
    战斗区，随后发起无目标战斗因[直击]将被攻击者设为敌方牌手。"""
    g = real_game(CM_TEAM, check_deck=False)
    pa, pb = F.battle_setup(g)
    pa.shikigami[0].keywords.append("direct")  # 茨木获得[直击]
    play(g, 0, 10010301, target=Ref(player=1, shikigami=1))
    assert pb.combat_index == 1                # 纸人已被移入战斗区……
    assert pb.shikigami[1].health == pb.shikigami[1].max_health  # ……但未成为被攻击者
    assert pb.health == 26                     # 直击：被攻击者 = 敌方牌手（30 - 4）


def test_force_enter_combat_noop_when_enemy_combat_occupied(real_game):
    """鬼之手空发：敌方战斗区非空时不拉人（选取的目标不动），战斗正常打战斗区驻守者。"""
    g = real_game(CM_TEAM, check_deck=False)
    pa, pb = F.battle_setup(g)
    move(g, 1, 2)                              # B 天邪鬼军团（5 命）驻守战斗区
    play(g, 0, 10010301, target=Ref(player=1, shikigami=1))
    assert pb.combat_index == 2                # 驻守者未被替换
    assert pb.shikigami[2].health == 1         # 5 - 4
    for i in (0, 1, 3):
        assert pb.shikigami[i].health == pb.shikigami[i].max_health


def test_followup_attack_on_kill(real_game):
    """地狱之手：本次战斗中击杀式神后，战斗结束追加攻击生命最低的敌方式神
    （不吃原战斗牌加成）。"""
    g = real_game(CM_TEAM, check_deck=False)
    pa, pb = F.battle_setup(g, {0: 3})
    play(g, 0, 10010302)                       # 豪拳 +3 → eff 7
    move(g, 1, 1)                              # B 纸人（4 命）驻守战斗区
    play(g, 0, 10010307)                       # 地狱之手：战斗击杀驻守者
    assert pb.shikigami[1].defeated            # 驻守目标被击杀
    assert sum(s.defeated for s in pb.shikigami) == 2  # 追加攻击再杀一名生命最低者


def test_bench_damage_on_combat_kill(real_game):
    """迁怒：茨木消灭敌方战斗区式神时，对其准备区式神各造成 2 点伤害。"""
    g = real_game(CM_TEAM, check_deck=False)
    pa, pb = F.battle_setup(g, {0: 2})
    play(g, 0, 10010305)                       # 迁怒（形态 3/7）
    play(g, 0, 10010302)                       # 豪拳 +3 → eff 7
    move(g, 1, 1)                              # B 纸人（4 命）驻守战斗区
    g.apply({"op": "assault", "index": 0})
    assert pb.shikigami[1].defeated
    assert pb.shikigami[0].health == 2         # 准备区各 -2
    assert pb.shikigami[2].health == 3
    assert pb.shikigami[3].health == 2


# ==========================================================================
# 真实数据：姑获鸟（基础能力/影翼/慈乌稚子/觉醒追加攻击/天翔鹤斩/偷袭）
# 队伍 [姑获鸟, 妖刀姬, 白狼, 兵俑]（苍叶×3 + 紫岩）；姑获鸟 0 号位开局 1 级。
# ==========================================================================

GH_TEAM = [100106, 100123, 100101, 100102]


def test_retreat_after_assault(real_game):
    """姑获鸟基础能力：攻击后移回准备区。"""
    g = real_game(GH_TEAM)
    pa, pb = F.battle_setup(g)
    g.apply({"op": "assault", "index": 0})     # 直击 B 牌手
    assert pb.health == 27
    assert pa.combat_index is None             # 攻击后已退回准备区


def test_pre_assault_power_buff(real_game):
    """影翼：姑获鸟每次攻击前获得 1 力量（攻击前批次，本场战斗即生效）。"""
    g = real_game(GH_TEAM)
    pa, pb = F.battle_setup(g)
    play(g, 0, 10010602)                       # 影翼（形态 4/4）
    g.apply({"op": "assault", "index": 0})
    assert pb.health == 25                     # 4 + 1 = 5
    assert pa.shikigami[0].temp_power == 1     # 临时持续性保留到下次攻击再叠


def test_haste_grant_on_ally_attack(real_game):
    """慈乌稚子：其他己方式神攻击后，姑获鸟获得[迅捷]（一次性关键字）。"""
    g = real_game(GH_TEAM)
    pa, pb = F.battle_setup(g, {0: 3, 1: 1})
    play(g, 0, 10010607)                       # 慈乌稚子（形态 8/4）
    g.apply({"op": "assault", "index": 1})     # 妖刀姬攻击（其他己方式神）
    s = pa.shikigami[0]
    assert "haste" in s.one_shot_keywords or "haste" in s.keywords


def test_awaken_remote_no_followup(gdb):
    """觉醒·姑获鸟（20191212 版）：觉醒授予[远程]（不进驻战斗区、无反击）；觉醒替换
    基础能力，开服版无"消灭再攻击"效果。"""
    g = F.mk_game(gdb.at_date(20191212), team=GH_TEAM)
    pa, pb = F.battle_setup(g, {0: 3})
    play(g, 0, 10010608)                       # 觉醒（+2/+0 → eff 5）
    move(g, 1, 0)                              # B 姑获鸟（3/4）驻守战斗区
    play(g, 0, 10010601)                       # 伞剑 +1 → 6 击杀
    assert pb.shikigami[0].defeated
    assert pb.health == 30                     # 无追加攻击
    assert pa.combat_index is None             # 觉醒授予[远程]：不进驻战斗区
    assert pa.shikigami[0].health == 4         # 远程：无反击


def test_awaken_kill_followup_attack(gdb):
    """觉醒·姑获鸟 20200723 版：追加"姑获鸟击杀敌方式神时，再发起一次攻击"
    （气绝事件的"气绝后"延时时机触发、延时到气绝事件后执行的无目标战斗——
    on_shikigami_defeated + launch_attack，不耗出击次数）。"""
    g = F.mk_game(gdb.at_date(20200723), team=GH_TEAM)
    pa, pb = F.battle_setup(g, {0: 3})
    play(g, 0, 10010608)                       # 觉醒（+2/+0 → eff 5）
    move(g, 1, 0)                              # B 姑获鸟（3/4）驻守战斗区
    play(g, 0, 10010601)                       # 伞剑 20200723 版 +2 → 7 击杀
    assert pb.shikigami[0].defeated
    assert pb.health == 25                     # 追加攻击：战斗区已空，打敌方牌手 5


def test_bench_targeted_battle(gdb):
    """天翔鹤斩（20191212 版）：指定 1 名敌方准备区式神（有目标战斗）；[贯通]溢出
    传导牌手，正常受反击。"""
    g = F.mk_game(gdb.at_date(20191212), team=GH_TEAM)
    pa, pb = F.battle_setup(g, {0: 2})
    c = give(g, 0, 10010606)
    g.apply({"op": "play_card", "uid": c.uid, "target": Ref(player=1, shikigami=1)})
    assert pb.shikigami[1].defeated            # B 妖刀姬（3/4）受 6 伤气绝
    assert pb.health == 28                     # 贯通溢出 2
    assert pa.shikigami[0].health == 1         # 无免疫：受反击 3


def test_bench_targeted_battle_immunity(gdb):
    """天翔鹤斩 20200723 版：追加"免疫战斗伤害"（battle_immunity 绑定本次战斗），
    不受反击。"""
    g = F.mk_game(gdb.at_date(20200723), team=GH_TEAM)
    pa, pb = F.battle_setup(g, {0: 2})
    c = give(g, 0, 10010606)
    g.apply({"op": "play_card", "uid": c.uid, "target": Ref(player=1, shikigami=1)})
    assert pb.shikigami[1].defeated            # B 妖刀姬（3/4）受 6 伤气绝
    assert pb.health == 28                     # 贯通溢出 2
    assert pa.shikigami[0].health == 4         # 免疫战斗伤害：不受反击


def test_bench_targeted_battle_fallback_no_target(real_game):
    """天翔鹤斩：敌方无未气绝准备区式神时可不带目标使用，退化为普通
    （无目标）战斗。"""
    g = real_game(GH_TEAM)
    pa, pb = F.battle_setup(g, {0: 2})
    for i in (1, 2, 3):                        # B 准备区全灭（仅剩战斗区驻守）
        g.apply({"op": "debug_set_stat",
                 "args": {"target": {"player": 1, "shikigami": i},
                          "key": "defeated", "value": True}})
    move(g, 1, 0)
    play(g, 0, 10010606)                       # 不带目标：普通战斗打驻守者
    assert pb.shikigami[0].health == 0 or pb.shikigami[0].defeated


def test_defeated_response_full_battle(gdb):
    """偷袭[响应]（20191212 快照）：敌方战斗区式神气绝时自动使用——无当前战斗的响应战斗牌
    按完整战斗流程发起新战斗（20200423 起偷袭响应改为敌方回合结束条件，
    本用例钉旧快照；at_date 先例见 test_response.py 复仇复制）。"""
    g = F.mk_game(gdb.at_date(20191212), team=GH_TEAM)
    pa, pb = F.battle_setup(g)
    pb.shikigami[0].level = 2                  # 响应等级要求（偷袭 2 级）
    pb.orb = 1                                 # 响应鬼火照常支付
    give(g, 1, 10010605)
    move(g, 1, 2)                              # B 白狼（3/4）驻守战斗区
    pa.shikigami[2].level = 1
    pa.shikigami[2].health = 3                 # A 白狼 3 命：出击互殴后被反击致死
    g.apply({"op": "assault", "index": 2})     # A 白狼出击 → 反击气绝（战斗区）
    assert pa.shikigami[2].defeated            # A 战斗区式神气绝 → 触发偷袭
    assert pa.health == 24                     # 姑获鸟 3+3=6 直击 A 牌手（A 战斗区已空）
    assert any(c.id == 10010605 for c in pb.graveyard)
    assert pb.combat_index is None             # 基础能力：攻击后退回


def test_turn_end_response_after_queue_effects(db, make_game):
    """回合结束响应排序（旧版偷袭答复3；现为合成场景，无实卡使用回合结束响应）：
    当前回合方的回合结束延时效果先执行，再检查对方手牌响应——延时效果使
    （敌方）战斗区非空则响应不再满足条件。"""
    # A 1 号位式神合成能力：回合结束时（延时队列）把 0 号位移入战斗区
    db.shikigami[100102].ability = F.EffectBlock(
        when="on_turn_end", timing="queue",
        steps=[F.Step(op="enter_combat", target=T(kind="self"))])
    # B 的偷型号响应战斗牌（合成 token）
    cid = 10010151
    db.cards[cid] = F.card(
        cid, card_type="combat", keywords=["trigger"], token=True,
        when="on_turn_end",
        block_kw={"condition": {"player": "opponent", "combat_empty": "enemy"}},
        steps=[F.Step(op="buff_power", amount=2, target=T(kind="self"))])
    g = make_game()
    pa, pb = g.state.players
    pa.orb = pb.orb = 1
    pb.shield = 0
    pa.shikigami[1].level = 1                  # 能力持有者在场
    g._register_ability_countdown(0, 1)
    give(g, 1, cid)
    pass_turns(g, 1)                           # A 回合结束：延时进场先执行 → 战斗区非空
    assert any(c.id == cid for c in pb.hand)   # 响应条件复查失败：未触发
    assert pa.combat_index == 1
    # 对照：无该能力时响应触发（直击 A 牌手 3+2=5）
    db.shikigami[100102].ability = None
    g2 = make_game()
    pa2, pb2 = g2.state.players
    pa2.orb = pb2.orb = 1
    pb2.shield = 0
    give(g2, 1, cid)
    pass_turns(g2, 1)
    assert pa2.health == 25


# ==========================================================================
# 先攻快照时机 / 动态身材光环 / 增强变后消灭
# ==========================================================================

def test_initiative_granted_on_attack_strikes_first(db, make_game):
    """火吻之蛇型先攻：攻击时结算（on_before_assault）授予的先攻在伤害快照前生效
    ——先攻阶段击杀 4 血被攻击者且不受反击；战斗终止点 attack_buffs 统一核销。"""
    cid = 10010170
    db.cards[cid] = F.card(
        cid, card_type="form", form_power=4, form_health=5,
        abilities=[F.EffectBlock(
            when="on_before_assault",
            condition={"attacker_shikigami": "self"},
            steps=[F.Step(op="attack_buff", keywords=["initiative"], target=SELF)],
        )], token=True)
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    move(g, 1, 0)
    b = g.state.players[1].shikigami[0]          # 3/4
    play(g, 0, cid)
    a = g.state.players[0].shikigami[0]          # 结附后 4/5
    assert "initiative" not in a.keywords
    g.apply({"op": "assault", "index": 0})
    assert b.defeated                            # 先攻阶段 4 伤击杀
    assert a.health == 5                         # 未吃反击
    assert not a.attack_buffs                    # 先攻随"直到攻击后"核销


def test_combat_card_field_summon_choice_precedes_initiative_battle(real_game):
    """残阳无影的选择召唤属于战斗牌效果：作答并召唤幻境后才入墓、发起一次战斗；
    觉醒泷夜叉姬因此能在攻击时获得先攻，先击杀高攻目标而不吃反击。"""
    g = real_game([100302, 100101, 100102, 100123])
    pa, pb = F.battle_setup(g, {0: 2})
    play(g, 0, 10030205)                         # 觉醒·泷夜叉姬
    move(g, 1, 0)
    defender = pb.shikigami[0]
    defender.base_power = 5                      # 无先攻时反击足以击杀攻击方
    played_before = g.history.count("on_card_played")

    play(g, 0, 10030204)                         # 残阳无影
    pending = g.state.pending_choice
    assert pending is not None and pending["kind"] == "field_summon_pick"
    assert not any(c.id == 10030204 for c in pa.graveyard)
    assert "on_summon_field" not in g.history
    assert "on_before_assault" not in g.history
    assert g.history.count("on_card_played") == played_before + 1

    g.apply({"op": "choose", "player": 0, "choice": 10030202})  # 新月之哀：不代受战斗伤害
    assert g.state.pending_choice is None
    assert any(c.id == 10030204 for c in pa.graveyard)
    assert g.history.index("on_summon_field") < g.history.index("on_before_assault")
    assert g.history.count("on_before_assault") == 1
    assert g.history.count("on_card_played") == played_before + 1
    assert defender.defeated
    assert pa.shikigami[0].in_play
    assert pa.shikigami[0].health == pa.shikigami[0].max_health


def test_visual_stat_refreshes_dynamic_aura_snapshot(db, make_game):
    """生成小卡 stat 快照前必须重算动态光环，不能沿用旧缓存。"""
    game = make_game()
    player = game.current
    player.ext["stat_auras"] = [
        {"kind": "friendly_faction", "scope": "game", "source_id": 100101,
         "faction": "红莲", "power": 1, "health": 1}]
    other = player.shikigami[1]
    other.level = 1
    assert other.ext["dyn_power"] == 0 and other.ext["dyn_health"] == 0

    game._visual_stat(Ref(player=0, shikigami=1))

    snapshot = game.state.timeline[-1]["r"]
    assert snapshot["power"] == 2
    assert snapshot["health"] == snapshot["max_health"] == 7


def test_dynamic_stat_aura(db, make_game):
    """动态身材光环（stat_aura，ext dyn_power/dyn_health 通道）：
    - 闻世型（self_hand_count）：打出后身材 = 1+手牌数，抽牌即变；形态离场光环移除。
    - 火吻之蛇型（enemy_fragile_power）：敌方式神按持有破甲降力量，破甲消失即恢复。"""
    ws, hs = 10010171, 10010172
    db.cards[ws] = F.card(
        ws, card_type="form", form_power=1, form_health=1,
        steps=[F.Step(op="stat_aura", kind="self_hand_count")], token=True)
    db.cards[hs] = F.card(
        hs, card_type="form", form_power=4, form_health=9,
        steps=[F.Step(op="stat_aura", kind="enemy_fragile_power")], token=True)

    g = make_game()
    pa, pb = g.state.players
    a = pa.shikigami[0]                          # 基础 3/4
    play(g, 0, ws)
    assert a.eff_power == 1 + len(pa.hand)
    assert a.max_health == 1 + len(pa.hand)
    assert a.health == a.max_health              # 登记时按新上限回满
    g.draw_cards(0, 1)                     # 抽牌事件单元完成时内联结算（手牌数变化即时反映）
    assert a.eff_power == 1 + len(pa.hand)
    g._destroy_form(pa, 0, "effect")
    assert a.eff_power == 3                      # 形态离场：光环移除回基础值
    assert not pa.ext.get("stat_auras")

    g2 = make_game()
    b = g2.state.players[1].shikigami[0]         # 3/4
    b.level = 1
    play(g2, 0, hs)
    g2._change_shield(Ref(player=1, shikigami=0), 2, "test", kind="fragile")
    assert b.shield == -2 and b.eff_power == 1   # 3 - 2 破甲
    g2._change_shield(Ref(player=1, shikigami=0), -2, "test", kind="fragile")
    assert b.shield == 0 and b.eff_power == 3    # 破甲消失即恢复


def test_combat_damage_temp_grant_insert_before_burst_followup(real_game):
    """战斗牌受伤临时触发按 insert 结算：原攻击后先结附破甲，爆能追加战斗再吃破甲。"""
    g = real_game([100206, 100101, 100102, 100103], check_deck=False)
    pa, pb = F.battle_setup(g, {0: 2})
    pa.shikigami[0].energy = 4
    card = give(g, 0, 10020605)
    g.apply({"op": "play_card", "uid": card.uid, "play_method": "burst"})
    assert pb.health == 21             # 原攻击 3；追加攻击 4 + 已结附破甲 2
    assert pb.shield == 0              # 2 破甲由追加攻击消耗，不残留到战斗结束后


def test_destroy_on_combat_damage_transformed(db, make_game):
    """夺命型[增强]：击杀账本（kill_total，check_defeated 单点记账）≥2 后，
    该式神造成战斗伤害时消灭受伤角色——式神走 context victim、牌手走
    on_player_damaged 的 context damaged_player（kill_count_ge 门控，未达标不生效）。"""
    cid = 10010173
    gate = {"source_shikigami": "self", "kind": "combat", "kill_count_ge": 2}
    db.cards[cid] = F.card(
        cid, card_type="combat", steps=[],
        temp_grants=[
            F.EffectBlock(
                when="on_damage", condition=gate,
                steps=[F.Step(op="destroy", target=T(kind="context", key="victim"))]),
            F.EffectBlock(
                when="on_player_damaged", condition=gate,
                steps=[F.Step(op="destroy",
                              target=T(kind="context", key="damaged_player"))]),
        ], token=True)
    g = make_game()
    pa, pb = g.state.players
    pb.shield = 0
    pa.shikigami[0].health = 99                  # 扛住两轮反击，专注验证消灭逻辑
    # 第 1 杀：账本 1，门控未达标
    pa.orb = 9
    move(g, 1, 0)
    pb.shikigami[0].health = 1
    play(g, 0, cid)
    assert pb.shikigami[0].defeated
    assert pa.kill_total == 1
    # 未达标前打空战斗区：牌手受伤但不被消灭（每次出击各占一个 A 回合）
    pass_turns(g, 2)
    pa.orb = 9
    play(g, 0, cid)
    assert pb.health == 27 and not pb.defeated
    # 第 2 杀：账本 2 → 门控达标
    pass_turns(g, 2)
    pa.orb = 9
    move(g, 1, 1)
    pb.shikigami[1].health = 1
    play(g, 0, cid)
    assert pb.shikigami[1].defeated
    assert pa.kill_total == 2
    # 达标后战斗伤害命中牌手 → 直接消灭牌手获胜
    pass_turns(g, 2)
    pa.orb = 9
    play(g, 0, cid)
    assert pb.defeated and g.state.winner == 0


def test_destroy_on_combat_damage_redirected(db, make_game):
    """夺命型（裁决(6)）：战斗伤害被转移时消灭实际承受者——转移产生的新伤害事件
    同来源同原因（kind=combat），夺命监听按实际受伤者命中（转移者被消灭，
    原目标无伤）。"""
    cid = 10010174
    gate = {"source_shikigami": "self", "kind": "combat", "kill_count_ge": 2}
    db.cards[cid] = F.card(
        cid, card_type="combat", steps=[],
        temp_grants=[
            F.EffectBlock(
                when="on_damage", condition=gate,
                steps=[F.Step(op="destroy", target=T(kind="context", key="victim"))]),
            F.EffectBlock(
                when="on_player_damaged", condition=gate,
                steps=[F.Step(op="destroy",
                              target=T(kind="context", key="damaged_player"))]),
        ], token=True)
    # 敌方 1 号位转移能力：其他己方式神受伤改由其承受
    db.shikigami[100102].ability = F.block(
        F.Step(op="redirect_damage_to_self"),
        when="on_after_shield", priority=2,
        condition={"victim_side": "friendly", "victim_kind": "shikigami",
                   "victim_not_shikigami": 100102})
    g = make_game()
    pa, pb = g.state.players
    pb.shield = 0
    pa.kill_total = 2                          # 增强门控达标
    pa.shikigami[0].health = 99                # 扛反击
    pb.shikigami[0].level = 1
    pb.shikigami[1].level = 1
    g._register_ability_countdown(1, 0)
    g._register_ability_countdown(1, 1)
    b0, b1 = pb.shikigami[0], pb.shikigami[1]
    move(g, 1, 0)                              # B0 入战斗区
    play(g, 0, cid)                            # A0 战斗牌攻击 B0 → 伤害转移给 B1
    assert b1.defeated                         # 夺命消灭实际承受者 B1
    assert not b0.defeated and b0.health == b0.max_health   # 原目标无伤


# ---------- 交战目标改换（battle_retarget，声东击西） ----------

def test_battle_retarget_redirects_strike_to_other_enemy(db, make_game):
    """battle_retarget（声东击西"本次的交战目标改为另一个敌方角色并免疫战斗伤害"）：
    响应插入后，改换者的交战伤害打向另一个随机敌方角色（排除原交战目标，可为牌手），
    原交战目标不受其伤害；battle_immunity 免疫其受到的战斗伤害。"""
    cid = 10010160
    db.cards[cid] = F.card(
        cid, shikigami=100101, level=1, token=True, card_type="combat",
        keywords=["trigger"], when="on_before_assault",
        block_kw={"condition": {"victim_shikigami": 100101}},
        steps=[F.Step(op="battle_immunity", target=SELF),
               F.Step(op="battle_retarget", target=SELF)])
    g = make_game()
    pa, pb = g.state.players
    F.pass_turns(g, 1)                      # → B 第 1 回合
    move(g, 1, 0)                           # B0（3/4）驻留战斗区到 A 回合
    pb.orb = 2
    give(g, 1, cid)
    F.pass_turns(g, 1)                      # → A 第 2 回合
    pa.orb = 9
    g.apply({"op": "assault", "index": 0})
    b = pb.shikigami[0]
    a = pa.shikigami[0]
    assert pb.graveyard[-1].id == cid       # 响应牌已使用
    assert b.health == 4                    # 免疫战斗伤害
    assert a.health == 4                    # 原交战目标不受其反击
    # 反击改打另一个随机敌方角色（A 其他在场式神或牌手）：合计 3 点
    total = (sum(s.max_health - s.health for s in pa.shikigami[1:])
             + (30 - pa.health))
    assert total == 3


# ---------- 响应终止原战斗并发起新攻击（声东击西响应重做） ----------

SDJX = 10010161  # 假声东击西


def _sdjx_card(db):
    """假声东击西：主动使用 = battle_retarget + 本次战斗免疫；响应覆盖块 =
    终止原战斗 + 以此牌增益（免疫战斗伤害）对发起攻击者以外的随机未气绝敌方
    角色发起新攻击。"""
    db.cards[SDJX] = F.card(
        SDJX, shikigami=100101, level=1, token=True, card_type="combat",
        keywords=["trigger"],
        steps=[F.Step(op="battle_retarget", target=SELF),
               F.Step(op="battle_immunity", target=SELF)],
        response=F.block(
            F.Step(op="cancel_attack"),
            F.Step(op="grant_immunity", kind="combat_damage", scope="next_battle",
                   target=SELF),
            F.Step(op="launch_attack", at="other_enemy"),
            when="on_before_assault",
            condition={"victim_side": "friendly", "victim_shikigami": 100101}))


def test_response_cancel_then_new_attack_excludes_attacker(db, make_game, monkeypatch):
    """声东击西响应重做（全卡盘点(16)）：响应使用终止触发响应的原战斗（交战/反击
    不结算，原战斗不发 on_after_assault/on_battle_end），然后以此牌增益（免疫战斗
    伤害，next_battle 挂账）对发起攻击者以外的一名未气绝敌方角色发起新攻击。"""
    _sdjx_card(db)
    g = make_game()
    pa, pb = g.state.players
    pb.shikigami[0].level = 1
    pb.shikigami[1].level = 1                # B1 在场：新攻击的另一目标候选
    move(g, 0, 0)                            # A0（3/4，镰鼬位）驻留战斗区
    pass_turns(g, 1)                         # → B 第 1 回合
    pa.orb = 2                               # 留火响应
    give(g, 0, SDJX)
    monkeypatch.setattr(g.rng, "choice", lambda pool: pool[0])  # 新攻击选定 B1
    g.history.clear()
    g.apply({"op": "assault", "index": 0})   # B0 攻击 A0 → 响应
    a0, b0, b1 = pa.shikigami[0], pb.shikigami[0], pb.shikigami[1]
    assert pa.graveyard[-1].id == SDJX       # 响应牌已使用
    assert b0.health == 4                    # 原战斗终止：原攻击者未造成交战伤害
    assert a0.health == 4                    # 新攻击免疫战斗伤害（B1 反击 3 归零）
    assert b1.health == b1.max_health - 3    # 新攻击命中 B1（排除原攻击者 B0）
    assert pb.health == 30
    # 原战斗不发攻击后/战斗结束后；新战斗正常完成各发一次
    assert g.history.count("on_after_assault") == 1
    assert g.history.count("on_battle_end") == 1


def test_response_cancel_vs_friendly_attacker(db, make_game):
    """声东击西响应（全卡盘点(16) 括注）：因敌方效果镰鼬被己方式神攻击时也可响应——
    原（己方）战斗同样终止，新攻击目标池 = 任一未气绝敌方角色（攻击者为己方，
    不在敌方池中，排除自然不生效）。"""
    _sdjx_card(db)
    g = make_game()
    pa, pb = g.state.players
    pa.shikigami[1].level = 1
    move(g, 0, 0)                            # A0 驻留战斗区
    pass_turns(g, 1)                         # → B 回合（A 为非回合方可响应）
    pa.orb = 2
    give(g, 0, SDJX)
    for s in pb.shikigami:                   # 敌方全气绝：新攻击目标池只剩 B 牌手
        s.defeated = True
    g.history.clear()
    a1 = pa.shikigami[1]
    # 合成"因敌方效果被己方式神攻击"：A1 以 A0 为目标发起战斗（B 回合中）
    g._resolve_combat(Ref(player=0, shikigami=1), a1,
                      target=Ref(player=0, shikigami=0), origin="effect")
    assert pa.graveyard[-1].id == SDJX       # 响应牌已使用
    assert a1.health == a1.max_health        # 原战斗终止：无交战/反击
    assert pa.shikigami[0].health == 4
    assert pb.health == 30 - 3               # 新攻击命中 B 牌手


# ==========================================================================
# 铃鹿御前批次：义道条件暴击 + 光影战斗伤害记账
# ==========================================================================

def test_conditional_critical_combat(real_game):
    """义道（10020708）：攻击有破甲的式神时获得[暴击]；牌手不是式神，
    即使持破甲也不获得暴击（移除贯通/连击以隔离单段伤害断言）。"""
    g = real_game([100207, 100101, 100102, 100103], check_deck=False)
    g.db.cards[10020708].keywords = []
    pa, pb = F.battle_setup(g, levels={0: 3})
    move(g, 1, 0)
    b = pb.shikigami[0]
    b.health = 99
    b.shield = -2
    play(g, 0, 10020708)
    assert b.health == 91  # （2力量 + 2破甲）×2暴击 = 8

    g2 = real_game([100207, 100101, 100102, 100103], check_deck=False)
    g2.db.cards[10020708].keywords = []
    pa2, pb2 = F.battle_setup(g2, levels={0: 3})
    pb2.shield = -2
    play(g2, 0, 10020708)
    assert pb2.health == 26  # 牌手不暴击：2力量 + 2破甲


def test_critical_keyword_not_stacking(db, make_game):
    """裁决(3)：[暴击] 不叠加生效（可临时共存多个来源）——式神已持 critical 时
    再使用同样带 critical 的战斗牌（渴血之时-血袭型），伤害只翻倍一次。"""
    cid = 10010178
    db.cards[cid] = F.card(cid, card_type="combat", keywords=["critical"],
                           steps=[], token=True)
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    move(g, 1, 0)
    s = pa.shikigami[0]                        # 3/4
    s.keywords.append("critical")
    es = pb.shikigami[0]
    es.health = 30
    play(g, 0, cid)
    assert es.health == 24                     # 3 ×2（多来源共存仍只翻倍一次，非 ×4）


def _yako_combat_card(db, cid, keywords=()):
    """光影型战斗牌（+3 战力）：铃鹿御前造成战斗伤害时，若该次伤害 >=6——
    抽 1 并给己方牌手回该次伤害一半的血（on_damage/on_player_damaged 双块，
    按单个伤害事件判定；贯通场合按贯通分配前的原始伤害值计——pre_pierce_amount
    payload 键（无贯通时=amount）；{event: pre_pierce_amount, half: true}=减半向下取整）。"""
    grants = [F.EffectBlock(
        when=w, uses=None,
        condition={"kind": "combat", "source_shikigami": "self",
                   "pre_pierce_amount_ge": 6},
        steps=[F.Step(op="draw", count=1),
               F.Step(op="heal", amount={"event": "pre_pierce_amount", "half": True},
                      target=T(kind="all", pool="self_player"))])
        for w in ("on_damage", "on_player_damaged")]
    db.cards[cid] = F.card(
        cid, card_type="combat", keywords=list(keywords), token=True,
        steps=[F.Step(op="buff_power", amount=3, target=SELF)],
        temp_grants=grants)


def test_battle_damage_per_event_trigger(db, make_game):
    """光影按单个伤害事件判定：该次伤害 >=6 才触发——贯通场合按贯通分配前的原始
    伤害值计（原始 6→式神 4+牌手 2：式神段以原始值 6 触发、溢出段 2 不触发）；
    连击两段各 >=6 各触发一次；回血=该次伤害（贯通时为原始值）一半向下取整。"""
    _yako_combat_card(db, 10010175, keywords=["combo"])
    _yako_combat_card(db, 10010176)
    _yako_combat_card(db, 10010177, keywords=["piercing"])
    # 连击两段各 6：各触发一次（抽 2、回 3+3）
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    pa.health = 20
    move(g, 1, 0)
    pb.shikigami[0].health = 99
    deck0 = len(pa.zones["deck"])
    play(g, 0, 10010175)
    assert pb.shikigami[0].health == 87      # 两段各 6
    assert len(pa.zones["deck"]) == deck0 - 2
    assert pa.health == 26                   # 6//2 × 2 次
    # 单段 6：触发一次（抽 1、回 3）
    g2 = make_game()
    pa2, pb2 = g2.state.players
    pa2.orb = 9
    pa2.health = 20
    move(g2, 1, 0)
    pb2.shikigami[0].health = 99
    deck1 = len(pa2.zones["deck"])
    play(g2, 0, 10010176)
    assert pb2.shikigami[0].health == 93
    assert len(pa2.zones["deck"]) == deck1 - 1
    assert pa2.health == 23
    # 贯通：原始 6 → 式神段 4（贯通修正按生命截断）+ 牌手段 2——式神段按原始值 6
    # 触发（抽 1、回 6//2=3）；溢出段自身原始值 2 <6 不触发
    g3 = make_game()
    pa3, pb3 = g3.state.players
    pa3.orb = 9
    pa3.health = 20
    move(g3, 1, 0)
    pb3.shikigami[0].health = 4
    pb3.shield = 0
    deck2 = len(pa3.zones["deck"])
    play(g3, 0, 10010177)
    assert pb3.shikigami[0].defeated         # 式神段 4
    assert pb3.health == 28                  # 牌手段溢出 2
    assert len(pa3.zones["deck"]) == deck2 - 1   # 式神段按原始值 6 触发：抽 1
    assert pa3.health == 23                  # 回原始值一半 3


def test_unlimited_temp_grant_real_combo(real_game):
    """真实光影数据：连击两段均达到 6 伤时，每段各抽 1 并恢复。"""
    g = real_game([100207, 100101, 100102, 100103], check_deck=False)
    pa, pb = F.battle_setup(g, {0: 1})
    pa.orb = 9
    pa.health = 20
    attacker = pa.shikigami[0]
    attacker.temp_power = 2                  # 基础 3 + 光影 1 + 临时 2 = 每段至少 6
    attacker.keywords.append("combo")
    move(g, 1, 0)
    pb.shikigami[0].health = 99
    deck0 = len(pa.deck)

    play(g, 0, 10020703)

    assert len(pa.deck) == deck0 - 2
    assert pa.health == 26
    assert all(grant.card is None or grant.card.id != 10020703
               for grant in g.state.temp_grants)  # 战斗结束边界仍清除不限次数项


# ==========================================================================
# 伤害分类三类化：反击并入战斗伤害（kind=combat + is_counter，维护者裁决）
# ==========================================================================

def test_counter_damage_matches_combat_kind(db, make_game):
    """反击伤害合并入战斗分类："受到/造成战斗伤害"条件（kind: combat）对反击同样
    触发（"攻击时"类由独立事件时机表达）——瘴疠体质 10012002 型管线：出击方带
    victim=self 监听，吃反击时令反击方获得破甲。"""
    db.shikigami[100101].ability = F.EffectBlock(
        when="on_damage",
        condition={"victim_shikigami": "self", "kind": "combat"},
        steps=[F.Step(op="gain_shield", amount=3, kind="fragile",
                      target=T(kind="context", key="source"))])
    g = make_game()
    move(g, 1, 0)                         # B0 驻守战斗区
    a = g.state.players[0].shikigami[0]   # 100101 出击（监听持有者）
    b = g.state.players[1].shikigami[0]
    g.apply({"op": "assault", "index": 0})
    # A0 攻击命中 B0（victim=B0 ≠ 持有者，不触发）；B0 反击命中 A0（victim=self
    # 且反击 kind=combat）→ 触发：反击来源 B0 获得 3 破甲
    assert b.health == 1                  # 4 - 3 攻击
    assert a.health == 1                  # 4 - 3 反击
    assert b.shield == -3                 # 反击触发：来源获得 3 破甲


def test_counter_kill_counts_kill_ledger(db, make_game):
    """反击击杀计入击杀账本（kill_total/kill_by 按消灭来源记账——三类化后反击与
    攻击同 kind=combat；判官夺命 kill_count_ge 门控同读此账本）。"""
    g = make_game()
    move(g, 1, 0)
    a = g.state.players[0].shikigami[0]
    a.health = 1                          # 反击 3 即死
    g.apply({"op": "assault", "index": 0})
    pb = g.state.players[1]
    assert a.defeated                     # 被反击击杀
    assert pb.kill_total == 1
    assert pb.kill_by.get(100101) == 1    # B0（100101）反击击杀按来源记账


@pytest.mark.parametrize("boundary", ["damage", "move", "defeat"])
def test_stat_merge_does_not_cross_visual_boundaries(db, make_game, boundary):
    """同目标相邻增益也不能跨伤害、移动或气绝视觉事件合并。"""
    middle = {
        "damage": F.Step(op="damage", amount=1,
                         target=T(kind="all", pool="enemy_player")),
        "move": F.Step(op="move", target=T(kind="self")),
        "defeat": F.Step(op="damage", amount=99, target=T(kind="self")),
    }[boundary]
    db.cards[10010151] = F.card(10010151, token=True, steps=[
        F.Step(op="buff_power", amount=1, target=T(kind="self")),
        middle,
        F.Step(op="buff_health", amount=1, perm=True, target=T(kind="self")),
    ])
    g = make_game()
    play(g, 0, 10010151)
    stats = [e for e in g.state.timeline
             if e.get("v") == "stat" and e.get("p") == 0 and e.get("s") == 0]
    assert len(stats) == (3 if boundary == "defeat" else 2)
    assert stats[0]["r"]["power"] == 4
    assert stats[-1]["r"]["max_health"] == 5


def test_stat_merge_does_not_cross_nested_effect_horizon(db, make_game):
    """外层增益→嵌套触发增益→外层增益即使视觉相邻，也按效果单元保留三段。"""
    db.custom_events.add("test_stat_merge_nested")
    db.shikigami[100101].ability = F.block(
        F.Step(op="buff_power", amount=1, target=T(kind="self")),
        when="test_stat_merge_nested", timing="insert", condition={"player": "self"})
    db.cards[10010151] = F.card(10010151, token=True, steps=[
        F.Step(op="buff_health", amount=1, target=T(kind="self")),
        F.Step(op="emit", event="test_stat_merge_nested", payload={"player": 0}),
        F.Step(op="buff_health", amount=1, target=T(kind="self")),
    ])
    g = make_game()
    play(g, 0, 10010151)
    stats = [e for e in g.state.timeline
             if e.get("v") == "stat" and e.get("p") == 0 and e.get("s") == 0]
    assert len(stats) == 3
    assert [(e["r"]["power"], e["r"]["health"]) for e in stats] == [
        (3, 5), (4, 5), (4, 6),
    ]


def test_stat_merge_does_not_cross_empty_nested_effect(db, make_game):
    """外层 A→不产生视觉的嵌套效果→外层 A：执行边界本身阻止合并。"""
    db.custom_events.add("test_stat_merge_empty_nested")
    db.shikigami[100101].ability = F.block(
        when="test_stat_merge_empty_nested", timing="insert",
        condition={"player": "self"})
    db.cards[10010151] = F.card(10010151, token=True, steps=[
        F.Step(op="buff_health", amount=1, target=T(kind="self")),
        F.Step(op="emit", event="test_stat_merge_empty_nested", payload={"player": 0}),
        F.Step(op="buff_health", amount=1, target=T(kind="self")),
    ])
    g = make_game()
    play(g, 0, 10010151)
    stats = [e for e in g.state.timeline
             if e.get("v") == "stat" and e.get("p") == 0 and e.get("s") == 0]
    assert len(stats) == 2
    assert [e["r"]["health"] for e in stats] == [5, 6]


def test_stat_merge_does_not_cross_silent_damage_step(db, make_game):
    """原始 0 伤害不产生视觉，但仍是伤害规则步骤，两侧同目标 stat 不合并。"""
    db.cards[10010151] = F.card(10010151, token=True, steps=[
        F.Step(op="buff_power", amount=1, target=T(kind="self")),
        F.Step(op="damage", amount=0, target=T(kind="all", pool="enemy_player")),
        F.Step(op="buff_health", amount=1, target=T(kind="self")),
    ])
    g = make_game()
    play(g, 0, 10010151)
    stats = [e for e in g.state.timeline
             if e.get("v") == "stat" and e.get("p") == 0 and e.get("s") == 0]
    assert len(stats) == 2
    assert [(e["r"]["power"], e["r"]["health"]) for e in stats] == [(4, 4), (4, 5)]


def test_conditional_combat_stats_not_extracted_as_base(db, make_game):
    """条件力量/护甲不计入基础角标；不满足不提取，满足时作为战斗加成提取且只结算一次。"""
    cid = 10010163
    db.cards[cid] = F.card(
        cid, card_type="combat", token=True,
        steps=[F.Step(op="gain_shield", amount=2, target=SELF,
                      condition={"shikigami_active": 100109})])
    db.shikigami[100109] = F.shiki(100109)
    g = make_game()
    pa, _pb = F.battle_setup(g)
    card = F.give(g, 0, cid)
    cdef = db.cards[cid]
    assert g.combat_card_stats(cdef.effects, card, pa.shikigami[0], pa) == (0, 0)
    g.apply({"op": "play_card", "uid": card.uid})
    assert pa.shikigami[0].shield == 0
    pa.shikigami[1].id = 100109
    pa.shikigami[1].level = 1
    play(g, 0, cid)
    assert pa.shikigami[0].shield == 2
