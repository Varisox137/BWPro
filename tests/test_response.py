"""响应机制主题测试：响应插入使用/延迟触发/伤害上限/激怒与尘缚之阵/进场时形态效果
（原 test_response_forms.py）+ 使用手牌前时机与无效化/transform/动态费用（原 test_before_card_play.py）。

对应 rules.md 第二章响应备注 响应战斗牌锚点、docs/rules.md 卡牌使用事件流程（会、援护、
尘刀、古尘之盾、不动如山、森罗之阵、古尘之壁、尘缚之阵、见切、风符·瞬响应等卡面）。
测试辅助卡使用衍生号段（51+）；角色位约定：
0=白狼位（100101 3/4）、1=兵俑位（100102 1/6）、2=妖刀姬位（100103 2/6）、3=一目连位（100104 2/5）。

响应测试通用结构：A 回合内 debug_move 己方式神进战斗区 + give 响应牌，
end_turn 到 B 回合后 B 出击（3/4 攻击者）→ on_before_assault（即时时机）插入结算 A 的响应。
注意：敌方战斗区式神会在其己方回合开始退回，需"敌方战斗区有人"的场景在敌方回合内 debug_move。
"""
import pytest

from core.engine import IllegalAction
from core.model import Ref
from tests import factories as F
from tests.factories import give, move, pass_turns, play

T = F.T

BAI, BAI_IDX = 100101, 0     # 白狼位 3/4
BING, BING_IDX = 100102, 1   # 兵俑位 1/6
YAO, YAO_IDX = 100103, 2     # 妖刀姬位 2/6
LIAN, LIAN_IDX = 100104, 3   # 一目连位 2/5

JIE_QIE = 10010351   # 见切：响应战斗牌 +1 力量 + 免疫战斗伤害
SHUN = 10010451      # 风符·瞬：响应形态 6/9
DUN = 10010251       # 古尘之盾：响应 +5 甲
YUAN_HU = 10010151   # 援护：响应打白狼力量值
HUI = 10010152       # 会：延迟 8 伤
CHEN_DAO = 10010252  # 尘刀：护甲快照战力
SEN_LUO = 10010253   # 森罗之阵：伤害上限
BU_DONG = 10010254   # 不动如山：进场进战斗区 + 回合开始加攻
BI = 10010255        # 古尘之壁：按护甲强化其他式神生命
FU = 10010256        # 尘缚之阵：激怒 + 战斗区锁定
CC = 10010257        # 兵俑战斗牌（锁定测试用）
SUMMON_DEF = 10010399  # 召唤物定义
SUMMON = 10010153    # 召唤法术（锁定测试用）


# ==========================================================================
# 响应插入使用 / 形态进场效果（原 test_response_forms.py）
# ==========================================================================

# ---------- 卡牌构造 ----------

def _jie_qie(db, cid=JIE_QIE):
    db.cards[cid] = F.card(
        cid, shikigami=YAO, card_type="combat", cost=1, level=1,
        keywords=["trigger"], token=True,
        when="on_before_assault",
        block_kw={"condition": {"victim_shikigami": YAO}},
        steps=[F.Step(op="buff_power", amount=1, target=T(kind="self")),
               F.Step(op="battle_immunity", target=T(kind="self"))])
    return cid


def _shun(db, cid=SHUN):
    db.cards[cid] = F.card(
        cid, shikigami=LIAN, card_type="form", level=2,
        form_power=6, form_health=9, keywords=["fast", "trigger"], token=True,
        when="on_before_assault",
        block_kw={"condition": {"victim_shikigami": LIAN}})
    return cid


def _dun(db, cid=DUN):
    db.cards[cid] = F.card(
        cid, shikigami=BING, cost=1, level=1, keywords=["trigger"], token=True,
        target=T(kind="choose", pool="friendly_shikigami"),
        when="on_before_assault",
        block_kw={"condition": {"victim_shikigami": BING}},
        steps=[F.Step(op="gain_shield", amount=5)])
    return cid


def _yuan_hu(db, cid=YUAN_HU):
    db.cards[cid] = F.card(
        cid, shikigami=BAI, cost=1, level=2, keywords=["trigger"], token=True,
        when="on_before_assault",
        block_kw={"condition": {"victim_side": "friendly", "victim_kind": "shikigami",
                                "victim_not_shikigami": BAI}},
        steps=[F.Step(op="damage", amount={"power_of": "source"},
                      target=T(kind="all", pool="enemy_combat"))])
    return cid


def _hui(db, cid=HUI):
    db.cards[cid] = F.card(
        cid, shikigami=BAI, cost=1, level=2, token=True,
        target=T(kind="choose", pool="enemy_shikigami"),
        steps=[F.Step(op="delay_grant", when="on_turn_start",
                      condition={"player": "self"},
                      steps=[{"op": "damage", "amount": 8}])])
    return cid


def _chen_dao(db, cid=CHEN_DAO):
    db.cards[cid] = F.card(
        cid, shikigami=BING, card_type="combat", cost=1, level=1, token=True,
        steps=[F.Step(op="buff_power", amount={"shield_of": "self"}, target=T(kind="self"))])
    return cid


def _sen_luo(db, cid=SEN_LUO):
    db.cards[cid] = F.card(
        cid, shikigami=BING, card_type="form", level=2,
        form_power=4, form_health=7, token=True,
        steps=[F.Step(op="gain_shield", amount=2, target=T(kind="self"))],
        abilities=[
            # 两段式（裁决(4)）：①贯通伤害在伤害开始时挂"护甲计算前1 改 0"分段保护
            F.EffectBlock(
                when="on_damage_start",
                condition={"victim_shikigami": "self", "piercing": True},
                steps=[F.Step(op="cap_damage", to="zero_pre_shield")]),
            # ②护甲计算前1：有护甲且伤害>护甲则改为护甲值
            F.EffectBlock(
                when="on_pre_shield_1", condition={"victim_shikigami": "self"},
                steps=[F.Step(op="cap_damage", to="shield")])])
    return cid


def _bu_dong(db, cid=BU_DONG):
    db.cards[cid] = F.card(
        cid, shikigami=BING, card_type="form", level=2,
        form_power=1, form_health=9, token=True,
        steps=[F.Step(op="enter_combat", target=T(kind="self"))],
        abilities=[F.EffectBlock(
            when="on_turn_start",
            condition={"player": "self", "shikigami_in_combat": BING},
            steps=[F.Step(op="buff_power", amount=3, perm=True, target=T(kind="self"))])])
    return cid


def _bi(db, cid=BI):
    db.cards[cid] = F.card(
        cid, shikigami=BING, card_type="form", level=3,
        form_power=5, form_health=10, token=True,
        steps=[F.Step(op="buff_health", amount={"shield_of": "source"},
                      target=T(kind="all", pool="friendly_others"))])
    return cid


def _fu(db, cid=FU):
    db.cards[cid] = F.card(
        cid, shikigami=BING, card_type="form", level=3,
        form_power=5, form_health=9, tags=["combat_lock", "destroy_immune"], token=True,
        target=T(kind="choose", pool="enemy_shikigami"),
        steps=[F.Step(op="grant_keyword", keyword="enraged")])
    return cid


def _summon_card(db):
    db.shikigami[SUMMON_DEF] = F.shiki(SUMMON_DEF, kind="summon", power=0, health=3)
    db.cards[SUMMON] = F.card(SUMMON, shikigami=BAI, token=True,
                              steps=[F.Step(op="summon", shikigami=SUMMON_DEF)])


# ---------- 通用辅助 ----------

def _set_shield(g, pi, idx, value):
    g.apply({"op": "debug_set_stat",
             "args": {"target": {"player": pi, "shikigami": idx}, "key": "shield", "value": value}})


# ---------- 1/2. 见切（响应战斗牌插入使用） ----------

def test_jieqie_response_insert(db, make_game):
    """见切响应：妖刀姬被出击时自动使用——+1 战力、免疫战斗伤害、反击照常；
    加成持续到被插入的战斗结束后核销；牌入墓地；只占一张响应名额。"""
    _jie_qie(db)
    g = make_game()
    a, b = g.state.players
    a.shikigami[YAO_IDX].level = 1
    move(g, 0, YAO_IDX)                 # 妖刀姬 2/6 进战斗区
    give(g, 0, JIE_QIE)
    g.apply({"op": "end_turn"})
    g.apply({"op": "assault", "index": 0})   # B0 3/4 出击
    yao, atk = a.shikigami[YAO_IDX], b.shikigami[0]
    assert yao.health == 6               # 免疫战斗伤害
    assert atk.health == 1               # 反击 2+1=3
    assert yao.eff_power == 2            # 战力随被插入的战斗结束核销
    assert a.orb == 0                    # 响应付 1 火（A 首回合留 1 火）
    assert not any(c.id == JIE_QIE for c in a.hand)
    assert any(c.id == JIE_QIE for c in a.graveyard)
    assert g.history.count("on_trigger") == 1
    assert g.history.count("on_card_played") == 1


@pytest.mark.parametrize("awakened", [False, True], ids=["fast", "cost_zero"])
def test_card_aura_turn_boundary_response_cost(real_game, awakened):
    """卡牌光环在所属回合结束失效：妖刀姬的见切在敌方回合恢复 1 费并正常响应。"""
    g = real_game([100123, 100106, 100101, 100102])
    pa, pb = F.battle_setup(g, {0: 3 if awakened else 1})
    if awakened:
        play(g, 0, 10012308)
    g.apply({"op": "assault", "index": 0})  # 伤害 B 牌手，登记 fast / cost_zero 光环
    assert any(a["shikigami"] == 100123 and a.get("cost_zero") == awakened
               for a in pa.card_auras)
    card = give(g, 0, 10012302)
    assert g._effective_cost(pa, g.db.cards[card.id], card) == 0
    pa.orb = 1
    g.apply({"op": "end_turn"})
    assert g._effective_cost(pa, g.db.cards[card.id], card) == 1
    g.apply({"op": "assault", "index": 0})
    assert pa.orb == 0
    assert pa.shikigami[0].health == pa.shikigami[0].max_health  # 免疫战斗伤害
    assert card in pa.graveyard
    assert pb.shikigami[0].defeated  # +1 力量反击正常结算


def test_jieqie_active_play(db, make_game):
    """见切主动使用：正常战斗牌流程（回归防呆）。"""
    _jie_qie(db)
    g = make_game()
    a, b = g.state.players
    a.shikigami[YAO_IDX].level = 1
    b.shield = 0
    play(g, 0, JIE_QIE)
    yao = a.shikigami[YAO_IDX]
    assert b.health == 27                # 2+1=3 直击牌手
    assert a.combat_index == YAO_IDX
    assert yao.eff_power == 2            # 战力战后清除
    assert any(c.id == JIE_QIE for c in a.graveyard)


def test_response_combat_non_attack_timing_keeps_boost(db, make_game):
    """不夜之舞（全卡盘点）：仅非响应方式使用战斗牌才获得并移除出击加成——
    非"（被）攻击时"时机的响应战斗牌（发起新战斗管线）不消耗出击加成。"""
    FLAG = 10010191      # 假不夜之舞旗标
    RESP = 10010192      # 假偷袭型响应战斗牌（非攻击时机）
    db.cards[FLAG] = F.card(FLAG, shikigami=BING, token=True,
                            steps=[F.Step(op="boost_on_combat_card")])
    db.cards[RESP] = F.card(RESP, shikigami=BING, card_type="combat", cost=1, level=1,
                            keywords=["trigger"], token=True,
                            when="on_shikigami_defeated",
                            block_kw={"condition": {"victim_side": "enemy"}})
    g = make_game()
    a, b = g.state.players
    a.shikigami[BAI_IDX].level = 1
    pass_turns(g, 1)                     # 换 B 回合
    b.orb = 9
    b.shikigami[BING_IDX].level = 1
    play(g, 1, FLAG)                     # B 登记"战斗牌消耗鼓舞"旗标
    give(g, 1, RESP)
    b.assault_boosts = [{"power": 2, "shield": 0}]
    move(g, 1, BAI_IDX)                  # B0 3/4 入战斗区
    pass_turns(g, 1)                     # 换 A 回合
    a.shikigami[BAI_IDX].health = 3      # 反击即气绝
    g.apply({"op": "assault", "index": 0})   # A0 出击：被反击气绝 → B 响应触发
    assert a.shikigami[BAI_IDX].defeated
    assert any(c.id == RESP for c in b.graveyard)   # 响应战斗牌已使用
    assert a.health == 29                             # B 兵俑 1 力量直击（未获 +2）
    assert [(boost["power"], boost["shield"]) for boost in b.assault_boosts] == [(2, 0)]  # 响应使用不消耗出击加成


# ---------- 3. 风符·瞬（响应形态牌插入使用） ----------

def test_response_form_attach_insert(db, make_game):
    """风符·瞬响应：一目连被攻击时立即结附 6/9——受 3 余 6，反击 6 击杀攻击者；
    瞬发响应免费（0 火可触发）。"""
    _shun(db)
    g = make_game()
    a, b = g.state.players
    s = a.shikigami[LIAN_IDX]
    s.level = 2
    move(g, 0, LIAN_IDX)                # 一目连 2/5 进战斗区
    give(g, 0, SHUN)
    g.apply({"op": "end_turn"})
    a.orb = 0                            # 瞬发：本半回合第一张免费
    g.apply({"op": "assault", "index": 0})
    assert s.form is not None and s.form.id == SHUN
    assert s.health == 6                 # 9 - 3
    assert b.shikigami[0].defeated       # 反击 6
    assert not any(c.id == SHUN for c in a.hand)


# ---------- 4. 古尘之盾（choose 自动选目标） ----------

def test_dun_response_shield_before_damage(db, make_game):
    """古尘之盾响应：兵俑被攻击时 +5 护甲先于伤害结算；choose 自动选择被攻击者。"""
    _dun(db)
    g = make_game()
    a, b = g.state.players
    a.shikigami[BING_IDX].level = 1
    move(g, 0, BING_IDX)                # 兵俑 1/6 进战斗区
    give(g, 0, DUN)
    g.apply({"op": "end_turn"})
    g.apply({"op": "assault", "index": 0})
    bing, atk = a.shikigami[BING_IDX], b.shikigami[0]
    assert bing.shield == 2              # 5 - 3
    assert bing.health == 6              # 护甲全吸收
    assert atk.health == 3               # 反击 1
    assert any(c.id == DUN for c in a.graveyard)


# ---------- 5. 援护（_not_shikigami / power_of 动态数值） ----------

def test_yuanhu_response_hits_attacker(db, make_game):
    """援护响应：己方其他式神被攻击时，对攻击者造成白狼力量值伤害（战斗继续）。"""
    _yuan_hu(db)
    g = make_game()
    a, b = g.state.players
    a.shikigami[BAI_IDX].level = 2
    a.shikigami[BING_IDX].level = 1
    move(g, 0, BING_IDX)                # 兵俑进战斗区，白狼留准备区
    give(g, 0, YUAN_HU)
    g.apply({"op": "end_turn"})
    g.apply({"op": "assault", "index": 0})
    atk, bing = b.shikigami[0], a.shikigami[BING_IDX]
    assert atk.defeated                  # 援护 3 + 反击 1
    assert bing.health == 3              # 受攻击 3
    assert any(c.id == YUAN_HU for c in a.graveyard)


def test_yuanhu_response_kill_aborts_battle(db, make_game):
    """援护直接击杀攻击者：战斗中止，被攻击者无伤。"""
    _yuan_hu(db)
    g = make_game()
    a, b = g.state.players
    a.shikigami[BAI_IDX].level = 2
    a.shikigami[BING_IDX].level = 1
    move(g, 0, BING_IDX)
    give(g, 0, YUAN_HU)
    g.apply({"op": "end_turn"})
    atk = b.shikigami[0]
    g.apply({"op": "debug_set_stat", "args": {
        "target": {"player": 1, "shikigami": 0}, "key": "health", "value": 2}})
    g.apply({"op": "assault", "index": 0})
    assert atk.defeated                  # 援护 3 直接击杀
    assert a.shikigami[BING_IDX].health == 6   # 战斗中止，未受攻击


def test_response_victim_not_shikigami_filter(db, make_game):
    """白狼自己被攻击时不触发（victim_not_shikigami）。"""
    _yuan_hu(db)
    g = make_game()
    a, b = g.state.players
    a.shikigami[BAI_IDX].level = 2
    move(g, 0, BAI_IDX)                 # 白狼自己进战斗区
    give(g, 0, YUAN_HU)
    g.apply({"op": "end_turn"})
    g.apply({"op": "assault", "index": 0})
    assert a.shikigami[BAI_IDX].health == 1    # 4 - 3，援护未触发
    assert b.shikigami[0].health == 1          # 反击 3
    assert "on_trigger" not in g.history
    assert any(c.id == YUAN_HU for c in a.hand)


def test_response_card_active_play(db, make_game):
    """援护主动使用：对敌方战斗区式神造成白狼力量值伤害。"""
    _yuan_hu(db)
    g = make_game()
    a, b = g.state.players
    a.shikigami[BAI_IDX].level = 2
    move(g, 1, 0)                       # A 回合内敌方战斗区驻留
    play(g, 0, YUAN_HU)
    assert b.shikigami[0].health == 1    # 4 - 3


# ---------- 7. 会（延迟触发） ----------

def test_delay_grant_turn_start_damage(db, make_game):
    """会：指定敌方式神，下个己方回合开始造成 8 点；触发后条目移除不二次触发。"""
    _hui(db)
    g = make_game()
    a, b = g.state.players
    a.shikigami[BAI_IDX].level = 2
    play(g, 0, HUI, target=Ref(player=1, shikigami=0))
    assert len(a.shikigami[BAI_IDX].delayed) == 1
    pass_turns(g, 2)                          # B 回合 → A 第 2 回合开始触发
    assert b.shikigami[0].defeated       # 8 伤击杀 4 血
    assert a.shikigami[BAI_IDX].delayed == []
    pass_turns(g, 2)                          # 再过一轮：不二次触发（无异常）


def test_delay_grant_cleared_on_defeat(db, make_game):
    """白狼先气绝：延迟能力消失，不触发。"""
    _hui(db)
    g = make_game()
    a, b = g.state.players
    a.shikigami[BAI_IDX].level = 2
    play(g, 0, HUI, target=Ref(player=1, shikigami=0))
    g.deal_to_shikigami(Ref(player=0, shikigami=BAI_IDX), 99, None)
    g._drain_queue()
    assert a.shikigami[BAI_IDX].defeated
    assert a.shikigami[BAI_IDX].delayed == []
    pass_turns(g, 2)
    assert b.shikigami[0].health == 4    # 无伤


def test_hui_target_already_defeated_no_error(db, make_game):
    """目标已气绝：触发时无伤且不报错；条目照常消耗。"""
    _hui(db)
    g = make_game()
    a, b = g.state.players
    a.shikigami[BAI_IDX].level = 2
    play(g, 0, HUI, target=Ref(player=1, shikigami=0))
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 99, None)
    g._drain_queue()
    assert b.shikigami[0].defeated
    pass_turns(g, 2)                          # 触发但目标气绝：无伤不报错
    assert a.shikigami[BAI_IDX].delayed == []


def test_hui_delayed_damage_inherits_piercing_lifesteal(db, make_game):
    """会（裁决(1)）：延时 8 伤 = 白狼造成的非战斗伤害——白狼持[贯通]时贯通溢出
    传导牌手、持[吸血]时按其伤害恢复牌手生命（来源式神关键字通道）。"""
    _hui(db)
    g = make_game()
    a, b = g.state.players
    a.shikigami[BAI_IDX].level = 2
    bai = a.shikigami[BAI_IDX]
    bai.keywords.extend(["piercing", "lifesteal"])
    b.shield = 0
    a.health = 20
    play(g, 0, HUI, target=Ref(player=1, shikigami=0))
    pass_turns(g, 2)                          # A 第 2 回合开始触发：8 伤贯通
    assert b.shikigami[0].defeated       # 4 命全吃仍击杀
    assert b.health == 26                # 贯通溢出 4 传导牌手
    assert a.health == 28                # 吸血：两段各按实际伤害恢复（4+4）


def test_hui_delayed_damage_not_spell(db, make_game):
    """会（裁决(1)）：延时伤害不是法术伤害（kind=effect——延时能力 ctx 无来源卡牌）
    ——"你的法术牌获得[吸血]"类卡牌光环（猩红之月型）不享用。"""
    _hui(db)
    g = make_game()
    a, b = g.state.players
    a.shikigami[BAI_IDX].level = 2
    b.shield = 0
    a.health = 20
    a.card_auras.append({"shikigami": None, "card_type": "spell", "card_id": None,
                         "tag": None, "keywords": ["lifesteal"], "cost_zero": False,
                         "power": 0, "shield": 0, "turn": None, "scope": "game"})
    play(g, 0, HUI, target=Ref(player=1, shikigami=0))
    pass_turns(g, 2)
    assert b.shikigami[0].defeated       # 8 伤击杀 4 血（无贯通不溢出）
    assert b.health == 30
    assert a.health == 20                # 非法术伤害：法术牌[吸血]光环不生效


# ---------- 8. 尘刀（护甲快照战力） ----------

def test_chendao_power_snapshot(db, make_game):
    """尘刀：按打出瞬间护甲获得战力（3 甲 → 战力 +3，总 4 力量直击）。"""
    _chen_dao(db)
    g = make_game()
    a, b = g.state.players
    a.shikigami[BING_IDX].level = 1
    b.shield = 0
    _set_shield(g, 0, BING_IDX, 3)
    play(g, 0, CHEN_DAO)
    bing = a.shikigami[BING_IDX]
    assert b.health == 26                # 1+3=4 直击牌手
    assert bing.combat_power == 0        # 战力战后清除
    assert bing.shield == 3              # 护甲保留


# ---------- 9. 森罗之阵（伤害上限） ----------

def test_senluo_damage_cap(db, make_game):
    """森罗之阵：进场 +2 甲；有护甲时至多受到等于护甲值的伤害。"""
    _sen_luo(db)
    g = make_game()
    a = g.state.players[0]
    a.shikigami[BING_IDX].level = 2
    play(g, 0, SEN_LUO)
    bing = a.shikigami[BING_IDX]
    assert bing.shield == 2              # 进场 +2 甲
    assert bing.health == 7              # 形态 4/7
    _set_shield(g, 0, BING_IDX, 5)
    g.deal_to_shikigami(Ref(player=0, shikigami=BING_IDX), 8, None)
    g._drain_queue()
    assert bing.shield == 0              # 8 → 截为 5，护甲全吸收
    assert bing.health == 7
    g.deal_to_shikigami(Ref(player=0, shikigami=BING_IDX), 4, None)
    g._drain_queue()
    assert bing.health == 3              # 0 甲：全额
    _set_shield(g, 0, BING_IDX, 5)
    g.deal_to_shikigami(Ref(player=0, shikigami=BING_IDX), 3, None)
    g._drain_queue()
    assert bing.shield == 2              # 3 < 5 不截
    assert bing.health == 3


def test_senluo_piercing_segmented_guard(db, make_game):
    """森罗之阵两段式（裁决(4) 测试例）：7 攻[暴击][贯通]攻击 1 生命 2 护甲的
    兵俑-森罗之阵——贯通修正先扣护甲（7-2=5）→ 提前"扣减生命前"系列[暴击]翻倍（10）
    → 贯通分配（命中兵俑 1 / 溢出 9 给牌手）→"护甲计算前1"分段保护把命中兵俑的
    1 改为 0：牌手受 9 点贯通溢出、兵俑 1 生命 0 护甲存活（仅保护兵俑不拦截溢出）。"""
    _sen_luo(db)
    g = make_game()
    a, b = g.state.players
    a.shikigami[BING_IDX].level = 2
    play(g, 0, SEN_LUO)                    # 兵俑形态 4/7，进场 +2 甲
    bing = a.shikigami[BING_IDX]
    bing.health = 1                        # 1 生命 2 护甲
    atk = b.shikigami[BAI_IDX]             # B 白狼位 3/4
    atk.level = 1
    atk.temp_power = 4                     # 7 攻
    atk.keywords.extend(["critical", "piercing"])
    move(g, 0, BING_IDX)                   # 兵俑驻守战斗区
    pass_turns(g, 1)                       # 换 B 回合出击
    g.apply({"op": "assault", "index": BAI_IDX})
    assert bing.health == 1 and bing.shield == 0 and not bing.defeated
    assert a.health == 21                  # 贯通溢出 9（翻倍后口径分配）


# ---------- 10. 不动如山（进场进战斗区 + 回合开始加攻） ----------

def test_budong_enter_combat_and_power_gain(db, make_game):
    """不动如山：进场移入战斗区；己方回合开始（on_turn_start 早于延时移回执行）
    在战斗区则 +3 永久力量；退回后不加；再进战斗区下轮再 +3（累加）。"""
    _bu_dong(db)
    g = make_game()
    a = g.state.players[0]
    a.shikigami[BING_IDX].level = 2
    play(g, 0, BU_DONG)
    bing = a.shikigami[BING_IDX]
    assert a.combat_index == BING_IDX    # 进场移入战斗区
    assert bing.eff_power == 1           # 形态 1/9
    pass_turns(g, 2)                          # A 第 2 回合开始：仍在战斗区 → +3
    assert bing.eff_power == 4
    assert a.combat_index is None        # 同回合开始阶段晚些时候退回
    pass_turns(g, 2)                          # A 第 3 回合开始：不在战斗区 → 不加
    assert bing.eff_power == 4
    move(g, 0, BING_IDX)                # 再进战斗区
    pass_turns(g, 2)                          # A 第 4 回合开始：再 +3（累加）
    assert bing.eff_power == 7


# ---------- 11. 古尘之壁（friendly_others / shield_of） ----------

def test_buff_health_amount_shield_of_source(db, make_game):
    """古尘之壁：进场时按兵俑护甲使其余己方式神 +生命/生命上限，兵俑自身不变。"""
    _bi(db)
    g = make_game()
    a = g.state.players[0]
    for i in (YAO_IDX, LIAN_IDX):
        a.shikigami[i].level = 1         # 0 号位开局自动 1 级
    a.shikigami[BING_IDX].level = 3
    _set_shield(g, 0, BING_IDX, 3)
    play(g, 0, BI)
    bing = a.shikigami[BING_IDX]
    assert a.shikigami[BAI_IDX].max_health == 7 and a.shikigami[BAI_IDX].health == 7   # 4+3
    assert a.shikigami[YAO_IDX].max_health == 9 and a.shikigami[YAO_IDX].health == 9   # 6+3
    assert a.shikigami[LIAN_IDX].max_health == 8 and a.shikigami[LIAN_IDX].health == 8  # 5+3
    assert bing.max_health == 10         # 兵俑自身不变（形态 5/10）


def test_buff_health_temp_cleared_on_defeat(db, make_game):
    """古尘之壁"获得x生命"非永久：上限增益气绝时清除（维护者答复(1)）。"""
    _bi(db)
    g = make_game()
    a = g.state.players[0]
    a.shikigami[BING_IDX].level = 3
    _set_shield(g, 0, BING_IDX, 3)
    play(g, 0, BI)
    bai = a.shikigami[BAI_IDX]
    assert bai.max_health == 7 and bai.temp_health == 3
    bai.health = 0
    g.check_defeated(Ref(player=0, shikigami=BAI_IDX))   # 气绝：临时上限清除
    assert bai.temp_health == 0 and bai.max_health == 4


def test_buff_health_not_a_heal_event(db, make_game):
    """古尘之壁"获得x生命"不算治疗：不走 heal 事件、不触发"恢复生命时"能力。"""
    _bi(db)
    db.cards[10010154] = F.card(           # 监听形态：任何治疗事件计数
        10010154, shikigami=BAI, card_type="form", level=1,
        form_power=3, form_health=4, token=True,
        abilities=[F.block(F.Step(op="bump_ext", key="heals", target=T(kind="self")),
                           when="on_heal")])
    db.cards[10010155] = F.card(           # 普通治疗牌（对照组）
        10010155, shikigami=BAI, token=True,
        steps=[F.Step(op="heal", amount=1, target=T(kind="self"))])
    g = make_game()
    a = g.state.players[0]
    a.orb = 9
    a.shikigami[BING_IDX].level = 3
    _set_shield(g, 0, BING_IDX, 3)
    play(g, 0, 10010154)                   # 白狼位结附监听形态
    play(g, 0, BI)                         # 上限增益伴随的生命上调不触发 on_heal
    bai = a.shikigami[BAI_IDX]
    assert bai.ext.get("heals", 0) == 0
    bai.health -= 2
    play(g, 0, 10010155)                   # 真实治疗触发 on_heal
    assert bai.ext["heals"] == 1


# ---------- 12. 尘缚之阵（激怒 + 战斗区锁定） ----------

def test_enraged_assault_restriction(db, make_game):
    """激怒：被激怒者可出击时其他式神不能出击；被激怒者出击后激怒移除、限制解除。"""
    _fu(db)
    g = make_game()
    a, b = g.state.players
    a.shikigami[BING_IDX].level = 3
    b.shikigami[BING_IDX].level = 1
    play(g, 0, FU, target=Ref(player=1, shikigami=BING_IDX))
    assert g._has_keyword(b.shikigami[BING_IDX], "enraged")
    g.apply({"op": "end_turn"})
    with pytest.raises(IllegalAction):
        g.apply({"op": "assault", "index": 0})      # B0 无激怒：不能出击
    g.apply({"op": "assault", "index": BING_IDX})   # 被激怒者可以
    assert not g._has_keyword(b.shikigami[BING_IDX], "enraged")  # 战斗流程中移除
    assert a.health == 29                            # B1 1 力量直击
    pass_turns(g, 2)
    g.apply({"op": "assault", "index": 0})          # 激怒移除后 B0 可出击
    assert a.health == 26


def test_fu_combat_zone_lock(db, make_game):
    """尘缚之阵锁定（兵俑在战斗区且敌方战斗区有式神）：召唤无效；
    敌方准备区式神不能发起无远程的战斗（出击/战斗牌）；远程可出击。"""
    _fu(db)
    _summon_card(db)
    db.cards[CC] = F.card(CC, shikigami=BING, card_type="combat", steps=[], token=True)
    g = make_game()
    a, b = g.state.players
    a.shikigami[BING_IDX].level = 3
    b.shikigami[BING_IDX].level = 1
    play(g, 0, FU, target=Ref(player=1, shikigami=BING_IDX))
    # 移除激怒，隔离尘缚锁定效果单独测试
    g.apply({"op": "debug_grant_keyword", "args": {
        "target": {"player": 1, "shikigami": BING_IDX}, "keyword": "enraged", "remove": True}})
    move(g, 0, BING_IDX)                # 兵俑进战斗区
    g.apply({"op": "end_turn"})
    move(g, 1, 0)                       # B 战斗区驻留 → 锁定成立
    assert g._combat_zone_locked(1)
    # 召唤召唤物的效果无效
    b.orb = 3
    n = len(b.shikigami)
    play(g, 1, SUMMON)
    assert len(b.shikigami) == n         # 未召唤
    assert b.combat_index == 0           # 驻留不变
    # 准备区式神不能发起无远程的战斗
    with pytest.raises(IllegalAction):
        g.apply({"op": "assault", "index": BING_IDX})
    with pytest.raises(IllegalAction):
        g.apply({"op": "play_card", "uid": give(g, 1, CC).uid})
    # 具有远程则可以出击
    g.apply({"op": "debug_grant_keyword", "args": {
        "target": {"player": 1, "shikigami": BING_IDX}, "keyword": "remote"}})
    g.apply({"op": "assault", "index": BING_IDX})
    assert a.shikigami[BING_IDX].health == 8   # 5/9 受 1（远程不受反击）


def test_fu_lock_inactive_when_bing_not_in_combat(db, make_game):
    """兵俑不在战斗区：锁定不生效，敌方准备区式神可正常出击。"""
    _fu(db)
    g = make_game()
    a, b = g.state.players
    a.shikigami[BING_IDX].level = 3
    b.shikigami[BING_IDX].level = 1
    play(g, 0, FU, target=Ref(player=1, shikigami=BING_IDX))
    g.apply({"op": "debug_grant_keyword", "args": {
        "target": {"player": 1, "shikigami": BING_IDX}, "keyword": "enraged", "remove": True}})
    # 兵俑留在准备区
    g.apply({"op": "end_turn"})
    move(g, 1, 0)                       # B 战斗区有人但兵俑不在战斗区
    assert not g._combat_zone_locked(1)
    g.apply({"op": "assault", "index": BING_IDX})   # 不报错
    assert a.health == 29


def test_fu_lock_blocks_response_combat_swap(db, make_game):
    """尘缚之阵：响应战斗牌插入使用会替换被锁定的战斗区式神 → 该响应不可用
    （不支付费用、不占响应名额、不触发）；若所属式神本就在战斗区则不受限。"""
    _fu(db)
    # 响应战斗牌：一目连被攻击时妖刀姬插入使用（移入战斗区会替换一目连）
    db.cards[10010352] = F.card(
        10010352, shikigami=YAO, card_type="combat", cost=1, level=1,
        keywords=["trigger"], token=True,
        when="on_before_assault",
        block_kw={"condition": {"victim_shikigami": LIAN}},
        steps=[F.Step(op="buff_power", amount=1, target=T(kind="self"))])
    g = make_game()
    a, b = g.state.players
    a.shikigami[BING_IDX].level = 3
    b.shikigami[BING_IDX].level = 1
    b.shikigami[YAO_IDX].level = 1
    b.shikigami[LIAN_IDX].level = 1
    play(g, 0, FU, target=Ref(player=1, shikigami=BING_IDX))
    g.apply({"op": "end_turn"})
    move(g, 1, LIAN_IDX)                # B 战斗区驻留一目连
    card = give(g, 1, 10010352)
    b.orb = 3
    g.apply({"op": "end_turn"})          # 回到 A 回合（兵俑已退回准备区）
    g.apply({"op": "assault", "index": BING_IDX})  # 兵俑出击重进战斗区 → 锁定时成立
    assert card in b.hand                # 响应受锁定不可用，未触发
    assert b.orb == 3                    # 未支付费用
    assert b.shikigami[LIAN_IDX].defeated  # 战斗仍命中原驻留者一目连（5 攻 vs 5 血）


# ---------- 13. 尘缚之阵：免疫直接消灭 ----------

DESTROY_SPELL = 10010154  # 直接消灭法术（测试用）


def _destroy_spell(db):
    db.cards[DESTROY_SPELL] = F.card(
        DESTROY_SPELL, shikigami=BAI, level=1, token=True,
        target=T(kind="choose", pool="enemy_shikigami"),
        steps=[F.Step(op="destroy")])


def test_fu_destroy_immune_in_combat(db, make_game):
    """尘缚之阵：兵俑在战斗区时免疫直接消灭效果；退回准备区后不再免疫。"""
    _fu(db)
    _destroy_spell(db)
    g = make_game()
    a, b = g.state.players
    a.shikigami[BING_IDX].level = 3
    b.shikigami[BING_IDX].level = 1      # 激怒目标须在场（等级 >= 1）
    b.shikigami[BAI_IDX].level = 1
    play(g, 0, FU, target=Ref(player=1, shikigami=BING_IDX))
    bing = a.shikigami[BING_IDX]
    move(g, 0, BING_IDX)                # 兵俑进战斗区
    g.apply({"op": "end_turn"})
    b.orb = 3
    play(g, 1, DESTROY_SPELL, target=Ref(player=0, shikigami=BING_IDX))
    assert not bing.defeated and bing.health == 9   # 免疫直接消灭（形态 5/9）
    g.apply({"op": "end_turn"})
    move(g, 0, YAO_IDX)                 # 换人：兵俑退回准备区
    g.apply({"op": "end_turn"})
    b.orb = 3
    play(g, 1, DESTROY_SPELL, target=Ref(player=0, shikigami=BING_IDX))
    assert bing.defeated                 # 不在战斗区：不再免疫


# ==========================================================================
# 使用手牌前时机与无效化 / transform / 动态费用（原 test_before_card_play.py）
# ==========================================================================
#
# 出牌流程在合法性检查与支付之后、效果结算之前 emit on_before_card_play
# （即时时机，payload 含可变 nullified 标记）；手牌来源的使用在其前先发
# on_before_hand_play（全卡盘点(19)，两事件共享同一 nullified marker）；
# 无效化：跳过效果块、牌照常离手进墓地、费用/瞬发名额已付不退；
# 一次性"下一次敌方用牌前无效化"能力用 delay_grant(scope="turn", unique=True) 表达，
# 响应牌则直接把 effects.when 挂在 on_before_hand_play（仅手牌使用触发响应）。
# 0 号位（100101）为己方主体，1 号位（100102）为响应/对方用牌所属。

MAYIN = 10010151      # 魔音扰心（主动使用：登记一次性无效化延迟能力）
NULL_SPELL = 10010251  # 对方将被无效化的瞬发伤害牌
PLAIN_SPELL = 10010252  # 对方普通伤害牌
RESP = 10010253        # 魔音扰心（响应牌形态）
ALT = 10010154         # 吾即正义（transform）
ALT2 = 10010155        # 吾即正义（triggers + add_mod 路径）
DYN = 10010156         # 金风流羽（动态费用）
FEATHER = 10010157     # 黄金羽（tags 计数）


def _bcp_game(make_game):
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    pb.shikigami[1].level = 1        # 对方 100102 可用牌/响应
    return g, pa, pb


def _mayin(db):
    """魔音扰心·主动使用：给己方牌手登记一次性"下一次敌方用牌的使用前无效化"
    （bind="player" 牌手级，裁决③；[唯一]、本回合；
    已被响应无效化的使用不消耗——already_nullified 门控）。"""
    db.cards[MAYIN] = F.card(
        MAYIN, shikigami=100101, level=1, token=True,
        steps=[F.Step(op="delay_grant", when="on_before_card_play",
                      condition={"player": "opponent", "already_nullified": False},
                      bind="player", scope="turn", unique=True,
                      steps=[{"op": "nullify_card_play"}])])


def _enemy_spells(db):
    db.cards[NULL_SPELL] = F.card(
        NULL_SPELL, shikigami=100102, level=1, token=True, keywords=["fast"],
        steps=[F.Step(op="damage", amount=3, target=T(kind="all", pool="enemy_player"))])
    db.cards[PLAIN_SPELL] = F.card(
        PLAIN_SPELL, shikigami=100102, level=1, token=True,
        steps=[F.Step(op="damage", amount=2, target=T(kind="all", pool="enemy_player"))])


def _response(db, cid, sid=100102):
    """魔音扰心·响应牌：敌方用牌的"使用手牌前"（on_before_hand_play，比衍生能力的
    "使用前"早一个时机）必发，无效化之。"""
    db.cards[cid] = F.card(
        cid, shikigami=sid, level=1, cost=1, token=True,
        keywords=["trigger"], when="on_before_hand_play",
        block_kw={"condition": {"player": "opponent"}},
        steps=[F.Step(op="nullify_card_play")])


# ---------- 主动使用 → 一次性无效化 ----------

@pytest.mark.parametrize("card_type", ["spell", "combat", "form", "field"])
def test_card_leaves_hand_before_before_play_events(db, make_game, monkeypatch, card_type):
    """任何类型的使用都在两个“使用前”事件之前离手，并清理来源快照。"""
    cid = 10010150
    db.cards[cid] = F.card(
        cid, card_type=card_type, intensity=1 if card_type == "field" else None)
    game, player, _ = _bcp_game(make_game)
    card = give(game, 0, cid)
    seen = []
    original_emit = game.emit

    def record_emit(name, **payload):
        if name in ("on_before_hand_play", "on_before_card_play"):
            seen.append((name, payload["card"] in player.hand))
        elif name in ("on_card_move", "on_card_moved") and payload["uid"] == card.uid:
            seen.append((name, payload["from_zone"]))
        return original_emit(name, **payload)

    monkeypatch.setattr(game, "emit", record_emit)
    game.apply({"op": "play_card", "uid": card.uid})

    assert seen[:2] == [("on_before_hand_play", False), ("on_before_card_play", False)]
    if card_type in ("spell", "combat"):
        assert seen[2:] == [("on_card_move", "hand"), ("on_card_moved", "hand")]
    else:
        assert seen[2:] == []
    assert "_play_source_zone" not in card.mods


def test_nullify_proactive_delay_grant(db, make_game):
    """主动使用魔音扰心：下一次敌方用牌被无效化——费用/瞬发名额已付、牌离手进墓地、
    效果不结算、不产生该牌的 on_card_played；一次性延迟能力触发后移除。"""
    _mayin(db)
    _enemy_spells(db)
    g, pa, pb = _bcp_game(make_game)
    play(g, 0, MAYIN)
    assert len(pa.delayed) == 1               # 牌手级登记（bind="player"，裁决③）
    pass_turns(g, 1)                          # B 第 1 回合（鬼火 2）
    n_played = g.history.count("on_card_played")
    play(g, 1, NULL_SPELL)                    # 敌方瞬发牌 → 被无效化
    assert pa.delayed == []                   # 一次性：触发即移除
    assert pa.health == 30                    # 效果不结算
    assert pb.fast_used                       # 瞬发名额已付不退
    assert pb.orb == 2                        # 瞬发免费
    assert any(c.id == NULL_SPELL for c in pb.graveyard)  # 离手进墓地
    assert g.history.count("on_card_played") == n_played  # 该次使用事件终止结算
    play(g, 1, PLAIN_SPELL)                   # 第二张：不再无效化
    assert pa.health == 28
    assert pb.orb == 1


def test_turn_scope_grant_expires(db, make_game):
    """"本回合"无效化能力：未消耗时于己方回合开始清除；之后敌方用牌照常。"""
    _mayin(db)
    _enemy_spells(db)
    g, pa, pb = _bcp_game(make_game)
    play(g, 0, MAYIN)
    pass_turns(g, 2)                          # B 第 1 回合（未用牌）→ A 第 2 回合开始
    assert pa.delayed == []                   # scope="turn" 清除（牌手级同口径）
    pass_turns(g, 1)                          # B 第 2 回合
    play(g, 1, PLAIN_SPELL)
    assert pa.health == 28                    # 不再无效化


# ---------- 响应牌路径 ----------

def test_nullify_response_card(db, make_game):
    """响应牌魔音扰心：敌方回合用牌的使用手牌前必发——付响应费、牌进墓地、
    无效化该次使用（效果不结算）。"""
    _response(db, RESP)
    vic = 10010152
    db.cards[vic] = F.card(
        vic, shikigami=100101, level=1, token=True,
        steps=[F.Step(op="damage", amount=3, target=T(kind="all", pool="enemy_player"))])
    g, pa, pb = _bcp_game(make_game)
    pb.orb = 2                                # 留火响应
    give(g, 1, RESP)
    play(g, 0, vic)                           # A 用牌 → B 响应无效化
    assert pb.orb == 1                        # 响应费用照付
    assert any(c.id == RESP for c in pb.graveyard)
    assert "on_trigger" in g.history
    assert pb.health == 30 and pb.shield == 5  # A 的牌效果不结算（后手护甲也在）
    assert pa.orb == 8                        # A 的费用已付不退
    assert any(c.id == vic for c in pa.graveyard)


def test_nullify_response_only_on_hand_play(db, make_game):
    """响应仅"使用手牌前"触发（全卡盘点(19)）：敌方凭空自动使用（非手牌来源）不发出
    on_before_hand_play，魔音扰心响应不触发；随后的手牌使用照常触发。"""
    _response(db, RESP)
    auto = 10010153
    db.cards[auto] = F.card(
        auto, shikigami=100101, level=1, token=True,
        steps=[F.Step(op="damage", amount=3, target=T(kind="all", pool="enemy_player"))])
    db.shikigami[100101].ability = F.block(   # A 方凭空自动使用通道（回合开始能力）
        F.Step(op="auto_use", card_id=auto, target=T(kind="self")),
        when="on_turn_start", condition={"active": "self"})
    vic = 10010154
    db.cards[vic] = F.card(
        vic, shikigami=100101, level=1, token=True,
        steps=[F.Step(op="damage", amount=5, target=T(kind="all", pool="enemy_player"))])
    g, pa, pb = _bcp_game(make_game)
    pa.shikigami[0].level = 1
    pb.shield = 0
    pb.orb = 2                                # 留火响应
    give(g, 1, RESP)
    pass_turns(g, 2)                          # B 第 1 回合 → A 第 2 回合开始：凭空自动使用
    assert pb.health == 27                    # 凭空使用生效：响应未触发
    assert any(c.id == RESP for c in pb.hand)
    assert pb.orb == 2                        # 未付响应费
    play(g, 0, vic)                           # 手牌使用 → 响应触发无效化
    assert pb.health == 27
    assert pb.orb == 1                        # 响应费用照付
    assert any(c.id == RESP for c in pb.graveyard)


def test_nullify_delay_not_consumed_after_response(db, make_game):
    """已被响应无效化不消耗延迟能力（全卡盘点(19)）：响应挂"使用手牌前"（早一个时机）
    已无效化该次使用时，主动登记挂"使用前"的延迟能力以 already_nullified 门控不再消耗。"""
    _mayin(db)
    _enemy_spells(db)
    resp_a = 10010158
    _response(db, resp_a, sid=100101)         # A 方同型响应牌
    g, pa, pb = _bcp_game(make_game)
    play(g, 0, MAYIN)
    give(g, 0, resp_a)
    pass_turns(g, 1)                          # B 第 1 回合
    pa.orb = 9
    play(g, 1, PLAIN_SPELL)                   # 响应先无效化 → 延迟能力不消耗
    assert pa.health == 30
    assert len(pa.delayed) == 1
    play(g, 1, PLAIN_SPELL)                   # 第二张：无响应可用 → 延迟能力无效化
    assert pa.health == 30
    assert not pa.delayed


def test_delay_grant_unique_replaces(db, make_game):
    """[唯一]延迟能力（魔音扰心 delay_grant unique=True，全卡盘点(19)）：重复登记
    替换同 when 同来源卡的旧条目，不叠加。"""
    _mayin(db)
    g, pa, pb = _bcp_game(make_game)
    play(g, 0, MAYIN)
    play(g, 0, MAYIN)
    assert len(pa.delayed) == 1               # 牌手级 unique 同口径替换


def test_nullify_player_bound_survives_source_defeat(db, make_game):
    """牌手级延迟能力（裁决③）：魔音扰心主动登记在己方牌手身上，来源式神（妖琴师）
    气绝后延迟能力不清除，仍触发无效化敌方用牌。"""
    _mayin(db)
    _enemy_spells(db)
    g, pa, pb = _bcp_game(make_game)
    s = pa.shikigami[0]
    play(g, 0, MAYIN)
    assert len(pa.delayed) == 1
    pass_turns(g, 1)                          # B 第 1 回合
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 99, None)  # 来源式神气绝
    g._drain_queue()
    assert s.defeated
    assert len(pa.delayed) == 1               # 气绝不清除牌手级条目
    play(g, 1, PLAIN_SPELL)                   # 敌方用牌仍被无效化
    assert pa.health == 30
    assert not pa.delayed


# ---------- 吾即正义 transform ----------

def _justice(db, cid, **kw):
    kw.setdefault("keywords", ["fast"])
    db.cards[cid] = F.card(
        cid, shikigami=100101, level=1, cost=1, token=True,
        alt_remove_keywords=["fast"],
        steps=[F.Step(op="damage", amount=1, target=T(kind="all", pool="enemy_player"))],
        alt_effects=F.block(F.Step(op="damage", amount=5,
                                   target=T(kind="all", pool="enemy_player"))), **kw)


def test_transform_switches_to_alt_effects(db, make_game):
    """transformed 置位后：本局同名卡全部改用 alt_effects（含新生成的）、失去瞬发。"""
    _justice(db, ALT)
    g, pa, pb = _bcp_game(make_game)
    pb.shield = 0
    cdef = db.cards[ALT]
    inst = give(g, 0, ALT)
    assert g._effective_cost(pa, cdef, card=inst) == 0   # 瞬发免费
    pa.card_mods[ALT] = {"transformed": 1}               # 模拟 add_mod(to=persistent) 置位
    assert g._effective_cost(pa, cdef, card=inst) == 1   # 变为后失去瞬发
    g.apply({"op": "play_card", "uid": inst.uid})
    assert pb.health == 25                               # alt_effects 5 伤
    assert pa.orb == 8                                   # 费用照付
    inst2 = give(g, 0, ALT)                              # 新生成的同名卡同样变为
    g.apply({"op": "play_card", "uid": inst2.uid})
    assert pb.health == 20
    assert pa.orb == 7


def test_transform_via_triggers_add_mod(db, make_game):
    """计数触发用现有 triggers + add_mod(to=persistent) 表达：置位后改用 alt。"""
    _justice(db, ALT2, keywords=[])
    db.cards[ALT2].triggers = [F.EffectBlock(
        when="on_card_played",
        steps=[F.Step(op="add_mod", to="persistent", key="transformed",
                      amount=1, cap=1)])]
    g, pa, pb = _bcp_game(make_game)
    pb.shield = 0
    play(g, 0, ALT2)                           # 未变为：1 伤；触发器置位
    assert pb.health == 29
    assert pa.card_mods[ALT2]["transformed"] == 1
    play(g, 0, ALT2)                           # 已变为：5 伤
    assert pb.health == 24


# ---------- 金风流羽动态费用 / 黄金羽计数 ----------

def test_cost_zero_if_ext(db, make_game):
    """cost_zero_if: 对应 ext 键非 0 时费用为 0（本回合使用过黄金羽）。"""
    db.cards[DYN] = F.card(DYN, shikigami=100101, level=1, cost=1, token=True,
                           cost_zero_if={"ext": "feather_used_turn"}, steps=[])
    g, pa, pb = _bcp_game(make_game)
    play(g, 0, DYN)
    assert pa.orb == 8                          # 未使用过黄金羽：照付 1 费
    pa.ext["feather_used_turn"] = 1
    play(g, 0, DYN)
    assert pa.orb == 8                          # 动态费用：0 费


def test_tag_play_accounting_game_turn(db, make_game):
    """使用 tags 含 golden_feather 的牌：game/turn 两级计数；turn 键回合开始清除。"""
    db.cards[FEATHER] = F.card(FEATHER, shikigami=100101, level=1, cost=1,
                               token=True, tags=["golden_feather"], steps=[])
    g, pa, pb = _bcp_game(make_game)
    play(g, 0, FEATHER)
    play(g, 0, FEATHER)
    assert pa.ext["feather_used_game"] == 2
    assert pa.ext["feather_used_turn"] == 2
    pass_turns(g, 2)                            # A 第 2 回合开始
    assert "feather_used_turn" not in pa.ext    # turn 级键清除
    assert pa.ext["feather_used_game"] == 2     # game 级不清


# ==========================================================================
# 法术回响序列（spell_echo/spell_echo_recast，涅槃业火底层）
# ==========================================================================

ECHO_GRANT = 10010158  # 回响授予法术：sequence=[ECHO1, ECHO2]，once_key="nirvana"
ECHO1 = 10010159       # 回响序列第 1 张：打敌方牌手 2
ECHO2 = 10010160       # 回响序列第 2 张：打敌方牌手 3
TRIG_SPELL = 10010258  # 触发用空白法术（100102 的牌）


def _echo_setup(db):
    """回响测试数据：授予卡 + 序列两张打牌手法术 + 触发用空白法术。"""
    db.cards[ECHO1] = F.card(ECHO1, token=True,
                             steps=[F.dmg(2, T(kind="all", pool="enemy_player"))])
    db.cards[ECHO2] = F.card(ECHO2, token=True,
                             steps=[F.dmg(3, T(kind="all", pool="enemy_player"))])
    db.cards[ECHO_GRANT] = F.card(ECHO_GRANT, token=True, steps=[
        F.Step(op="spell_echo", sequence=[ECHO1, ECHO2], once_key="nirvana")])
    db.cards[TRIG_SPELL] = F.card(TRIG_SPELL, shikigami=100102, token=True, steps=[])


def test_spell_echo_sequence(db, make_game):
    """法术回响：持有者以外的式神从手牌使用法术 → 按序列依次凭空免费使用。"""
    _echo_setup(db)
    db.cards[10010358] = F.card(10010358, shikigami=100103, token=True, steps=[])
    db.cards[10010458] = F.card(10010458, shikigami=100104, token=True, steps=[])
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    pb.shield = 0
    for i in (1, 2, 3):
        pa.shikigami[i].level = 1
    play(g, 0, ECHO_GRANT)
    play(g, 0, TRIG_SPELL)                # 100102 的法术 → 触发序列第 1 张
    assert pb.health == 28                # ECHO1 的 2 伤
    assert any(c.id == ECHO1 for c in pa.graveyard)  # 凭空生成，用后进墓地
    assert pa.orb == 7                    # 回响不耗鬼火（只付两张手牌费用）
    play(g, 0, TRIG_SPELL)                # 同 id 法术每回合至多触发一次
    assert pb.health == 28
    play(g, 0, 10010358)                  # 另一 id 法术 → 触发序列第 2 张
    assert pb.health == 25
    play(g, 0, 10010458)                  # 序列已走完：空操作
    assert pb.health == 25


def test_spell_echo_excludes_holder(db, make_game):
    """持有者自己的法术不触发；敌方从手牌使用法术同样触发（打敌方的牌手=己方）。"""
    _echo_setup(db)
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    pb.shield = 0
    pa.shield = 0
    play(g, 0, ECHO_GRANT)
    play(g, 0, 10010101)                  # 持有者（100101）自己的法术 → 不触发
    assert pb.health == 30
    pass_turns(g, 1)                      # → B 回合
    pb.shikigami[1].level = 1
    pb.orb = 9
    play(g, 1, TRIG_SPELL)                # 敌方使用法术 → 触发序列第 1 张
    assert pb.health == 28                # 回响牌属持有者："敌方牌手"= 出牌方 B


def test_spell_echo_once_key_and_turn_clear(db, make_game):
    """once_key 不可叠加（同键再授予不覆盖）；己方回合开始清除（"本回合"）。"""
    _echo_setup(db)
    db.cards[10010161] = F.card(10010161, token=True, steps=[
        F.Step(op="spell_echo", sequence=[ECHO2], once_key="nirvana")])
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    pb.shield = 0
    pa.shikigami[1].level = 1
    play(g, 0, ECHO_GRANT)
    play(g, 0, 10010161)                  # 同 once_key：不覆盖已登记序列
    s = pa.shikigami[0]
    assert s.ext["spell_echo"]["sequence"] == [ECHO1, ECHO2]
    pass_turns(g, 2)                      # → A 的下一回合开始：回响清除
    assert "spell_echo" not in s.ext
    pa.orb = 9
    play(g, 0, TRIG_SPELL)                # 回响已清除：不再触发
    assert pb.health == 30


def test_spell_echo_void_auto_payload(db, make_game):
    """回响的自动使用照常 emit on_card_played：play_from=void、triggered=auto。"""
    _echo_setup(db)
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    g.state.players[1].shield = 0
    pa.shikigami[1].level = 1
    seen = []
    orig = g.emit

    def spy(name, **kw):
        if name == "on_card_played":
            seen.append(kw)
        return orig(name, **kw)
    g.emit = spy
    play(g, 0, ECHO_GRANT)
    play(g, 0, TRIG_SPELL)
    auto = [p for p in seen if p.get("triggered") == "auto"]
    assert len(auto) == 1
    assert auto[0]["play_from"] == "void"


def test_spell_echo_random_choose_target(db, make_game):
    """有目标的回响牌：自动使用在合法目标中随机选择（池中仅 1 个时确定）。"""
    ECHOT = 10010162
    db.cards[ECHOT] = F.card(ECHOT, token=True, steps=[F.dmg(2)],
                             target=T(kind="choose", pool="enemy_shikigami"))
    db.cards[ECHO_GRANT] = F.card(ECHO_GRANT, token=True, steps=[
        F.Step(op="spell_echo", sequence=[ECHOT])])
    db.cards[TRIG_SPELL] = F.card(TRIG_SPELL, shikigami=100102, token=True, steps=[])
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    pa.shikigami[1].level = 1
    play(g, 0, ECHO_GRANT)
    play(g, 0, TRIG_SPELL)
    assert pb.shikigami[0].health == 2    # 合法池中仅 B0（4 - 2）


# ==========================================================================
# 致命响应（舍生 victim_lethal）/ 带目标响应（沧海之盾 victim_in_combat + bind=chosen）
# ==========================================================================

SHE = 10010261   # 舍生：致命响应，消灭所属式神位 + 牌手免疫所有伤害
DUN2 = 10010262  # 沧海之盾：战斗区式神被攻击响应，+2 甲 + 延迟恢复


def _she(db, cid=SHE):
    db.cards[cid] = F.card(
        cid, shikigami=BING, cost=1, level=2, keywords=["fast", "trigger"], token=True,
        when="on_damage_start",
        block_kw={"condition": {"victim_side": "friendly", "victim_kind": "player",
                                "victim_lethal": True}},
        steps=[F.Step(op="destroy",
                      target=T(kind="all", pool="friendly_shikigami", shikigami=BING)),
               F.Step(op="grant_immunity", kind="all", scope="turn",
                      target=T(kind="all", pool="self_player"))])
    return cid


def test_lethal_response_player_immunity(db, make_game):
    """致命响应（舍生）：你（牌手）将受到致命伤害（面板伤害 ≥ 当前生命）时自动使用——
    消灭所属式神位，本回合牌手免疫所有伤害；非致命伤害不响应。"""
    _she(db)
    g = make_game()
    pa, pb = g.state.players
    pb.shield = 0
    pa.shikigami[BING_IDX].level = 2
    pb.shikigami[0].level = 1
    pa.health = 3                     # 3/4 攻击者 → 3 伤 = 致命
    give(g, 0, SHE)
    pass_turns(g, 1)
    g.apply({"op": "assault", "index": 0})
    assert pa.shikigami[BING_IDX].defeated      # 消灭青坊主位
    assert pa.health == 3                       # 免疫了本次伤害
    assert any("免疫了本次伤害" in l for l in g.state.log)
    # 非致命：不响应
    g2 = make_game()
    pa2, pb2 = g2.state.players
    pb2.shield = 0
    pa2.shikigami[BING_IDX].level = 2
    pb2.shikigami[0].level = 1
    give(g2, 0, SHE)
    pass_turns(g2, 1)
    g2.apply({"op": "assault", "index": 0})     # 30 血吃 3 伤，非致命
    assert pa2.health == 27
    assert not pa2.shikigami[BING_IDX].defeated
    assert any(c.id == SHE for c in pa2.hand)   # 响应牌留在手牌


def _dun2(db, cid=DUN2):
    db.cards[cid] = F.card(
        cid, shikigami=BING, cost=1, level=1, keywords=["trigger"], token=True,
        target=T(kind="choose", pool="friendly_shikigami"),
        when="on_before_assault",
        block_kw={"condition": {"victim_side": "friendly", "victim_kind": "shikigami",
                                "victim_in_combat": True}},
        steps=[F.Step(op="gain_shield", amount=2),
               F.Step(op="delay_grant", bind="chosen", scope="turn", when="on_damage",
                      condition={"source_shikigami": "self", "kind_not": "effect"},
                      steps=[{"op": "heal", "amount": 2,
                              "target": {"kind": "all", "pool": "self_player"}}])])
    return cid


def test_combat_victim_response_with_delayed_heal(db, make_game):
    """战斗区式神被攻击响应（沧海之盾）：自动对被攻击者使用（choose 取事件 victim）
    +2 护甲；延迟能力绑定被选式神（bind=chosen）——其造成战斗伤害（含反击）时为
    牌手恢复 2。"""
    _dun2(db)
    g = make_game()
    pa, pb = g.state.players
    pb.shield = 0
    pa.shikigami[BING_IDX].level = 1
    pb.shikigami[0].level = 1
    pa.health = 25
    move(g, 0, BING_IDX)              # 兵俑位（1/6）进战斗区
    give(g, 0, DUN2)
    pass_turns(g, 1)
    g.apply({"op": "assault", "index": 0})   # 3/4 出击被战斗区兵俑拦下 → 响应
    s = pa.shikigami[BING_IDX]
    assert s.shield == 0              # 2 护甲被 3 伤消耗
    assert s.health == 5              # 6 - 1
    assert pa.health == 27            # 反击（kind=combat + is_counter 战斗伤害）触发延迟恢复 2


# ==========================================================================
# 响应座次排序·真实数据（暴风之盾/沧海之盾冒泡交换）
# ==========================================================================

def test_response_seat_order_bubble_swap(real_game):
    """响应触发顺序按所属式神座次从左往右，与入手顺序无关（冒泡排序）：
    大天狗（座次 0）先于海坊主（座次 3）——沧海之盾(10010703)先入手、
    暴风之盾(10010403)后抽到，两张牌响应时机完全一致（战斗区式神被攻击时）
    且均满足使用合法性时，暴风之盾先响应；同时机限一张，沧海之盾留在手牌。"""
    g = real_game(team=[100104, 100106, 100112, 100107])  # 大天狗/姑获鸟/青行灯/海坊主
    pa, pb = g.state.players
    pa.shikigami[3].level = 1            # 海坊主可用（大天狗 0 号位开局自动 1 级）
    pa.shikigami[1].level = 1            # 姑获鸟在场（0 级不在合法目标池，响应会空发）
    move(g, 0, 1)                        # 姑获鸟进战斗区作为被攻击者
    give(g, 0, 10010703)                 # 沧海之盾先入手
    give(g, 0, 10010403)                 # 暴风之盾后抽到——应冒泡到沧海之盾之前
    g.apply({"op": "end_turn"})          # A 留 1 火（响应费）
    g.apply({"op": "assault", "index": 0})   # B 大天狗 3/4 出击被姑获鸟拦下 → 响应
    assert any(c.id == 10010403 for c in pa.graveyard)   # 暴风之盾（左侧式神）先响应
    assert any(c.id == 10010703 for c in pa.hand)        # 沧海之盾未触发留手
    assert g.history.count("on_trigger") == 1
    s = pa.shikigami[1]
    assert s.shield == 0 and s.health == 3               # +2 甲挡 3 伤余 1（4-1）


# ==========================================================================
# 复仇复制（记仇 2019 型：echo_event_card + on_card_played chosen 载荷
# + chosen_side 事件条件）——一次性延迟监听"下一次对单个己方式神使用的
# 法术，再对施法者自己使用一次"；响应形态挂 on_card_played。
# ==========================================================================

JI_CHOU = 10010163   # 记仇型：trigger + delay_grant 注册监听（主动/响应同 steps）
REV_SPELL = 10010363  # 单体任意式神 2 伤法术（复制观察用，妖刀姬位所属）


def _jichou(db):
    listener = F.Step(op="delay_grant", when="on_card_played",
                      condition={"card_type": "spell", "chosen_side": "friendly"},
                      steps=[{"op": "echo_event_card"}], uses=1)
    db.cards[JI_CHOU] = F.card(
        JI_CHOU, shikigami=BAI, cost=1, level=1, token=True, keywords=["trigger"],
        steps=[listener],
        response=F.block(listener, when="on_card_played",
                         condition={"player": "opponent", "card_type": "spell",
                                    "chosen_side": "friendly"}))
    db.cards[REV_SPELL] = F.card(
        REV_SPELL, shikigami=YAO, cost=1, level=1, token=True,
        target=T(kind="choose", pool="any_shikigami"), steps=[F.dmg(2)])


def test_revenge_echo_proactive_copy_once(db, make_game):
    """主动使用记仇注册一次性监听：己方下一个以单个己方式神为目标的法术被凭空
    复制（不耗火/不做目标合法性检查），再对施法者自己的式神使用一次（控制者=
    记仇方）；一次性——第二张同类法术不再复制。"""
    _jichou(db)
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1, 1: 1, 2: 1})
    play(g, 0, JI_CHOU)
    assert len(pa.shikigami[BAI_IDX].delayed) == 1          # 监听已注册
    play(g, 0, REV_SPELL, target=Ref(player=0, shikigami=BING_IDX))  # 妖刀姬→兵俑
    assert pa.shikigami[BING_IDX].health == 4               # 原效果 6-2
    assert pa.shikigami[YAO_IDX].health == 4                # 复制：目标=施法者妖刀姬 6-2
    assert pa.shikigami[BAI_IDX].delayed == []              # 一次性：监听已消耗
    play(g, 0, REV_SPELL, target=Ref(player=0, shikigami=BING_IDX))
    assert pa.shikigami[BING_IDX].health == 2               # 4-2
    assert pa.shikigami[YAO_IDX].health == 4                # 不再复制


def test_revenge_echo_response_registers(db, make_game):
    """记仇响应：敌方对单个己方式神使用法术时自动使用此牌（该法术本身不被复制——
    监听在其结算之后注册）；之后敌方的下一张单体己方式神法术被复制、反弹给其
    施法者（复制控制者为己方）；敌方以其自己式神为目标的法术不满足
    chosen_side=friendly，响应与监听均不触发。"""
    _jichou(db)
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1, 1: 1})
    pb.shikigami[YAO_IDX].level = 1
    give(g, 0, JI_CHOU)
    pass_turns(g)                                           # → B 回合
    pb.orb = 9
    play(g, 1, REV_SPELL, target=Ref(player=1, shikigami=BING_IDX))  # B 打己方式神
    assert any(c.id == JI_CHOU for c in pa.hand)            # 响应不触发（目标非己方）
    assert pb.shikigami[YAO_IDX].health == 6
    play(g, 1, REV_SPELL, target=Ref(player=0, shikigami=BING_IDX))  # B 打 A 兵俑 → 响应
    assert not any(c.id == JI_CHOU for c in pa.hand)
    assert any(c.id == JI_CHOU for c in pa.graveyard)       # 响应牌已结算
    assert pa.shikigami[BING_IDX].health == 4               # 本次不复制：仅原 2 伤
    assert pb.shikigami[YAO_IDX].health == 6
    assert len(pa.shikigami[BAI_IDX].delayed) == 1          # 响应使用同样注册监听
    play(g, 1, REV_SPELL, target=Ref(player=0, shikigami=BING_IDX))  # 下一张 → 复制
    assert pa.shikigami[BING_IDX].health == 2               # 4-2
    assert pb.shikigami[YAO_IDX].health == 4                # 复制目标=敌方施法者妖刀姬
    assert pa.shikigami[BAI_IDX].delayed == []              # 一次性


def test_revenge_echo_persists_across_turns(db, make_game):
    """记仇监听跨回合留存（无 scope，未触发前一直存在）：主动使用后空过两个
    半回合，己方回合的单体己方式神法术仍触发复制。"""
    _jichou(db)
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1, 1: 1, 2: 1})
    play(g, 0, JI_CHOU)
    pass_turns(g, 2)                                        # 空过 → A 第 2 回合
    assert len(pa.shikigami[BAI_IDX].delayed) == 1          # 跨回合未清除
    play(g, 0, REV_SPELL, target=Ref(player=0, shikigami=BING_IDX))
    assert pa.shikigami[BING_IDX].health == 4               # 原效果 6-2
    assert pa.shikigami[YAO_IDX].health == 4                # 复制仍触发 6-2
    assert pa.shikigami[BAI_IDX].delayed == []


# ==========================================================================
# 复仇复制·真实数据（记仇 10010806 / 百闻一得 / 蛇行击，at_date(20191212)
# 环境——20191212=best 快照；默认环境沿用该现行版本）
# ==========================================================================

def test_revenge_echo_friendly_spell_data(gdb):
    """记仇 2019（数据端对端）：主动使用注册监听——己方百闻一得（单体己方式神
    法术）被复制、再对施法者青行灯使用一次（强制目标=施法者，不做合法性检查：
    青行灯非最低等级也被升级；[条件] 使用前提同免）；一次性，第二张不再复制。
    百闻一得使用前提（盘点(2)）：手牌需有'明灯'——原使用与复制各自判定执行时
    手牌（复制时手牌仍有第二张明灯才弃牌并升级）。"""
    g = F.mk_game(gdb.at_date(20191212), team=[100108, 100112, 100116, 100115])  # 青岚+红莲
    pa, pb = F.battle_setup(g, {0: 2, 1: 2, 2: 1, 3: 1})
    play(g, 0, 10010806)                      # 记仇（觉 2 级）
    give(g, 0, 10011201)                      # 明灯 ×2：原使用弃 1、复制再弃 1
    give(g, 0, 10011201)
    play(g, 0, 10011204, target=Ref(player=0, shikigami=2))   # 百闻一得→山童
    assert pa.shikigami[2].level == 2         # 原效果：最低等级之一 1→2
    assert pa.shikigami[1].level == 3         # 复制：施法者青行灯 2→3（非最低也生效）
    give(g, 0, 10011201)
    play(g, 0, 10011204, target=Ref(player=0, shikigami=3))   # 一次性：不再复制
    assert pa.shikigami[3].level == 2
    assert pa.shikigami[1].level == 3


def test_revenge_echo_enemy_spell_data(gdb):
    """记仇 2019 响应（数据端对端）：敌方蛇行击（单体己方式神法术）触发响应自动
    使用记仇（该次本身不复制）；下一张蛇行击被复制、反弹给施法者清姬（复制来源
    为觉、不吃清姬伤害转化）。清姬伤害转化使目标获得破甲：第一张转破甲不扣血，
    第二张目标已有破甲→正常伤害且 B 侧触发蛇行击自身条件回手。"""
    g = F.mk_game(gdb.at_date(20191212), team=[100108, 100112, 100114, 100102])  # 青岚+紫岩
    pa, pb = F.battle_setup(g, {0: 2, 2: 1})
    give(g, 0, 10010806)
    pass_turns(g)                             # → B 回合
    play(g, 1, 10011401, target=Ref(player=0, shikigami=2))   # B 蛇行击→A 清姬 → 响应
    assert any(c.id == 10010806 for c in pa.graveyard)        # 记仇响应已结算
    assert pa.shikigami[2].health == 4 and pa.shikigami[2].shield == -1  # 伤害转破甲
    assert pb.shikigami[2].health == 4                        # 本次未复制
    play(g, 1, 10011401, target=Ref(player=0, shikigami=2))   # 第二张 → 复制反弹
    # 首段 1 伤 +破甲 1 = 2（破甲消耗）；第二段 1 伤时目标已无破甲 → 清姬伤害转化为 1 破甲
    assert pa.shikigami[2].health == 2 and pa.shikigami[2].shield == -1
    assert pb.shikigami[2].health == 3                        # 复制：施法者清姬受 1 伤
    assert any(c.id == 10011401 for c in pb.hand)             # B 侧条件回手（目标有破甲）


# ==========================================================================
# 记仇响应·自动使用法术 / 偷袭型 on_turn_end + combat_empty（维护者定案批）
# ==========================================================================

COPY_SRC_JC = 10010164   # 假"额外使用"源牌（use_card_copy 自动使用目标法术）
REV_SPELL_E = 10010463   # 单体敌方式神 2 伤法术（自动使用时 choose 必命中 A 式神）
TOU_XI = 10010165        # 假偷袭 20200423 型响应牌


def test_revenge_echo_response_triggers_on_auto_use(db, make_game):
    """记仇响应对自动使用的法术同样触发（维护者定案确认现状：响应收集不按 triggered
    过滤——_pending_from_response 只按 when/condition 匹配 on_card_played）：敌方
    use_card_copy 凭空自动使用的单体己方式神法术命中时，记仇照常自动使用并注册监听；
    本次触发法术本身不被复制（监听注册在其结算之后）。"""
    _jichou(db)
    db.cards[COPY_SRC_JC] = F.card(
        COPY_SRC_JC, shikigami=YAO, cost=1, level=1, token=True,
        steps=[F.Step(op="use_card_copy", card_id=REV_SPELL_E)])
    db.cards[REV_SPELL_E] = F.card(
        REV_SPELL_E, shikigami=YAO, cost=1, level=1, token=True,
        target=T(kind="choose", pool="enemy_shikigami"), steps=[F.dmg(2)])
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1, 1: 1})
    pb.shikigami[YAO_IDX].level = 1
    give(g, 0, JI_CHOU)
    pass_turns(g)                                           # → B 回合
    pb.orb = 9
    play(g, 1, COPY_SRC_JC)   # 凭空自动使用 REV_SPELL_E：choose 随机选 A 式神
    assert any(c.id == JI_CHOU for c in pa.graveyard)       # 响应触发：记仇已使用
    assert len(pa.shikigami[BAI_IDX].delayed) == 1          # 注册监听
    assert sum(s.max_health - s.health for s in pa.shikigami) == 2  # 本次不复制：仅原 2 伤


def test_response_on_turn_end_combat_empty(db, make_game):
    """偷袭 20200423 型响应：when=on_turn_end + condition {player: opponent,
    combat_empty: enemy}——敌方回合结束且其战斗区无式神时自动使用（新条件键
    combat_empty：friendly=控制者方/enemy=对方战斗区为空）；战斗区有人则不触发。"""
    db.cards[TOU_XI] = F.card(
        TOU_XI, shikigami=BAI, cost=1, level=1, token=True, keywords=["trigger"],
        steps=[F.Step(op="draw", count=1)],
        response=F.block(F.Step(op="draw", count=1), when="on_turn_end",
                         condition={"player": "opponent", "combat_empty": "enemy"}))
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1})
    give(g, 0, TOU_XI)
    pass_turns(g, 2)                                        # B 回合结束（战斗区空）→ 响应
    assert any(c.id == TOU_XI for c in pa.graveyard)
    give(g, 0, TOU_XI)
    move(g, 1, 0)                                           # B 回合内 B0 进战斗区
    pass_turns(g, 1)                                        # B 回合结束：战斗区有人 → 不响应
    assert any(c.id == TOU_XI for c in pa.hand)
    assert not any(c.id == TOU_XI for c in pa.graveyard[1:])

# ---------- 响应窗口名额（规则设计评审⑨：每空闲点限一张 / 并行事件合并） ----------

def test_response_one_card_per_timing(db, make_game):
    """每空闲点限一张（原版）：同一行动结算（窗口）内、同一时机的两张同名响应牌
    只触发收集序第一张——未触发的那张不付鬼火、history 仅计一次 on_trigger 与
    on_card_played（响应使用同样生成"卡牌的使用事件"）；新窗口（下一次行动）的
    另一张照常触发。"""
    _dun(db)
    g = make_game()
    a, b = g.state.players
    a.shikigami[BING_IDX].level = 1
    move(g, 0, BING_IDX)                # 兵俑 1/6 进战斗区
    give(g, 0, DUN)
    give(g, 0, DUN)                     # 两张同名响应牌
    a.orb = 3                           # 留火：两张各自付得起
    g.apply({"op": "end_turn"})
    g.apply({"op": "assault", "index": 0})     # 窗口 1：只触发第一张
    bing = a.shikigami[BING_IDX]
    assert bing.shield == 2 and bing.health == 6   # 仅一张 +5 甲（5-3）
    assert sum(1 for c in a.graveyard if c.id == DUN) == 1
    assert sum(1 for c in a.hand if c.id == DUN) == 1      # 第二张留在手牌
    assert a.orb == 2                                     # 未触发的那张不付鬼火
    assert g.history.count("on_trigger") == 1
    assert g.history.count("on_card_played") == 1         # 响应使用生成"卡牌的使用事件"
    pass_turns(g, 2)                    # 回到 B 回合（A 回合开始护甲清零、兵俑退回准备区）
    move(g, 0, BING_IDX)                # 兵俑重新进战斗区（debug 不开新窗口）
    g.apply({"op": "assault", "index": 0})     # 新窗口：第二张照常触发
    assert bing.shield == 2 and bing.health == 6
    assert sum(1 for c in a.graveyard if c.id == DUN) == 2


def test_response_parallel_events_merged(db, make_game):
    """并行事件同时机响应合并：一次并行伤害产生多个受伤事件（同一结算点），
    同一响应时机合并为一次触发——两张同名响应牌只结算一张，不逐事件重复。"""
    RESP_AOE = 10010258
    db.cards[RESP_AOE] = F.card(
        RESP_AOE, shikigami=BING, cost=1, level=1, keywords=["trigger"], token=True,
        target=T(kind="choose", pool="friendly_shikigami"),
        when="on_damage",
        block_kw={"condition": {"victim_side": "friendly",
                                "victim_kind": "shikigami"}},
        steps=[F.Step(op="gain_shield", amount=2)])
    aoe = 10010169
    db.cards[aoe] = F.card(
        aoe, shikigami=BAI, token=True,
        steps=[F.Step(op="damage", amount=1,
                      target=T(kind="all", pool="enemy_shikigami"))])
    g = make_game()
    a, b = g.state.players
    a.shikigami[BING_IDX].level = 1
    a.orb = 5                           # 两张都付得起
    give(g, 0, RESP_AOE)
    give(g, 0, RESP_AOE)
    g.apply({"op": "end_turn"})
    b.orb = 5
    play(g, 1, aoe)                     # 并行伤害两个己方式神 → 两个 on_damage 事件
    assert sum(1 for c in a.graveyard if c.id == RESP_AOE) == 1   # 合并为一次触发
    assert sum(1 for c in a.hand if c.id == RESP_AOE) == 1
    hurt = [s for s in (a.shikigami[BAI_IDX], a.shikigami[BING_IDX])]
    assert all(s.health == s.max_health - 1 for s in hurt)   # 两名受伤者各受 1 伤
    assert sum(1 for s in hurt if s.shield == 2) == 1   # 只有一名受伤者拿到 +2 甲


# ---------- energy_ge 响应门控纳入日和坊代偿/免单（裁决 2(4)，阳炎 20200327 型） ----------


def test_response_target_pool_excludes_defeated_upgrade_target(real_game):
    """阳炎响应不选择气绝的升级者，响应牌与能量均不消耗。"""
    game = real_game([100205, 100102, 100103, 100104], check_deck=False)
    pa, pb = F.battle_setup(game, levels={0: 1})
    card = F.give(game, 0, 10020503)
    game.apply({"op": "end_turn"})
    game.state.phase = "upgrade"
    game.current.upgrades = 1
    target = pb.shikigami[0]
    target.defeated = True

    game.apply({"op": "upgrade", "index": 0})

    assert card in pa.hand
    assert not target.stuns


# ---------- energy_ge 响应门控纳入日和坊代偿/免单（裁决 2(4)，阳炎 20200327 型） ----------

RIHEFANG = 100205          # 日和坊（引擎直读 id：基础能力生命代偿 / 觉醒免单）
RF_AWAKEN = 10020551       # 假觉醒·日和坊
YANGYAN_FAKE = 10020552    # 假阳炎：on_upgrade 响应 + energy_ge: 3 门控 + 耗 3 能量


def _yangyan_game(db, make_game, owner=RIHEFANG, awakened=False):
    """A 方 1 号位日和坊 + 假阳炎（敌方升级时响应：energy_ge 3 门控 +
    spend_energy 3 gate）的对局；推进到 B 回合升级前返回。"""
    db.shikigami[RIHEFANG] = F.shiki(RIHEFANG, name="日和坊")
    for n in range(1, 9):
        db.cards[RIHEFANG * 100 + n] = F.card(RIHEFANG * 100 + n, shikigami=RIHEFANG,
                                              level=(n - 1) % 3 + 1)
    db.cards[RF_AWAKEN] = F.card(RF_AWAKEN, shikigami=RIHEFANG, subtype="awaken",
                                 tags=["awaken"], token=True)
    db.cards[YANGYAN_FAKE] = F.card(
        YANGYAN_FAKE, shikigami=owner, level=1, cost=1, token=True,
        keywords=["trigger"],
        when="on_upgrade",
        block_kw={"condition": {"player": "opponent", "energy_ge": 3}},
        steps=[F.Step(op="spend_energy", amount=3, gate=True),
               F.Step(op="stun", target=T(kind="context", key="target"))])
    g = make_game(team=[BAI, RIHEFANG, YAO, LIAN], auto_skip_upgrade=False)
    pa, pb = g.state.players
    pa.orb = 5
    rf = pa.shikigami[1]
    rf.level = 1
    if awakened:
        rf.awakened = RF_AWAKEN
    give(g, 0, YANGYAN_FAKE)
    g.apply({"op": "upgrade", "index": 2})   # A 升一个 0 级位后进 B 回合
    g.apply({"op": "end_turn"})
    return g, pa, pb


def test_response_energy_gate_life_substitute(db, make_game):
    """阳炎裁决 2(4)：energy_ge 响应门控经 _can_pay_energy——持有者为日和坊时
    能量不足的差额以生命代偿（2 能量 + 代偿 1 生命可响应）；代偿会使生命降到 0
    则不触发（复查失败不占响应名额）。"""
    g, pa, pb = _yangyan_game(db, make_game)
    rf = pa.shikigami[1]
    rf.energy = 2                            # 不足 3，差额 1 以生命代偿
    hp = rf.health
    g.apply({"op": "upgrade", "index": 1})   # B 升级 → A 阳炎响应
    assert any(c.id == YANGYAN_FAKE for c in pa.graveyard)
    assert rf.energy == 0 and rf.health == hp - 1   # 能量清零 + 生命代偿 1
    assert pb.shikigami[1].stuns             # 响应效果结算（眩晕升级者）
    assert pa.orb == 4                       # 响应鬼火照付
    # 代偿会使生命降到 0：门控不通过，不触发
    g2, pa2, pb2 = _yangyan_game(db, make_game)
    rf2 = pa2.shikigami[1]
    rf2.energy = 2
    rf2.health = 1                           # 代偿 1 → 生命 0：不可代偿
    g2.apply({"op": "upgrade", "index": 1})
    assert any(c.id == YANGYAN_FAKE for c in pa2.hand)  # 未触发，牌留手
    assert not pb2.shikigami[1].stuns


def test_response_energy_gate_free_quota(db, make_game):
    """阳炎裁决 2(4)：觉醒·日和坊免单名额在时 0 能量也可响应（支付经
    _spend_energy 免单：名额消耗、能量不扣）。"""
    g, pa, pb = _yangyan_game(db, make_game, awakened=True)
    rf = pa.shikigami[1]
    rf.energy = 0                            # 免单名额在：0 能量可响应
    assert pa.ext["energy_free_turn"] is True
    g.apply({"op": "upgrade", "index": 1})
    assert any(c.id == YANGYAN_FAKE for c in pa.graveyard)
    assert rf.energy == 0 and rf.health == rf.max_health  # 免单：能量/生命不动
    assert pa.ext["energy_free_turn"] is False            # 名额消耗
    assert pb.shikigami[1].stuns


def test_response_energy_gate_no_substitute_for_others(db, make_game):
    """阳炎裁决 2(4) 连带口径：其他式神持有的 energy_ge 响应门控不被日和坊
    代偿（支付方非日和坊本人；日和坊在场且生命充足也不放行）。"""
    g, pa, pb = _yangyan_game(db, make_game, owner=BAI)  # 响应牌属白狼
    pa.shikigami[BAI_IDX].energy = 2         # 持有者能量不足
    g.apply({"op": "upgrade", "index": 1})
    assert any(c.id == YANGYAN_FAKE for c in pa.hand)     # 不触发
    assert not pb.shikigami[1].stuns
    assert pa.shikigami[1].health == pa.shikigami[1].max_health  # 日和坊未代偿
