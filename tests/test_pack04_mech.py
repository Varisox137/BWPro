"""04 沧海刀鸣包机制测试（人面树/樱花妖/御馔津/巫蛊师批次）。

分两层：dummy 层用合成数据验证引擎机制/op 的边界与负例；文末"真实数据端到端"
一节用 db/04_canghaidaoming 真实卡面验证数据接线。按机制归组命名，
式神/卡牌名只出现在 docstring 与注释中。
"""
import pytest

from core.engine import IllegalAction
from core.model import CardInstance, ExecContext, FieldState, Ref
from core import actions as actions_mod
from core import targets as targets_mod
from db.schema import InvocationDef
from tests import factories as F

T = F.T


def _kill(game, pi: int, i: int, countdown: int | None = None) -> None:
    """测试辅助：令式神气绝（走 check_defeated 流程 + 冲刷延时队列——裁决(9) 后
    棺材替换等"气绝后"变形事件在队列结算点生成），可覆写气绝倒计时。"""
    s = game.state.players[pi].shikigami[i]
    s.health = 0
    game.check_defeated(Ref(player=pi, shikigami=i))
    game._drain_queue()
    assert s.defeated
    if countdown is not None:
        s.revive_countdown = countdown


# ---------- 扎根（形态 tags no_retreat）：己方回合开始不移回 ----------

def test_form_no_retreat(db, make_game):
    """扎根"己方回合开始时不会从战斗区移回准备区"。"""
    db.cards[10010151] = F.card(10010151, card_type="form", form_power=2,
                                form_health=7, tags=["no_retreat"], token=True)
    g = make_game()
    pa, pb = F.battle_setup(g)
    F.play(g, 0, 10010151)
    g.apply({"op": "assault", "index": 0})  # 敌方战斗区空：打牌手，攻击者存活
    assert pa.combat_index == 0
    F.pass_turns(g, 2)  # 经敌方回合回到己方回合开始
    assert pa.combat_index == 0  # 扎根：不移回
    assert pa.shikigami[0].form is not None and pa.shikigami[0].form.id == 10010151


def test_form_retreat_default_unchanged(db, make_game):
    """对照：无 no_retreat 标记的形态照常移回。"""
    db.cards[10010151] = F.card(10010151, card_type="form", form_power=2,
                                form_health=7, token=True)
    g = make_game()
    pa, pb = F.battle_setup(g)
    F.play(g, 0, 10010151)
    g.apply({"op": "assault", "index": 0})
    assert pa.combat_index == 0
    F.pass_turns(g, 2)
    assert pa.combat_index is None


# ---------- 形态切换（switch_form op）与结附期临时派系覆写 ----------

def _curse_forms(db):
    db.cards[10010151] = F.card(10010151, card_type="form", form_power=2,
                                form_health=7, token=True)
    db.cards[10010152] = F.card(10010152, card_type="form", form_power=1,
                                form_health=6, token=True,
                                tags=["faction_override:紫岩"])
    db.cards[10010153] = F.card(  # 神木诅咒位：使一个形态变成 51 号形态
        10010153, token=True, steps=[F.Step(
            op="switch_form", into=10010152,
            target=T(kind="all", pool="any_shikigami", has_form=True))])


def test_switch_form(db, make_game):
    """神木诅咒"使一个形态变成'诅咒之木'"：旧形态消灭入墓、新形态结附、
    身材覆盖、生命回满；无形态目标为空操作（has_form 过滤）。"""
    _curse_forms(db)
    g = make_game()
    pa, pb = F.battle_setup(g)
    F.play(g, 0, 10010151)  # 结附 2/7 形态
    s = pa.shikigami[0]
    s.health = 3  # 受伤，验证切换后回满
    F.play(g, 0, 10010153)
    assert s.form is not None and s.form.id == 10010152
    assert (s.base_power, s.base_health) == (1, 6)
    assert s.health == 6  # 结附流程生命回满
    assert any(c.id == 10010151 for c in pa.graveyard)  # 旧形态入墓


def test_switch_form_faction_override(db, make_game):
    """诅咒之木"被变为此形态的式神会临时变为紫岩派系"：结附期间覆写
    faction（perm_faction 不动），形态离场还原。"""
    _curse_forms(db)
    db.cards[10010154] = F.card(  # 消灭形态（验证离场还原）
        10010154, token=True,
        steps=[F.Step(op="destroy_form", target=T(kind="self"))])
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]
    assert s.faction == "红莲" and s.perm_faction == "红莲"
    F.play(g, 0, 10010151)
    F.play(g, 0, 10010153)
    assert s.faction == "紫岩" and s.perm_faction == "红莲"  # 临时覆写
    F.play(g, 0, 10010154)  # 消灭当前形态
    assert s.form is None and s.faction == "红莲"  # 离场还原


def test_has_form_filter(db, make_game):
    """TargetSpec has_form 过滤键：仅结附着形态的式神入池。"""
    _curse_forms(db)
    g = make_game()
    pa, pb = F.battle_setup(g)
    F.play(g, 0, 10010151)
    spec = T(kind="choose", pool="any_shikigami", has_form=True)
    refs = targets_mod.spec_pool_refs(g, spec, 0, targeted=True)
    assert refs == [Ref(player=0, shikigami=0)]


# ---------- 神木庇佑（伪关键字 combat_base_health）：以生命造成战斗伤害 ----------

def test_combat_base_health(db, make_game):
    """神木庇佑"获得'以其自身的生命造成战斗伤害'"：攻击与反击同口径。"""
    db.cards[10010151] = F.card(  # 授予自身伪关键字（神木庇佑位）
        10010151, token=True,
        steps=[F.Step(op="grant_keyword", keyword="combat_base_health",
                      target=T(kind="self"))])
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]  # 3/4
    F.play(g, 0, 10010151)
    s.health = 2
    g.apply({"op": "assault", "index": 0})  # 打敌方牌手：伤害 = 当前生命 2
    assert pb.health == 28
    # 反击侧：该式神留在战斗区，敌方出击受到其生命（2）而非力量（3）的反击
    F.pass_turns(g, 1)
    es = pb.shikigami[0]  # 3/4
    g.apply({"op": "assault", "index": 0})
    assert es.health == 2  # 反击 2（= 守方当前生命）


# ---------- 觉醒·人面树（伪关键字 power_eq_health）：力量等于生命 ----------

def test_power_eq_health(db, make_game):
    """觉醒·人面树"人面树的力量等于其生命"：覆写口径（基础/永久/临时修正不计），
    随当前生命浮动。"""
    db.shikigami[100101] = F.shiki(100101, power=3, health=4,
                                   keywords=["power_eq_health"])
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]
    g._refresh_stat_auras()
    assert s.eff_power == 4  # 满生命 4
    s.temp_power += 5  # 临时修正被覆写
    g._refresh_stat_auras()
    assert s.eff_power == 4
    s.perm_power += 2  # 永久修正同样被覆写（定案：一次性力量增减益均无影响）
    g._refresh_stat_auras()
    assert s.eff_power == 4
    s.health = 2
    g._refresh_stat_auras()
    assert s.eff_power == 2


# ---------- 动态数值：health_of（灾厄之花）/ orb（汲取养分） ----------

def test_health_of_amount(db, make_game):
    """灾厄之花的伤害数值 = 来源式神当前生命（{"health_of": "self"}）。"""
    db.cards[10010151] = F.card(
        10010151, token=True, target=T(kind="choose", pool="enemy_shikigami"),
        steps=[F.Step(op="damage", amount={"health_of": "self"})])
    g = make_game()
    pa, pb = F.battle_setup(g)
    pa.shikigami[0].health = 2
    F.play(g, 0, 10010151, target=Ref(player=1, shikigami=0))
    assert pb.shikigami[0].health == 2  # 4 - 2（来源当前生命）


def test_delayed_health_of_self(db, make_game):
    """灾厄之花全链：delay_grant bind=chosen + 持有者下个己方回合结束时触发，
    对自己造成等同于其生命的伤害（无护甲即致死）。"""
    db.cards[10010151] = F.card(
        10010151, token=True, target=T(kind="choose", pool="any_shikigami"),
        steps=[F.Step(op="delay_grant", bind="chosen", when="on_turn_end",
                      condition={"active": "self"},
                      steps=[{"op": "damage", "amount": {"health_of": "self"},
                              "target": {"kind": "self"}}])])
    g = make_game()
    pa, pb = F.battle_setup(g)
    es = pb.shikigami[0]
    F.play(g, 0, 10010151, target=Ref(player=1, shikigami=0))
    F.pass_turns(g, 1)  # 己方回合结束：不该触发（"他下个回合"）
    assert not es.defeated
    F.pass_turns(g, 1)  # 目标方回合结束：触发，对自己造成 4（满生命）
    assert es.defeated


def test_orb_amount(db, make_game):
    """汲取养分数值 = 控制者当前鬼火（{"orb": true} 的 amount 通道）。"""
    db.cards[10010151] = F.card(
        10010151, token=True,
        steps=[F.Step(op="buff_health", amount={"orb": True}, perm=True,
                      target=T(kind="self"))])
    g = make_game()
    pa, pb = F.battle_setup(g)
    pa.orb = 4  # 打出耗 1 火，结算时剩余 3
    F.play(g, 0, 10010151)
    s = pa.shikigami[0]
    assert s.perm_health == 3 and s.max_health == 7 and s.health == 7


# ---------- 凋零之森：active_character 池 + 逐目标动态数值 ----------

def test_active_character_half_health(db, make_game):
    """凋零之森"当每个牌手的回合开始时，对他所有角色造成等同于他自身一半生命
    的伤害"：目标侧 = 回合方所有角色（含牌手），逐目标按其自身当前生命一半
    （向下取整）。"""
    db.shikigami[100102] = F.shiki(  # 能力挂在 100102（1/6）上
        100102, power=1, health=6,
        ability=F.block(
            F.Step(op="damage", amount={"half_health_of": "target"},
                   target=T(kind="all", pool="active_character")),
            when="on_turn_start"))
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    F.set_level(g, 0, 1)
    pb.shikigami[1].level = 0  # 对方的能力持有者不在场：不触发
    pb.shikigami[2].health = 5  # 奇数生命验证向下取整（5//2=2）
    F.pass_turns(g, 1)  # 对方回合开始
    assert pb.shikigami[0].health == 2   # 4 → 4-2
    assert pb.shikigami[2].health == 3   # 5 → 5-2
    assert pb.shikigami[1].health == 6   # 0 级未在场不受伤害
    assert pb.health == 15               # 牌手 30 → 30-15
    assert pa.shikigami[0].health == 4 and pa.health == 30  # 非回合方不受影响


# ---------- 樱花妖：气绝式神的恢复/伤害转化（倒计时 ∓1） ----------

def _defeated_pool_card(db, cid, sid, op, **step_kw):
    db.cards[cid] = F.card(
        cid, shikigami=sid, token=True,
        target=T(kind="choose", pool=("friendly_shikigami" if op == "heal"
                                      else "enemy_shikigami"),
                 include_defeated=True),
        steps=[F.Step(op=op, amount=6 if op == "heal" else 3, **step_kw)])


def test_heal_defeated_countdown(db, make_game):
    """樱花妖"可以为己方气绝式神恢复生命，若如此做改为使其倒计时-1"：
    伪关键字通道（def keywords）与 op 参数通道（弥生之舞/樱吹雪"无论是否气绝"）
    同语义；倒计时减到 0 立即复活；无授权来源对气绝目标恢复为空操作。"""
    db.shikigami[100101] = F.shiki(100101, power=3, health=4,
                                   keywords=["heal_defeated_countdown"])
    _defeated_pool_card(db, 10010151, 100101, "heal")                      # 伪关键字
    _defeated_pool_card(db, 10010351, 100103, "heal", allow_defeated=True)  # op 参数
    _defeated_pool_card(db, 10010251, 100102, "heal")                      # 无授权
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1, 2: 1, 3: 1})
    _kill(g, 0, 3)  # 己方式神气绝，倒计时 3
    s = pa.shikigami[3]
    F.play(g, 0, 10010151, target=Ref(player=0, shikigami=3))
    assert s.defeated and s.revive_countdown == 2  # 转化：-1 而非回血
    s.revive_countdown = 1
    F.play(g, 0, 10010151, target=Ref(player=0, shikigami=3))
    assert not s.defeated and s.health == s.max_health  # 减到 0 复活
    _kill(g, 0, 3)
    F.play(g, 0, 10010251, target=Ref(player=0, shikigami=3))
    assert s.defeated and s.revive_countdown == 3  # 无授权：空操作
    F.play(g, 0, 10010351, target=Ref(player=0, shikigami=3))
    assert s.defeated and s.revive_countdown == 2  # op 参数通道生效


def test_damage_defeated_countdown(db, make_game):
    """觉醒·樱花妖"可以对敌方气绝式神造成伤害，若如此做改为使其倒计时+1"：
    伪关键字与 op 参数（绚烂之舞"无论是否气绝"）两通道；无授权则管线拦截。"""
    db.shikigami[100101] = F.shiki(100101, power=3, health=4,
                                   keywords=["damage_defeated_countdown"])
    _defeated_pool_card(db, 10010151, 100101, "damage")
    _defeated_pool_card(db, 10010351, 100103, "damage", allow_defeated=True)
    _defeated_pool_card(db, 10010251, 100102, "damage")
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1, 2: 1})
    _kill(g, 1, 0)
    es = pb.shikigami[0]
    F.play(g, 0, 10010151, target=Ref(player=1, shikigami=0))
    assert es.defeated and es.revive_countdown == 4  # +1
    F.play(g, 0, 10010251, target=Ref(player=1, shikigami=0))
    assert es.revive_countdown == 4  # 无授权：管线拦截不变
    F.play(g, 0, 10010351, target=Ref(player=1, shikigami=0))
    assert es.revive_countdown == 5  # op 参数通道


# ---------- 樱吹雪（repeat_on_kill/repeat_on_revive） ----------


def test_repeat_on_kill(db, make_game):
    """樱吹雪伤害侧"若击杀式神，重复此效果一次"（0928 起 repeat_on_kill=n 次数制，
    至多重复 n 次）：造成新气绝即对原目标列表重复，已气绝者被管线拦截；
    重复仅 1 次——第二波的新击杀不再引出第三波。"""
    db.cards[10010151] = F.card(
        10010151, token=True,
        steps=[F.Step(op="damage", amount=5, repeat_on_kill=1,
                      target=T(kind="all", pool="enemy_shikigami"))])
    g = make_game()
    pa, pb = F.battle_setup(g)
    pb.shikigami[1].health = 14  # 超上限直改（测试惯例）：两波 10 伤不死，第三波才致死
    F.play(g, 0, 10010151)
    assert pb.shikigami[0].defeated      # 4 HP：第一波死
    assert pb.shikigami[2].defeated      # 6 HP：第二波死（新击杀不再引出第三波）
    assert pb.shikigami[3].defeated      # 5 HP：第一波死
    s1 = pb.shikigami[1]
    assert not s1.defeated and s1.health == 4  # 14-5-5：至多重复 1 次（无第三波）


def test_repeat_on_kill_off(db, make_game):
    """对照：无 repeat_on_kill 不重复。"""
    db.cards[10010151] = F.card(
        10010151, token=True,
        steps=[F.Step(op="damage", amount=5,
                      target=T(kind="all", pool="enemy_shikigami"))])
    g = make_game()
    pa, pb = F.battle_setup(g)
    pb.shikigami[1].health = 9
    F.play(g, 0, 10010151)
    assert pb.shikigami[0].defeated and pb.shikigami[1].health == 4


def test_repeat_on_revive(db, make_game):
    """樱吹雪治疗侧"若复活式神，重复此效果一次"（repeat_on_revive=n 次数制）：
    转化复活即对原目标列表重复；至多 1 次——cd1/cd2 者两波内链式复活，
    cd3 者第二波仅减到 1、不复活（无第三波）。"""
    db.cards[10010151] = F.card(
        10010151, token=True,
        steps=[F.Step(op="heal", amount=3, allow_defeated=True,
                      repeat_on_revive=1,
                      target=T(kind="all", pool="friendly_shikigami",
                               include_defeated=True))])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1, 2: 1, 3: 1})
    _kill(g, 0, 1, countdown=1)
    _kill(g, 0, 2, countdown=2)
    _kill(g, 0, 3, countdown=3)
    pa.shikigami[0].health = 1
    F.play(g, 0, 10010151)
    assert not pa.shikigami[1].defeated  # 第一波倒计时 1→0 复活
    assert not pa.shikigami[2].defeated  # 第二波 1→0 复活（重复 1 次内的链）
    s3 = pa.shikigami[3]
    assert s3.defeated and s3.revive_countdown == 1  # 3→2→1：无第三波，不复活
    assert pa.shikigami[0].health == 4   # 存活目标正常受治疗


def test_defeated_convert_keyword_scope(db, make_game):
    """气绝转化伪关键字通道的侧向与在场判定（维护者答复(3)）：
    heal_defeated_countdown 仅转化己方气绝目标（气绝敌方不转）、
    damage_defeated_countdown 仅转化敌方气绝目标（气绝己方不转）；
    结算时来源式神气绝则伪关键字通道不转化（allow_defeated 参数通道不受限）。"""
    from core.model import ExecContext
    db.shikigami[100101] = F.shiki(  # 持有者双通道（3/4）
        100101, power=3, health=4,
        keywords=["heal_defeated_countdown", "damage_defeated_countdown"])
    db.cards[10010151] = F.card(  # 双侧波治疗（无 allow_defeated——纯能力通道）
        10010151, token=True,
        steps=[F.Step(op="heal", amount=3,
                      target=T(kind="all", pool="any_shikigami",
                               include_defeated=True))])
    db.cards[10010152] = F.card(  # 双侧波伤害
        10010152, token=True,
        steps=[F.Step(op="damage", amount=3,
                      target=T(kind="all", pool="any_shikigami",
                               include_defeated=True))])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    _kill(g, 0, 1)  # 己方气绝 cd3
    _kill(g, 1, 1)  # 敌方气绝 cd3
    F.play(g, 0, 10010151)
    assert pa.shikigami[1].revive_countdown == 2  # 己方转化 -1
    assert pb.shikigami[1].revive_countdown == 3  # 气绝敌方不受治疗转化
    F.play(g, 0, 10010152)
    assert pb.shikigami[1].revive_countdown == 4  # 敌方转化 +1
    assert pa.shikigami[1].revive_countdown == 2  # 气绝己方不受伤害转化
    # 在场判定：来源气绝后伪关键字通道失效（_resolve_block 直调绕过出牌在场校验，
    # 模拟"确定使用此牌后、结算前能力离场"——test_countdown.py 直调先例）
    _kill(g, 0, 0)
    g._resolve_block(db.cards[10010151].effects,
                     ExecContext(controller=0, source=Ref(player=0, shikigami=0)))
    assert pa.shikigami[1].revive_countdown == 2  # 能力离场：不转化
    g._drain_queue()  # 直调结算后兜底排空


def test_pool_include_extensions(db, make_game):
    """目标池扩展键：include_defeated 扩 any_shikigami 池（双侧未离场气绝者入池）；
    include_player（friendly_injured 池追加受伤的己方牌手——"己方受伤角色"含牌手，
    维护者答复(4)）。"""
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1, 2: 1})
    _kill(g, 0, 2)
    _kill(g, 1, 2)
    spec = T(kind="choose", pool="any_shikigami", include_defeated=True)
    refs = targets_mod.spec_pool_refs(g, spec, 0, targeted=True)
    assert Ref(player=0, shikigami=2) in refs  # 己方气绝者入池
    assert Ref(player=1, shikigami=2) in refs  # 敌方气绝者入池
    spec = T(kind="choose", pool="friendly_injured", include_player=True)
    pa.shikigami[0].health = 1  # 受伤式神对照
    refs = targets_mod.spec_pool_refs(g, spec, 0, targeted=True)
    assert Ref(player=0) not in refs  # 牌手满血不入池
    assert Ref(player=0, shikigami=0) in refs
    pa.health = 27  # 牌手受伤
    refs = targets_mod.spec_pool_refs(g, spec, 0, targeted=True)
    assert Ref(player=0) in refs  # 受伤牌手入池


def test_defeated_pool_gate(db, make_game):
    """气绝入池门控 include_defeated_kw（樱花妖定案(2)）：己方气绝入池 iff 在场
    heal_defeated_countdown、敌方气绝入池 iff 在场 damage_defeated_countdown；
    持有者气绝（能力离场）门控关闭。choose 校验（spec_pool_refs）与 all/随机解析
    （resolve）同口径。"""
    from core.model import ExecContext
    db.shikigami[100101] = F.shiki(100101, keywords=["heal_defeated_countdown"])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    _kill(g, 0, 1)  # 己方气绝
    _kill(g, 1, 1)  # 敌方气绝
    spec = T(kind="choose", pool="any_shikigami", include_defeated_kw=True)
    refs = targets_mod.spec_pool_refs(g, spec, 0, targeted=True)
    assert Ref(player=0, shikigami=1) in refs   # 己方气绝：heal 伪关键字在场 → 入池
    assert Ref(player=1, shikigami=1) not in refs  # 敌方气绝：无觉醒通道 → 不入池
    # resolve（all/随机池）同口径
    ctx = ExecContext(controller=0, source=Ref(player=0, shikigami=0))
    spec_all = T(kind="all", pool="any_shikigami", include_defeated_kw=True)
    refs = targets_mod.resolve(g, spec_all, ctx)
    assert Ref(player=0, shikigami=1) in refs
    assert Ref(player=1, shikigami=1) not in refs
    # 觉醒（授予 damage_defeated_countdown）：敌方气绝入池
    pa.shikigami[0].perm_keywords.append("damage_defeated_countdown")
    refs = targets_mod.spec_pool_refs(g, spec, 0, targeted=True)
    assert Ref(player=1, shikigami=1) in refs
    # 持有者气绝（能力离场）：两侧门控均关闭
    _kill(g, 0, 0)
    refs = targets_mod.spec_pool_refs(g, spec, 0, targeted=True)
    assert Ref(player=0, shikigami=1) not in refs
    assert Ref(player=1, shikigami=1) not in refs


# ---------- 飘零之舞：assault_any_target / friendly_combat_heal / 攻击式神连击 ----------

def test_assault_any_target(db, make_game):
    """飘零之舞"出击时可以指定攻击任何其他角色"：可指定己方式神/敌方准备区
    式神（攻击己方式神无反击）；不能指定攻击者本人；无伪关键字带目标出击照旧
    拒绝。"""
    db.shikigami[100101] = F.shiki(100101, power=3, health=4,
                                   keywords=["assault_any_target"])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    own = pa.shikigami[1]  # 1/6
    with pytest.raises(Exception, match="必须选择"):
        g.apply({"op": "assault", "index": 0})  # 任意目标出击为强制选择，无默认战斗区
    g.apply({"op": "assault", "index": 0,
             "target": Ref(player=0, shikigami=1)})
    assert own.health == 3            # 受到 3 战斗伤害
    assert pa.shikigami[0].health == 4  # 己方被攻击者不反击
    g2 = make_game()
    pa2, pb2 = F.battle_setup(g2, levels={0: 1, 1: 1})
    g2.apply({"op": "assault", "index": 0,
              "target": Ref(player=1, shikigami=1)})  # 敌方准备区式神
    assert pb2.shikigami[1].health == 3
    pa2.assaults_left = 1  # 腾出第二次出击次数（目标校验在次数检查之后到达）
    with pytest.raises(Exception):  # 不能指定攻击者本人
        g2.apply({"op": "assault", "index": 0,
                  "target": Ref(player=0, shikigami=0)})


def test_assault_target_without_keyword_rejected(db, make_game):
    """对照：无 assault_any_target/追猎的式神出击不能选择目标。"""
    g = make_game()
    F.battle_setup(g)
    with pytest.raises(Exception):
        g.apply({"op": "assault", "index": 0,
                 "target": Ref(player=1, shikigami=1)})


def test_friendly_combat_heal(db, make_game):
    """飘零之舞"攻击其他己方角色时改为其恢复等量于伤害的生命"。"""
    db.shikigami[100101] = F.shiki(
        100101, power=3, health=4,
        keywords=["assault_any_target", "friendly_combat_heal"])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    own = pa.shikigami[1]  # 1/6
    own.health = 2
    g.apply({"op": "assault", "index": 0,
             "target": Ref(player=0, shikigami=1)})
    assert own.health == 5               # 恢复 3（= 攻击者力量）而非受伤
    assert pa.shikigami[0].health == 4   # 无反击
    assert pb.health == 30


def test_combo_grant_on_attacking_shikigami(db, make_game):
    """飘零之舞"攻击式神时获得[连击]"：纯数据路径（形态能力挂 on_before_assault +
    attacker_shikigami/victim_kind 条件 + grant_keyword scope=battle）。"""
    db.cards[10010151] = F.card(
        10010151, card_type="form", form_power=3, form_health=7, token=True,
        abilities=[F.block(
            F.Step(op="grant_keyword", keyword="combo", scope="battle",
                   target=T(kind="self")),
            when="on_before_assault",
            condition={"attacker_shikigami": "self", "victim_kind": "shikigami"})])
    g = make_game()
    pa, pb = F.battle_setup(g)
    F.play(g, 0, 10010151)
    g.apply({"op": "assault", "index": 0})  # 无目标：被攻击者=牌手 → 不获连击
    assert pb.health == 27
    F.pass_turns(g, 2)  # 回到己方回合（攻击者已退回准备区）
    F.move(g, 1, 0)  # 敌方式神入战斗区
    es = pb.shikigami[0]
    es.health = 10
    g.apply({"op": "assault", "index": 0})  # 攻击式神：连击两段 3
    assert es.health == 4


# ---------- 落英缤纷/晚樱之意：event_base_power 次数与 prefer_wounded 过滤 ----------

def test_event_base_power_repeat(db, make_game):
    """落英缤纷"重复该式神基础力量的次数"：repeat count={"event_base_power": key}
    读触发事件 Ref 所指式神的当前基础力量。"""
    db.shikigami[100102] = F.shiki(  # 持有者（1/6）
        100102, power=1, health=6,
        ability=F.block(
            F.Step(op="repeat", count={"event_base_power": "shikigami"},
                   steps=[{"op": "buff_power", "amount": 1, "perm": True,
                           "target": {"kind": "self"}}]),
            when="on_shikigami_revived",
            condition={"shikigami_side": "friendly"}))
    db.cards[10010251] = F.card(  # 复活己方式神（触发器）
        10010251, shikigami=100102, token=True,
        steps=[F.Step(op="revive", target=T(kind="all", pool="friendly_defeated"))])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    F.set_level(g, 0, 1)
    _kill(g, 0, 0)  # 气绝的己方式神基础力量 3
    F.play(g, 0, 10010251)
    assert not pa.shikigami[0].defeated
    assert pa.shikigami[1].perm_power == 3  # 重复 3 次 +1


def test_prefer_wounded(db, make_game):
    """晚樱之意"优先受伤或气绝式神"：候选中存在受伤/气绝者时收窄到该子集再随机
    （子集唯一时确定命中）；气绝者入池需 include_defeated。"""
    db.cards[10010151] = F.card(
        10010151, token=True,
        steps=[F.Step(op="heal", amount=2,
                      target=T(kind="all", pool="friendly_shikigami",
                               random=1, prefer_wounded=True))])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    pa.shikigami[1].health = 2  # 唯一受伤者
    F.play(g, 0, 10010151)
    assert pa.shikigami[1].health == 4 and pa.shikigami[0].health == 4
    # 气绝者优先（配合 include_defeated + allow_defeated 转化通道）
    db.cards[10010152] = F.card(
        10010152, token=True,
        steps=[F.Step(op="heal", amount=2, allow_defeated=True,
                      target=T(kind="all", pool="friendly_shikigami",
                               include_defeated=True, random=1,
                               prefer_wounded=True))])
    g2 = make_game()
    pa2, pb2 = F.battle_setup(g2, levels={0: 1, 1: 1, 2: 1})
    _kill(g2, 0, 2)  # 唯一气绝者（其余满血）
    F.play(g2, 0, 10010152)
    assert pa2.shikigami[2].revive_countdown == 2  # 确定命中气绝者


# ---------- 灵咒实体化（keywords/倒计时 once/bonus 继承/inv_mod/inv_override） ----------

def test_invocation_keywords_grant_and_revoke(db, make_game):
    """灵咒 keywords：结附期间授予持有者、移除即按实例撤销；"stun" 特判为眩晕
    （kind="invocation" 条目），不参与回合批次过期清理。"""
    db.invocations["迟钝"] = InvocationDef(name="迟钝", keywords=["stun"])
    db.invocations["守护"] = InvocationDef(name="守护", keywords=["veil"])
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]
    g.attach_invocation("迟钝", player=0, target=Ref(player=0, shikigami=0))
    g.attach_invocation("守护", player=0, target=Ref(player=0, shikigami=0))
    assert s.is_stunned and "veil" in s.keywords
    F.pass_turns(g, 2)  # 双方回合批次各过一次：灵咒眩晕不被误清
    assert s.is_stunned
    g._remove_invocation(s, s.invocations[0], reason="测试")
    assert not s.is_stunned and "veil" in s.keywords  # 迟钝移除只解除自己的眩晕
    g._remove_invocation(s, s.invocations[0], reason="测试")
    assert "veil" not in s.keywords


def test_invocation_countdown_once_visual_removes_body(db, make_game):
    """迟钝型灵咒倒计时块（once）：结附即注册式神级倒计时、归零生效（眩晕中仍
    发起攻击——launch_attack 不查眩晕）后移除灵咒本体而非重置。"""
    db.invocations["迟钝"] = InvocationDef(
        name="迟钝", keywords=["stun"],
        abilities=[F.block(F.Step(op="launch_attack"), countdown=2, once=True)])
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]
    g.state.timeline.clear()
    g.attach_invocation("迟钝", player=0, target=Ref(player=0, shikigami=0))
    assert (s.countdown, s.countdown_once) == (2, True) and s.is_stunned
    visual = [entry for entry in g.state.timeline if entry.get("v") == "countdown"]
    assert [entry["r"]["countdown"] for entry in visual] == [2]
    F.pass_turns(g, 2)  # 回到己方回合开始：2→1
    assert s.countdown == 1 and s.invocations
    g.state.timeline.clear()
    F.pass_turns(g, 2)  # 再到己方回合开始：1→0 生效
    assert pb.health == 27  # 眩晕中发起攻击：3 力量打空战斗区牌手
    assert s.invocations == []  # 生效后移除本体
    assert s.countdown is None and not s.is_stunned  # 倒计时清除、眩晕随灵咒解除
    visual = [entry for entry in g.state.timeline
              if entry.get("v") in ("countdown", "countdown_proc")
              and entry.get("p") == 0 and entry.get("s") == 0]
    assert [entry["v"] for entry in visual] == [
        "countdown", "countdown_proc", "countdown"]
    assert [entry["r"]["countdown"] for entry in visual] == [0, 0, None]


def test_invocation_bonus_inherit_and_defeat_reset(db, make_game):
    """数值增强 bonus 挂灵咒条目：同源同名再结附（唯一性移除旧条目）时新条目继承
    旧 bonus；气绝移除即重置。"""
    db.invocations["玉"] = InvocationDef(name="玉", unique="unique", power=1)
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    s0, s1 = pa.shikigami[0], pa.shikigami[1]  # 3/4 与 1/6
    g.attach_invocation("玉", player=0, target=Ref(player=0, shikigami=0))
    s0.invocations[0]["bonus"] = 1  # 数据通道外的测试注入："效果+1"
    assert s0.eff_power == 5  # 3 + power1 + bonus1
    g.attach_invocation("玉", player=0, target=Ref(player=0, shikigami=1))  # 同源再结附
    assert s0.invocations == [] and s0.eff_power == 3  # 旧条目唯一性移除
    assert s1.invocations[0]["bonus"] == 1  # 新条目继承旧 bonus
    assert s1.eff_power == 3  # 1 + power1 + bonus1
    _kill(g, 0, 1)
    assert s1.invocations == []  # 气绝移除：增强随之重置


def test_invocation_inv_mod(db, make_game):
    """inv_mod 修饰层（持有方牌手 ext）：eff = (快照+bonus)*mult+add，按灵咒名+
    持有者式神 id 条件命中；不限灵咒来源敌我（来源敌方的灵咒同样被持有方修饰）。"""
    db.invocations["玉"] = InvocationDef(name="玉", power=1)
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    s0, s1 = pa.shikigami[0], pa.shikigami[1]  # 100101 3/4 与 100102 1/6
    g.attach_invocation("玉", player=0, target=Ref(player=0, shikigami=0))
    assert s0.eff_power == 4
    pa.ext["inv_mod"] = [{"name": "玉", "mult": 2, "add": 1}]
    g._refresh_invocation_mods(0)
    assert s0.eff_power == 6  # 3 + (1*2+1)
    pa.ext["inv_mod"] = [{"name": "玉", "shikigami": 100102, "add": 5}]  # 持有者条件不命中
    g._refresh_invocation_mods(0)
    assert s0.eff_power == 4
    pa.ext["inv_mod"] = [{"name": "玉", "add": 2}]
    g.attach_invocation("玉", player=1, target=Ref(player=0, shikigami=1))  # 来源敌方
    # 结附末尾自动重算持有方修饰：两条目（含敌方来源）同被修饰
    assert s0.eff_power == 6 and s1.eff_power == 4  # 3+(1+2) / 1+(1+2)


def test_invocation_override_unique_and_attach_all(db, make_game):
    """inv_override 覆写（祈愿之翼通道）：unique 覆写为 shikigami_unique 后同式神
    再结附才移除、他式神共存；attach_all_friendly 改为己方全体在场式神结附。"""
    db.invocations["守护"] = InvocationDef(name="守护", unique="unique", power=1)
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1, 2: 1})  # 3 号位 0 级不在场
    pa.ext["inv_override"] = {"守护": {"unique": "shikigami_unique"}}
    g.attach_invocation("守护", player=0, target=Ref(player=0, shikigami=0))
    g.attach_invocation("守护", player=0, target=Ref(player=0, shikigami=1))
    assert len(pa.shikigami[0].invocations) == 1  # 覆写后不再是全场唯一：共存
    assert len(pa.shikigami[1].invocations) == 1
    g.attach_invocation("守护", player=0, target=Ref(player=0, shikigami=0))
    assert len(pa.shikigami[0].invocations) == 1  # 同式神再结附：旧的被移除（不能叠加）
    pa.ext["inv_override"] = {"守护": {"unique": "shikigami_unique",
                                       "attach_all_friendly": True}}
    g.attach_invocation("守护", player=0, target=Ref(player=0, shikigami=0))
    for i in (0, 1, 2):
        assert len(pa.shikigami[i].invocations) == 1  # 全体在场式神各结附一个（不叠加）
    assert pa.shikigami[3].invocations == []  # 未在场不结附


def test_invocation_attached_event_uid(db, make_game):
    """on_invocation_attached 载荷 uid = 灵咒条目 uid（局内对象身份）。"""
    db.invocations["刀鸣"] = InvocationDef(name="刀鸣", power=1)
    g = make_game()
    pa, pb = F.battle_setup(g)
    seen: list[dict] = []
    orig_emit = g.emit

    def spy(name, **kw):
        if name == "on_invocation_attached":
            seen.append(kw)
        return orig_emit(name, **kw)

    g.emit = spy
    g.attach_invocation("刀鸣", player=0, target=Ref(player=0, shikigami=0))
    entry = pa.shikigami[0].invocations[0]
    assert seen and seen[0]["uid"] == entry["uid"]


# ---------- 出击/战斗牌替换（伪关键字 replace_action:迟钝，跳跳哥哥） ----------

def _dull_inv(db, with_countdown: bool = False):
    """合成'迟钝'灵咒：眩晕（+ 可选倒计时块）。"""
    abilities = []
    if with_countdown:
        abilities = [F.block(F.Step(op="launch_attack"), countdown=2, once=True)]
    db.invocations["迟钝"] = InvocationDef(name="迟钝", keywords=["stun"],
                                           abilities=abilities)


def test_replace_action_assault(db, make_game):
    """跳跳哥哥"出击时改为结附'迟钝'"：完全替换动作——不进战斗流程（敌方牌手
    不掉血、攻击者不进战斗区），鬼火/出击次数照常消耗，改为对自身结附迟钝；
    结附后眩晕中不能再出击（替换只在无迟钝时实际发生）。"""
    _dull_inv(db)
    db.shikigami[100101] = F.shiki(100101, power=3, health=4,
                                   keywords=["replace_action:迟钝"])
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]
    orb0 = pa.orb
    g.apply({"op": "assault", "index": 0})
    assert pb.health == 30 and pa.combat_index is None  # 未发起攻击/未进战斗区
    assert pa.orb == orb0 - 1 and pa.assaults_left == 0  # 鬼火/出击次数照常消耗
    assert [e["name"] for e in s.invocations] == ["迟钝"] and s.is_stunned
    pa.orb = 3
    pa.assaults_left = 1
    with pytest.raises(Exception):  # 眩晕中不能出击
        g.apply({"op": "assault", "index": 0})


def test_replace_action_combat_card(db, make_game):
    """跳跳哥哥"使用战斗牌时改为结附'迟钝'"：战斗牌其余文本效果（steps）照常
    结算、仅战斗本身跳过（无战斗伤害、不进战斗区），牌入墓地。"""
    _dull_inv(db)
    db.shikigami[100101] = F.shiki(100101, power=3, health=4,
                                   keywords=["replace_action:迟钝"])
    db.cards[10010151] = F.card(  # 棺击位：战斗 +0/+0，附一个抽牌 step 验证照常结算
        10010151, card_type="combat", token=True,
        steps=[F.Step(op="draw", count=1)])
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]
    hand0 = len(pa.hand)
    F.play(g, 0, 10010151)
    assert pb.health == 30 and pa.combat_index is None  # 战斗跳过
    assert len(pa.hand) == hand0 + 1  # 其余 steps 照常（抽 1）
    assert [e["name"] for e in s.invocations] == ["迟钝"]
    assert any(c.id == 10010151 for c in pa.graveyard)  # 牌正常入墓


def test_replace_action_awaken_rebind(db, make_game):
    """觉醒·跳跳哥哥：冒号参数伪关键字按前缀换绑（移除基础侧、授予觉醒侧，
    不重复），觉醒后替换照常生效。"""
    _dull_inv(db)
    db.shikigami[100101] = F.shiki(100101, power=3, health=4,
                                   keywords=["replace_action:迟钝"])
    db.cards[10010152] = F.card(  # 觉醒·跳跳哥哥位（+10/+10 与本机制无关，置 0）
        10010152, subtype="awaken", level=2, token=True,
        keywords=["replace_action:迟钝"])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 2})
    s = pa.shikigami[0]
    assert s.perm_keywords == ["replace_action:迟钝"]
    F.play(g, 0, 10010152)
    assert s.awakened == 10010152
    assert s.perm_keywords == ["replace_action:迟钝"]  # 换绑不重复
    g.apply({"op": "assault", "index": 0})
    assert pb.health == 30 and [e["name"] for e in s.invocations] == ["迟钝"]


def test_play_gate_shikigami_countdown_free(db, make_game):
    """觉醒·跳跳哥哥"不能在跳跳哥哥有[倒计时]时使用"：play_condition
    {shikigami_countdown_free: <式神id>}——有倒计时（含迟钝结附的倒计时2）不可用，
    无倒计时可用。"""
    _dull_inv(db, with_countdown=True)
    db.cards[10010152] = F.card(10010152, subtype="awaken", level=2, token=True,
                                play_condition={"shikigami_countdown_free": 100101})
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 2})
    F.play(g, 0, 10010152)  # 无倒计时：可用
    g2 = make_game()
    pa2, pb2 = F.battle_setup(g2, levels={0: 2})
    g2.attach_invocation("迟钝", player=0, target=Ref(player=0, shikigami=0))  # 倒计时2
    with pytest.raises(Exception):
        F.play(g2, 0, 10010152)


def test_form_turn_start_damage_and_kill_countdown(db, make_game):
    """释煞阵（0928 正式服口径）：形态能力①每个回合开始时（双方回合都触发，
    无倒计时门控）对敌方所有角色造成1点伤害；②跳跳哥哥每消灭一个式神，他的
    [倒计时]-1（source_shikigami: self = 击杀者为持有者本人；无倒计时空操作，
    与集煞阵同 countdown_delta 通道）。"""
    db.shikigami[100101] = F.shiki(
        100101, power=3, health=4, faction="红莲",
        abilities=[F.block(
            F.Step(op="damage", amount=1, target=T(kind="all", pool="enemy_character")),
            when="on_turn_start"), F.block(
            F.Step(op="countdown_delta", amount=-1, target=T(kind="self")),
            when="on_shikigami_defeated",
            condition={"source_shikigami": "self"})])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 3})
    hp = [s.health for s in pb.shikigami]
    F.pass_turns(g, 1)  # 敌方回合开始：也触发（双方回合）
    assert [s.health for s in pb.shikigami] == [h - 1 for h in hp]
    assert pb.health == 29  # 敌方牌手也被打（enemy_character 池）
    F.pass_turns(g, 1)  # 己方回合开始：再触发一次
    assert [s.health for s in pb.shikigami] == [h - 2 for h in hp]
    assert pb.health == 28
    # 击杀者 = 持有者本人：倒计时-1（倒计时来自结附灵咒，同跳跳哥哥'迟钝'口径）
    _dull_inv(db, with_countdown=True)
    s = pa.shikigami[0]
    g.attach_invocation("迟钝", player=0, target=Ref(player=0, shikigami=0))  # 倒计时2
    assert s.countdown == 2
    pb.shikigami[1].health = 0
    g.check_defeated(Ref(player=1, shikigami=1), source=Ref(player=0, shikigami=0))
    g._drain_queue()  # 气绝事件为延时时机
    assert s.countdown == 1
    # 击杀者非本人（含无来源）：不减少
    pb.shikigami[2].health = 0
    g.check_defeated(Ref(player=1, shikigami=2), source=Ref(player=0, shikigami=1))
    _kill(g, 1, 3)
    g._drain_queue()
    assert s.countdown == 1


# ---------- 棺材占位实体（to_coffin / coffin_revive / 气绝旗标与形态 tag） ----------

def _coffin_def(db, cid: int = 10010199, assault_ids=()):
    """合成棺材占位实体（0/3 不能攻击，倒计时1 归零复活原式神）。"""
    db.shikigami[cid] = F.shiki(
        cid, name="棺材", kind="transform", power=0, health=3,
        no_attack=True, coffin_assault=list(assault_ids),
        abilities=[F.block(F.Step(op="coffin_revive", target=T(kind="self")),
                           countdown=1, once=True)])


def test_coffin_replace_on_defeat_flag(db, make_game):
    """不弃"使一个非召唤物式神获得'本回合气绝时替换为棺材'"（ext 旗标
    coffin_on_defeat=实体 id）：气绝结算完成后落准备区替换为棺材（0/3、倒计时1、
    属原牌手）；替换期间原式神的牌不可使用（transform_owner 口径）。"""
    _coffin_def(db)
    db.cards[10010151] = F.card(  # 不弃位：授予旗标
        10010151, token=True, target=T(kind="choose", pool="any_shikigami"),
        steps=[F.Step(op="bump_ext", key="coffin_on_defeat", value=10010199)])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    F.play(g, 0, 10010151, target=Ref(player=0, shikigami=1))
    s = pa.shikigami[1]  # 100102（1/6）
    _kill(g, 0, 1)
    c = pa.shikigami[1]
    assert c.id == 10010199 and not c.defeated and c.health == 3  # 替换为棺材
    assert c.countdown == 1 and c.countdown_once  # 倒计时1
    assert pa.combat_index is None  # 气绝替换落准备区
    with pytest.raises(Exception):  # 原式神的牌不可使用
        F.play(g, 0, 10010201)


def test_coffin_delayed_transform_after_kill_ledger(db, make_game):
    """裁决(1) 气绝时序核验：跳跳哥哥"将气绝时变棺材" = 气绝前1 赋予
    "'气绝后/消灭后'延时触发：变形为棺材"，两时机之间为"计入击杀"——
    气绝后延时能力执行时击杀账本已记账（kill_count_ge 门控通过、增益生效），
    且此时受害者尚未变形（延时能力写在受害者身上的 ext 被随后的 to_coffin
    状态替换抹掉，最终棺材不携带该探针）。"""
    _coffin_def(db)
    db.shikigami[100101].ability = F.block(  # 击杀者侧"气绝后"延时能力
        F.Step(op="bump_ext", key="probe", value=1,
               target=T(kind="context", key="victim")),
        F.Step(op="attack_buff", power=5, target=T(kind="self")),
        when="on_shikigami_defeated", condition={"kill_count_ge": 1})
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    pa.shikigami[1].ext["coffin_on_defeat"] = 10010199
    pa.shikigami[1].health = 0
    g.check_defeated(Ref(player=0, shikigami=1), source=Ref(player=1, shikigami=0))
    g._drain_queue()
    assert pb.kill_total == 1
    assert pb.shikigami[0].temp_power == 5  # 延时能力执行时账本已计入击杀
    c = pa.shikigami[1]
    assert c.id == 10010199 and not c.defeated  # 延时变形最终生成棺材
    assert "probe" not in c.ext  # 延时能力先于变形执行：探针随状态替换被抹掉


def test_coffin_on_defeat_emits_defeat_event_and_kill(db, make_game):
    """入棺路径裁决（全卡盘点 1(4)）："气绝时改为变形为棺材"不终止原气绝事件——
    旗标路径照常走完气绝流程（发 on_shikigami_defeated、计入击杀账本
    kill_total/kill_by），棺材在"气绝后"延时时机变形生成。"""
    _coffin_def(db)
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    pa.shikigami[1].ext["coffin_on_defeat"] = 10010199
    seen: list[dict] = []
    orig_emit = g.emit

    def spy(name, **kw):
        if name == "on_shikigami_defeated":
            seen.append(kw)
        return orig_emit(name, **kw)

    g.emit = spy
    kills0 = pb.kill_total
    s = pa.shikigami[1]
    s.health = 0
    g.check_defeated(Ref(player=0, shikigami=1), source=Ref(player=1, shikigami=0))
    g._drain_queue()
    assert pb.kill_total == kills0 + 1         # 计入击杀账本
    assert pb.kill_by.get(100101) == 1         # 按来源实体数据 id 分桶
    assert seen and seen[0]["victim"] == Ref(player=0, shikigami=1)  # 气绝事件照发
    c = pa.shikigami[1]
    assert c.id == 10010199 and not c.defeated  # 气绝后延时变形为棺材


def test_coffin_form_tag(db, make_game):
    """罡身阵"跳跳哥哥气绝时，改为将其替换为'棺材'"：形态 tags
    `coffin_on_defeat:<实体id>` 通道（旗标在形态消灭前捕获）。"""
    _coffin_def(db)
    db.cards[10010151] = F.card(10010151, card_type="form", form_power=7,
                                form_health=6, token=True,
                                tags=["coffin_on_defeat:10010199"])
    g = make_game()
    pa, pb = F.battle_setup(g)
    F.play(g, 0, 10010151)
    _kill(g, 0, 0)
    c = pa.shikigami[0]
    assert c.id == 10010199 and not c.defeated and c.form is None  # 形态已消灭、入棺


def test_coffin_countdown_revive(db, make_game):
    """棺材倒计时1 在所属方回合开始 -1；归零→移除棺材、原式神按正常复活进场
    （基础身材满血、等级/永久修正保留；非跳跳家族不发动攻击）。"""
    _coffin_def(db)
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    s = pa.shikigami[1]  # 100102（1/6）
    s.perm_power = 2  # 永久修正跨气绝/棺材保留
    s.ext["coffin_on_defeat"] = 10010199
    _kill(g, 0, 1)
    assert pa.shikigami[1].id == 10010199
    hp_b = pb.health
    F.pass_turns(g, 1)  # 敌方回合：棺材不倒计时
    assert pa.shikigami[1].id == 10010199
    F.pass_turns(g, 1)  # 己方回合开始：1→0 归零复活
    r = pa.shikigami[1]
    assert r.id == 100102 and not r.defeated and r.health == r.max_health == 6
    assert r.perm_power == 2 and r.level == 1  # 正常复活口径
    assert pb.health == hp_b  # 非跳跳家族：不发动攻击


def test_coffin_family_assault_unyielding(db, make_game):
    """棺材归零复活跳跳家族（coffin_assault 名单）：立刻发动攻击且本次战斗获得
    [不屈]——受致死反击留 1 血存活。"""
    _coffin_def(db, assault_ids=[100101])
    g = make_game()
    pa, pb = F.battle_setup(g)
    pa.shikigami[0].ext["coffin_on_defeat"] = 10010199
    _kill(g, 0, 0)
    es = pb.shikigami[0]  # 敌方战斗区放一个高力量式神（反击致死）
    es.temp_power += 10
    F.pass_turns(g, 1)  # 进敌方回合（棺材不倒计时）
    F.move(g, 1, 0)  # 敌方回合内入战斗区（其回合开始移回后才放置，避免被移回）
    hp_e = es.health
    F.pass_turns(g, 1)  # 回己方回合开始：归零复活 + 立刻攻击
    r = pa.shikigami[0]
    assert r.id == 100101 and not r.defeated
    assert es.health == hp_e - 3  # 攻击造成 3（基础力量）
    assert r.health == 1  # 反击 13 致死 → [不屈] 留 1
    assert pa.combat_index == 0  # 攻击者进战斗区


def test_coffin_destroyed_visual_restores_defeated_countdown(db, make_game):
    """棺材被击杀（定案(8)）：原式神保持气绝、按正常气绝倒计时复活（棺材移除
    不复活），**会有气绝事件、计入击杀账本**（入棺时按原式神已结算过一次，
    击破棺材再结算一次）。"""
    _coffin_def(db)
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    pa.shikigami[1].ext["coffin_on_defeat"] = 10010199
    kills0 = pb.kill_total
    _kill(g, 0, 1)
    assert pb.kill_total == kills0  # 无来源气绝不记击杀（对照）
    seen: list[dict] = []
    orig_emit = g.emit

    def spy(name, **kw):
        if name == "on_shikigami_defeated":
            seen.append(kw)
        return orig_emit(name, **kw)

    g.emit = spy
    c = pa.shikigami[1]
    c.health = 0
    g.state.timeline.clear()
    g.check_defeated(Ref(player=0, shikigami=1), source=Ref(player=1, shikigami=0))
    r = pa.shikigami[1]
    assert r.id == 100102 and r.defeated  # 原式神保持气绝
    assert r.revive_countdown == g.config.revive_countdown  # 倒计时重置为正常值
    assert pb.kill_total == kills0 + 1  # 击破棺材计入击杀账本
    assert pb.kill_by.get(100101) == 1  # 按来源实体数据 id 分桶
    assert seen and seen[0]["victim"] == Ref(player=0, shikigami=1)  # 气绝事件照发
    visual = [entry for entry in g.state.timeline
              if entry.get("v") == "countdown" and entry.get("p") == 0
              and entry.get("s") == 1]
    assert len(visual) == 1
    assert visual[0]["r"]["defeated"] is True
    assert visual[0]["r"]["revive_countdown"] == g.config.revive_countdown
    assert visual[0]["r"]["revive_pending"] is False
    g._drain_queue()


def test_coffin_mass_replace(db, make_game):
    """死而复生"将所有己方气绝的式神替换为'棺材'"（to_coffin 目标池
    friendly_defeated）：全体气绝者同时入棺。"""
    _coffin_def(db)
    db.cards[10010151] = F.card(  # 死而复生位（气绝时可用标记为数据侧，dummy 省略）
        10010151, token=True,
        steps=[F.Step(op="to_coffin", into=10010199,
                      target=T(kind="all", pool="friendly_defeated"))])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1, 2: 1})
    _kill(g, 0, 1)
    _kill(g, 0, 2)
    F.play(g, 0, 10010151)
    assert pa.shikigami[1].id == 10010199 and pa.shikigami[2].id == 10010199
    assert pa.shikigami[0].id == 100101  # 存活者不受影响


def test_coffin_keep_combat(db, make_game):
    """棺封"消灭一个式神。若该式神不是召唤物，将其替换为'棺材'"（destroy +
    to_coffin keep_combat）：对战斗区敌方式神，棺材进其战斗区。"""
    _coffin_def(db)
    db.cards[10010151] = F.card(  # 棺封位
        10010151, token=True, target=T(kind="choose", pool="enemy_shikigami"),
        steps=[F.Step(op="destroy"),
               F.Step(op="to_coffin", into=10010199, keep_combat=True)])
    g = make_game()
    pa, pb = F.battle_setup(g)
    F.move(g, 1, 0)  # 敌方式神入战斗区
    F.play(g, 0, 10010151, target=Ref(player=1, shikigami=0))
    c = pb.shikigami[0]
    assert c.id == 10010199 and not c.defeated
    assert pb.combat_index == 0  # 棺材进其战斗区（属原牌手）


def test_coffin_destroyed_not_retrigger_coffin(db, make_game):
    """棺葬（协战子卡）"己方基础式神气绝时变为'棺材'"：from_coffin_not 门控——
    棺材被击破的气绝事件（payload from_coffin=True）不再触发变棺；普通基础式神
    气绝照常触发（每回合一次 turn_mark 门控不变）。"""
    _coffin_def(db)
    db.cards[10010151] = F.card(  # 棺葬位：幻境承载能力
        10010151, card_type="field", token=True, intensity=5,
        abilities=[F.block(
            F.Step(op="turn_mark", key="guanzang"),
            F.Step(op="to_coffin", into=10010199,
                   target=T(kind="context", key="victim")),
            when="on_shikigami_defeated",
            condition={"victim_side": "friendly", "summon": False,
                       "from_coffin_not": True,
                       "turn_mark_not": "guanzang"})])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1, 2: 1})
    # 棺材被击破（棺葬未进场时旗标入棺）：from_coffin 事件不触发——
    # turn_mark 未消费，若误触发座次会立刻再变棺
    pa.shikigami[1].ext["coffin_on_defeat"] = 10010199
    _kill(g, 0, 1)
    assert pa.shikigami[1].id == 10010199
    F.play(g, 0, 10010151)  # 棺葬进场
    c = pa.shikigami[1]
    c.health = 0
    g.check_defeated(Ref(player=0, shikigami=1),
                     source=Ref(player=1, shikigami=0))
    g._drain_queue()
    r = pa.shikigami[1]
    assert r.id == 100102 and r.defeated  # 原式神保持气绝，未再变棺
    assert "guanzang" not in pa.ext.get("turn_marks", {})  # 收集阶段即被拦截
    _kill(g, 0, 2)  # 对照：普通基础式神气绝照常触发变棺
    g._drain_queue()
    assert pa.shikigami[2].id == 10010199


# ---------- 薰攻击账本（player ext last_attacker / context 目标键 last_attacker） ----------

def _guardian_inv(db):
    db.invocations["鸮之守护"] = InvocationDef(name="鸮之守护", unique="unique")


def _xun_ability(db, sid: int = 100102):
    """合成薰基础能力：己方回合结束时，使本回合最后一个攻击的式神结附守护。"""
    db.shikigami[sid] = F.shiki(
        sid, power=2, health=4, faction="紫岩",
        ability=F.block(
            F.Step(op="attach_invocation", name="鸮之守护",
                   target=T(kind="context", key="last_attacker")),
            when="on_turn_end", condition={"active": "self"}))


def test_last_attacker_ledger(db, make_game):
    """薰"己方回合结束时，使你本回合最后一个攻击的式神结附'鸮之守护'"：
    仅攻击（主动出击/战斗牌）记账——使用非战斗牌与效果发起的攻击不记账；
    最后一个攻击者结附；账本空则无事。"""
    _guardian_inv(db)
    _xun_ability(db)
    db.cards[10010151] = F.card(  # 战斗牌（+0/+0）
        10010151, card_type="combat", token=True)
    db.cards[10010251] = F.card(  # 效果发起攻击（origin="effect" 不记账）
        10010251, token=True, steps=[F.Step(op="launch_attack")])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1, 2: 1})
    F.set_level(g, 0, 1)
    F.play(g, 0, 10010101)  # 用牌（非战斗牌）不记账
    F.play(g, 0, 10010251)  # 座次1 效果发起的攻击也不记账
    F.pass_turns(g, 1)  # 己方回合结束：账本空 → 无事
    assert all(not s.invocations for s in pa.shikigami)
    F.pass_turns(g, 1)  # 敌方回合结束，回到己方
    F.play(g, 0, 10010151)  # 战斗牌记账（座次0）
    g.apply({"op": "assault", "index": 2})  # 出击覆盖账本（最后攻击者 = 座次2）
    F.pass_turns(g, 1)
    assert [e["name"] for e in pa.shikigami[2].invocations] == ["鸮之守护"]
    assert pa.shikigami[0].invocations == []


def test_last_attacker_clear_and_defeated_gate(db, make_game):
    """账本边界：己方回合开始清除（上回合攻击不带入）；最后攻击者已气绝/离场时
    不结附（context 目标 in_play 门控）。"""
    _guardian_inv(db)
    _xun_ability(db)
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1, 2: 1})
    g.apply({"op": "assault", "index": 0})
    F.pass_turns(g, 2)  # 经敌方回合回到己方：账本已清（期间座次0结附过守护）
    assert pa.ext.get("last_attacker") is None
    pa.shikigami[0].invocations.clear()  # 清掉上一周期结附，便于断言本周期无新结附
    g.apply({"op": "assault", "index": 2})  # 座次2 攻击后气绝
    _kill(g, 0, 2)
    F.pass_turns(g, 1)  # 己方回合结束：最后攻击者不在场 → 不结附
    assert all(not s.invocations for s in pa.shikigami)


def test_attack_trigger_before_combat(db, make_game):
    """觉醒·薰"当你的式神攻击时，结附'鸮之守护'"：触发时机 = 攻击事件流程"攻击前"
    （on_before_assault，优先级 1——结附先于战斗伤害，守护减伤赶上本次交战反击）；
    战斗牌攻击同样走该时机。"""
    db.invocations["鸮之守护"] = InvocationDef(
        name="鸮之守护", unique="unique",
        abilities=[F.block(F.Step(op="reduce_damage", amount=1,
                                  condition={"victim_shikigami": "self"}),
                           when="on_damage_start")])
    db.shikigami[100102] = F.shiki(
        100102, power=1, health=6, faction="紫岩",
        abilities=[F.block(
            F.Step(op="attach_invocation", name="鸮之守护",
                   target=T(kind="context", key="attacker")),
            when="on_before_assault", priority=1,
            condition={"attacker_side": "friendly"})])
    db.cards[10010151] = F.card(  # 战斗牌（+0/+0）
        10010151, card_type="combat", token=True)
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1, 2: 1})
    F.set_level(g, 0, 1)
    # 出击侧：出击前结附 → 敌方 3 力量反击被守护减为 2
    F.move(g, 1, 0)  # 敌方 100101（3/4）入战斗区
    s2 = pa.shikigami[2]  # 100103 2/6
    g.apply({"op": "assault", "index": 2})
    assert [e["name"] for e in s2.invocations] == ["鸮之守护"]
    assert s2.health == 4  # 6 - (3-1)——结附先于战斗伤害
    # 战斗牌侧：战斗牌攻击也走"攻击前"时机（敌方 100101 交战后被击杀，反击并行照发）
    s0 = pa.shikigami[0]  # 100101 3/4
    F.play(g, 0, 10010151)
    assert [e["name"] for e in s0.invocations] == ["鸮之守护"]
    assert s0.health == 2  # 4 - (3-1)——反击同样被守护减伤


def test_assault_attacker_invocation_turn_count(db, make_game):
    """鸮鸣（协战子卡）口径："每当己方具'鸮之守护'的式神发起攻击时，该式神获得
    +1力量直到回合结束"——attacker_has_invocation 门控=攻击者本人结附（场上另有
    结附者不顶用）；"若是本回合第二次触发则抽一张牌"——turn_mark count 通道累计
    本回合触发次数 + turn_count_eq 恰第 2 次抽牌（收集阶段求值：第 2 次攻击事件
    收集时计数=1），第 3 次起不再抽、跨回合计数清除。"""
    _guardian_inv(db)
    db.cards[10010151] = F.card(  # 鸮鸣位：幻境承载两块能力
        10010151, card_type="field", token=True, intensity=5,
        abilities=[F.block(
            F.Step(op="buff_power", amount=1, scope="turn",
                   target=T(kind="context", key="attacker")),
            F.Step(op="turn_mark", key="xiaoming", count=True),
            when="on_before_assault",
            condition={"attacker_side": "friendly",
                       "attacker_has_invocation": "鸮之守护"}), F.block(
            F.Step(op="draw", count=1),
            when="on_before_assault",
            condition={"attacker_side": "friendly",
                       "attacker_has_invocation": "鸮之守护",
                       "turn_count_eq": {"key": "xiaoming", "count": 1}})])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    F.play(g, 0, 10010151)  # 幻境进场
    g.attach_invocation("鸮之守护", player=0, target=Ref(player=0, shikigami=0))
    s0, s1 = pa.shikigami[0], pa.shikigami[1]  # 3/4（结附）与 1/6（未结附）
    g.apply({"op": "assault", "index": 1})  # 未结附者攻击：门控拦截（不计数）
    assert s1.temp_power == 0 and "xiaoming" not in pa.ext.get("turn_marks", {})
    pa.assaults_left, pa.orb = 3, 3
    hands = len(pa.hand)
    g.apply({"op": "assault", "index": 0})  # 第 1 次触发：+1 力量，不抽
    assert s0.temp_power == 1 and len(pa.hand) == hands
    g.apply({"op": "assault", "index": 0})  # 第 2 次触发：再 +1 + 恰第 2 次抽 1
    assert s0.temp_power == 2 and len(pa.hand) == hands + 1
    g.apply({"op": "assault", "index": 0})  # 第 3 次触发：再 +1，不再抽（恰等口径）
    assert s0.temp_power == 3 and len(pa.hand) == hands + 1
    F.pass_turns(g, 2)  # 跨回合：计数与当回合增益清除（回合开始照常抽牌）
    assert s0.temp_power == 0 and "xiaoming" not in pa.ext.get("turn_marks", {})
    hands2 = len(pa.hand)
    g.apply({"op": "assault", "index": 0})  # 新回合第 1 次：不抽
    assert len(pa.hand) == hands2


# ---------- 干扰投掷禁伤（ext no_damage_vs_inv）与灵咒过滤/条件键 ----------

def test_no_damage_vs_invocation(db, make_game):
    """干扰投掷"使其本回合不能对结附'鸮之守护'的式神造成伤害"（定案(7)：结附
    己方牌手的一回合效果）：牌手 ext 列表条目记录目标式神身份，被限定者对结附者的
    一切伤害（战斗/效果）无效——**气绝/复活不丢失**；对未结附者照常；半回合边界
    清除。"""
    from core.model import ExecContext
    _guardian_inv(db)
    db.cards[10010151] = F.card(  # 干扰投掷位：对敌方式神施 debuff（结附己方牌手）
        10010151, token=True, target=T(kind="choose", pool="enemy_shikigami"),
        steps=[F.Step(op="bump_ext", key="no_damage_vs_inv", value="鸮之守护",
                      host="controller", append=True, with_ref=True)])
    db.cards[10010251] = F.card(  # 敌方伤害牌（干扰其效果伤害）
        10010251, shikigami=100102, token=True,
        target=T(kind="choose", pool="enemy_shikigami"),
        steps=[F.Step(op="damage", amount=2)])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    g.attach_invocation("鸮之守护", player=0, target=Ref(player=0, shikigami=0))
    F.play(g, 0, 10010151, target=Ref(player=1, shikigami=0))  # debuff 敌方座次0
    assert pa.ext["no_damage_vs_inv"] == [{"value": "鸮之守护", "ref": [1, 0]}]
    assert pb.shikigami[0].ext.get("no_damage_vs_inv") is None  # 不再挂式神 ext
    # 效果伤害：对结附者无效、对未结附者照常
    g._resolve_block(db.cards[10010251].effects, ExecContext(
        controller=1, source=Ref(player=1, shikigami=0),
        chosen=[Ref(player=0, shikigami=0)]))
    assert pa.shikigami[0].health == 4  # 无效
    g._resolve_block(db.cards[10010251].effects, ExecContext(
        controller=1, source=Ref(player=1, shikigami=0),
        chosen=[Ref(player=0, shikigami=1)]))
    assert pa.shikigami[1].health == 4  # 6 - 2 照常
    # 目标式神气绝→复活后禁伤仍在（牌手结附不随式神气绝丢失，定案(7)）
    _kill(g, 1, 0)
    g._revive(pb, 1, 0)
    g._resolve_block(db.cards[10010251].effects, ExecContext(
        controller=1, source=Ref(player=1, shikigami=0),
        chosen=[Ref(player=0, shikigami=0)]))
    assert pa.shikigami[0].health == 4  # 复活后仍无效
    # 战斗伤害：敌方 debuff 持有者出击打在结附者身上无效（反击照常）
    F.move(g, 0, 0)  # 结附者入战斗区
    F.pass_turns(g, 1)  # 进敌方回合（debuff 在任一回合开始清除？——见下行断言）
    es = pb.shikigami[0]
    assert pa.ext.get("no_damage_vs_inv") is None  # 半回合边界已清除
    g.apply({"op": "assault", "index": 0})
    assert pa.shikigami[0].health == 1  # 清除后正常受战斗伤害 3
    assert es.health == 1  # 反击 3 照常
    # 同回合内（响应场景：敌方回合中施加，持续到他回合结束）
    g2 = make_game()
    pa2, pb2 = F.battle_setup(g2, levels={0: 1, 1: 1})
    g2.attach_invocation("鸮之守护", player=0, target=Ref(player=0, shikigami=0))
    F.move(g2, 0, 0)
    F.pass_turns(g2, 1)  # 进敌方回合
    # 模拟响应期施加（结附己方牌手 pa2，限定攻击者 pb2 座次0）
    pa2.ext.setdefault("no_damage_vs_inv", []).append(
        {"value": "鸮之守护", "ref": [1, 0]})
    g2.apply({"op": "assault", "index": 0})
    assert pa2.shikigami[0].health == 4  # 战斗伤害无效
    assert pb2.shikigami[0].health == 1  # 反击照常（结附者无 debuff）


def test_has_invocation_filter(db, make_game):
    """目标过滤键 has_invocation：结附指定灵咒的式神入池；same_source 同源限定
    （决意"你结附'鸮之守护'的式神"——结附来源所属牌手须为控制者）。"""
    db.invocations["鸮之守护"] = InvocationDef(name="鸮之守护")  # 非唯一，便于多源共存
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    g.attach_invocation("鸮之守护", player=0, target=Ref(player=0, shikigami=0))
    g.attach_invocation("鸮之守护", player=1, target=Ref(player=1, shikigami=0))
    g.attach_invocation("鸮之守护", player=1,  # 敌方来源结附到我方式神（无尽剑狱类）
                        target=Ref(player=0, shikigami=1))
    spec = T(kind="choose", pool="any_shikigami", has_invocation="鸮之守护")
    refs = targets_mod.spec_pool_refs(g, spec, 0, targeted=True)
    got = sorted((r.player, r.shikigami) for r in refs)
    assert got == [(0, 0), (0, 1), (1, 0)]
    same = T(kind="choose", pool="friendly_shikigami",
             has_invocation={"name": "鸮之守护", "same_source": True})
    refs = targets_mod.spec_pool_refs(g, same, 0, targeted=True)
    assert refs == [Ref(player=0, shikigami=0)]  # 仅同源（我方结附的）


def test_invocation_on_field_condition(db, make_game):
    """条件键 invocation_on_field（麓鸣·袭[增强]"若场上已有己方的
    '八尺琼曲玉'"）：己方式神在场结附该灵咒才通过（不限结附来源）。"""
    db.invocations["八尺琼曲玉"] = InvocationDef(name="八尺琼曲玉", unique="unique",
                                                 power=1)
    db.cards[10010151] = F.card(
        10010151, token=True,
        steps=[F.Step(op="draw", count=1,
                      condition={"invocation_on_field": "八尺琼曲玉"})])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1})
    hand0 = len(pa.hand)
    F.play(g, 0, 10010151)  # 场上无：步骤跳过
    assert len(pa.hand) == hand0
    g.attach_invocation("八尺琼曲玉", player=0, target=Ref(player=0, shikigami=0))
    F.play(g, 0, 10010151)  # 已有：步骤执行
    assert len(pa.hand) == hand0 + 1


# ---------- 条件光环（stat_aura kind=friendly_invocation，薰形态系列） ----------

def test_friendly_invocation_aura(db, make_game):
    """鸮之利爪/鸮之警惕型条件光环：己方在场且结附'鸮之守护'（不限结附来源）的
    式神 +2 力量并获得[帷幕]；灵咒移除或形态离场后自动撤销（身材读取时求值，
    关键字由 reconcile 差额授予/撤销）。"""
    _guardian_inv(db)
    db.cards[10010151] = F.card(  # 薰形态位：结附'鸮之守护'的己方式神 +2 力量、[帷幕]
        10010151, card_type="form", form_power=1, form_health=5, token=True,
        steps=[F.Step(op="stat_aura", kind="friendly_invocation",
                      name="鸮之守护", power=2, keywords=["veil"])])
    db.cards[10010153] = F.card(  # 顶掉形态用
        10010153, card_type="form", form_power=2, form_health=4, token=True)
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    s0, s1 = pa.shikigami[0], pa.shikigami[1]  # 3/4 与 1/6
    F.play(g, 0, 10010151)  # 形态结附 s0
    assert s0.eff_power == 1 and "veil" not in s0.keywords  # 未结附灵咒：光环不生效
    g.attach_invocation("鸮之守护", player=0, target=Ref(player=0, shikigami=1))
    assert s1.eff_power == 3 and "veil" in s1.keywords  # 1+2
    assert s0.eff_power == 1 and "veil" not in s0.keywords  # 持有者自身未结附不生效
    g.attach_invocation("鸮之守护", player=1,  # 来源敌方也算（不限结附来源）
                        target=Ref(player=0, shikigami=0))
    assert s0.eff_power == 3 and "veil" in s0.keywords
    # 灵咒移除：光环与关键字撤销（reconcile 挂在读取刷新点；直移除后手动刷新模拟）
    g._remove_invocation(s1, s1.invocations[0], reason="测试")
    g._refresh_stat_auras()
    assert s1.eff_power == 1 and "veil" not in s1.keywords
    # 形态离场：scope=form 光环移除，s0 上的加攻与[帷幕]同步撤销（出牌发事件刷新）
    F.play(g, 0, 10010153)
    assert s0.eff_power == 2 and "veil" not in s0.keywords


def test_player_aura_assault_invocation(db, make_game):
    """琼玉镇海（协战子卡）"本局游戏结附'八尺琼曲玉'式神攻击时使攻击目标获得
    2破甲"：牌手级"本局游戏"通道（player_aura，once_key 防重复登记）——覆盖
    后续其他来源的结附、不绑定本次被选者；attacker_has_invocation=攻击者本人
    结附门控（未结附者攻击不触发）。"""
    db.invocations["八尺琼曲玉"] = InvocationDef(name="八尺琼曲玉", unique="unique")
    db.cards[10010151] = F.card(  # 琼玉镇海位：结附 + 牌手级监听
        10010151, token=True, target=T(kind="choose", pool="friendly_shikigami"),
        steps=[F.Step(op="attach_invocation", name="八尺琼曲玉"),
               F.Step(op="player_aura", once_key="qiongyu",
                      when="on_before_assault",
                      condition={"attacker_side": "friendly",
                                 "attacker_has_invocation": "八尺琼曲玉",
                                 "victim_has_fragile": False},
                      steps=[{"op": "gain_shield", "amount": 2, "kind": "fragile",
                              "target": {"kind": "context", "key": "victim"}}])])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    F.move(g, 1, 0)  # 敌方座次0 入战斗区（挨打目标）
    F.play(g, 0, 10010151, target=Ref(player=0, shikigami=0))
    es = pb.shikigami[0]  # 3/4
    es.health += 10  # 防战斗结算气绝干扰断言（当前生命直接加）
    hp = es.health
    g.apply({"op": "assault", "index": 1})  # 未结附者（力量1）攻击：门控拦截
    assert es.health == hp - 1 and es.shield == 0
    pa.assaults_left, pa.orb = 1, 1
    hp = es.health
    g.apply({"op": "assault", "index": 0})  # 结附者（力量3）攻击：2 破甲 → 3+2=5 伤
    assert es.health == hp - 5  # 破甲受伤即消耗，断言走伤害量
    g.attach_invocation("八尺琼曲玉", player=0,  # 后续来源结附另一式神（挤掉座次0）
                        target=Ref(player=0, shikigami=1))
    pa.assaults_left, pa.orb = 1, 1
    hp = es.health
    g.apply({"op": "assault", "index": 1})  # 牌手级通道：后续结附者攻击同样触发
    assert es.health == hp - 3  # 1+2


# ---------- inv_mod 能力登记/离场（大岳丸"八尺琼曲玉结附于大岳丸时效果+1"） ----------

def test_inv_mod_ability_scope(db, make_game):
    """on_ability_enter 登记 scope="ability" 灵咒修饰（大岳丸基础/觉醒型）：
    能力进场注册、按持有者式神 id 过滤修饰、气绝随能力离场清除、复活重新进场
    恢复。"""
    db.invocations["八尺琼曲玉"] = InvocationDef(name="八尺琼曲玉", power=1)
    db.shikigami[100101] = F.shiki(100101, abilities=[F.block(
        F.Step(op="inv_mod", name="八尺琼曲玉", shikigami=100102, add=1),
        when="on_ability_enter", condition={"target_shikigami": "self"})])
    g = make_game()  # 开局最左升 1 级：100101 能力进场即登记（双方座次0同 id，互不影响）
    pa, pb = F.battle_setup(g, levels={1: 1})
    s0, s1 = pa.shikigami[0], pa.shikigami[1]  # 100101 3/4 与 100102 1/6
    g.attach_invocation("八尺琼曲玉", player=0, target=Ref(player=0, shikigami=0))
    assert s0.eff_power == 4  # 持有者过滤（100102）不命中：3+1 不修饰
    g.attach_invocation("八尺琼曲玉", player=0, target=Ref(player=0, shikigami=1))
    assert s1.eff_power == 3  # 1+(1+1)
    _kill(g, 0, 0, countdown=1)  # 能力持有者气绝：scope="ability" 条目清除并重算
    assert s1.eff_power == 2
    F.pass_turns(g, 2)  # 回到己方回合开始：复活 → 能力重新进场登记
    assert not s0.defeated and s1.eff_power == 3


# ---------- 结附灵咒击杀加成（inv_bonus_on_kill，觉醒·大岳丸） ----------

def test_inv_bonus_on_kill(db, make_game):
    """觉醒·大岳丸"当结附'八尺琼曲玉'的己方式神击杀敌方式神时，'八尺琼曲玉'
    效果+1"：使用时赋予牌手规则表（不随气绝失效）；击杀后击杀者身上该灵咒
    bonus += add 并重算修饰层；未结附灵咒的击杀不加。"""
    db.invocations["八尺琼曲玉"] = InvocationDef(name="八尺琼曲玉", unique="unique",
                                                 power=1)
    db.cards[10010151] = F.card(
        10010151, token=True,
        steps=[F.Step(op="inv_bonus_on_kill", inv="八尺琼曲玉", add=1)])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    F.play(g, 0, 10010151)
    s0 = pa.shikigami[0]
    g.attach_invocation("八尺琼曲玉", player=0, target=Ref(player=0, shikigami=0))
    assert s0.eff_power == 4  # 3+1
    t = pb.shikigami[0]  # 敌方座次0 3/4
    t.health = 0
    g.check_defeated(Ref(player=1, shikigami=0), source=Ref(player=0, shikigami=1))
    assert s0.invocations[0]["bonus"] == 0  # 击杀者未结附该灵咒：不加
    t2 = pb.shikigami[1]  # 敌方座次1 1/6
    t2.health = 0
    g.check_defeated(Ref(player=1, shikigami=1), source=Ref(player=0, shikigami=0))
    assert s0.invocations[0]["bonus"] == 1  # 结附者击杀：+1
    assert s0.eff_power == 5  # 3+(1+bonus1)


# ---------- 结附追加关键字（attach_invocation grant_keywords，无尽剑狱持续眩晕） ----------

def test_attach_invocation_grant_keywords(db, make_game):
    """无尽剑狱"并于结附期间使其持续[眩晕]"：attach_invocation 的 grant_keywords
    参数经 op 透传——stun 走灵咒眩晕条目通道（不随回合批次过期、灵咒移除即解），
    灵咒本体不带关键字。"""
    db.invocations["剑狱"] = InvocationDef(name="剑狱")
    db.cards[10010151] = F.card(
        10010151, token=True, target=T(kind="choose", pool="enemy_shikigami"),
        steps=[F.Step(op="attach_invocation", name="剑狱",
                      grant_keywords=["stun"])])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1})
    es = pb.shikigami[0]
    F.play(g, 0, 10010151, target=Ref(player=1, shikigami=0))
    assert es.is_stunned
    F.pass_turns(g, 2)  # 跨双方回合开始：不过期
    assert es.is_stunned
    g._remove_invocation(es, es.invocations[0], reason="测试")
    assert not es.is_stunned  # 灵咒移除即解


# ---------- 持有者灵咒门控（holder_has_invocation，棺击降级口径） ----------

def test_holder_has_invocation_condition(db, make_game):
    """棺击"持有'迟钝'期间"降级门控：delay_grant（uses=99）延迟能力仅在持有者
    结附'迟钝'期间触发；未结附不触发、移除后不再触发。"""
    _dull_inv(db)
    db.cards[10010151] = F.card(
        10010151, token=True,
        steps=[F.Step(op="delay_grant", when="on_turn_start",
                      condition={"player": "self", "holder_has_invocation": "迟钝"},
                      uses=99,
                      steps=[{"op": "damage", "amount": 1,
                              "target": {"kind": "all", "pool": "enemy_player"}}])])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1})
    pb.shield = 0
    hp0 = pb.health
    F.play(g, 0, 10010151)  # 跳跳哥哥位登记延迟能力
    F.pass_turns(g, 2)  # 己方回合开始一次：无'迟钝'不触发
    assert pb.health == hp0
    g.attach_invocation("迟钝", player=0, target=Ref(player=0, shikigami=0))
    F.pass_turns(g, 2)  # 触发 1 次
    assert pb.health == hp0 - 1
    F.pass_turns(g, 2)  # uses=99：再次触发
    assert pb.health == hp0 - 2
    s0 = pa.shikigami[0]
    g._remove_invocation(s0, s0.invocations[0], reason="测试")
    F.pass_turns(g, 2)  # '迟钝'移除后不再触发
    assert pb.health == hp0 - 2


# ---------- 响应条件（victim_has_invocation，干扰投掷端到端） ----------

def test_response_victim_has_invocation(db, make_game):
    """干扰投掷响应端到端：on_before_assault + victim_has_invocation——敌方攻击
    结附'鸮之守护'的式神时自动响应，对攻击者施禁伤 debuff（本次攻击伤害无效、
    反击照常）；攻击未结附者不触发。"""
    _guardian_inv(db)
    db.cards[10010151] = F.card(
        10010151, cost=1, keywords=["trigger"], token=True,
        when="on_before_assault",
        block_kw={"condition": {"attacker_side": "enemy",
                                "victim_has_invocation": "鸮之守护"}},
        steps=[F.Step(op="bump_ext", key="no_damage_vs_inv", value="鸮之守护",
                      host="controller", append=True, with_ref=True,
                      target=T(kind="context", key="attacker"))])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1})
    g.attach_invocation("鸮之守护", player=0, target=Ref(player=0, shikigami=0))
    F.move(g, 0, 0)  # 结附者入战斗区
    F.give(g, 0, 10010151)
    F.pass_turns(g, 1)  # 进敌方回合
    g.apply({"op": "assault", "index": 0})  # B0 3/4 出击结附者
    assert pa.shikigami[0].health == 4  # 响应生效：禁伤
    assert pb.shikigami[0].health == 1  # 反击 3 照常
    assert any(c.id == 10010151 for c in pa.graveyard)  # 响应牌已使用
    # 禁伤条目结附己方牌手并记录攻击者身份（定案(7)）
    assert pa.ext["no_damage_vs_inv"] == [{"value": "鸮之守护", "ref": [1, 0]}]
    # 负例：被攻击者未结附'鸮之守护'——不触发
    g2 = make_game()
    pa2, pb2 = F.battle_setup(g2, levels={0: 1})
    F.move(g2, 0, 0)
    F.give(g2, 0, 10010151)
    F.pass_turns(g2, 1)
    g2.apply({"op": "assault", "index": 0})
    assert pa2.shikigami[0].health == 1  # 正常受 3 伤
    assert any(c.id == 10010151 for c in pa2.hand)  # 未响应：牌仍在手


# ---------- 条件关键字算子（conditional_keywords invocation_on_field） ----------

def test_conditional_keyword_invocation_on_field(db, make_game):
    """conditional_keywords 的 invocation_on_field 通用通道：付费时点检查己方
    场上结附，满足则获得指定关键字；不限结附来源，移除后恢复。"""
    db.invocations["八尺琼曲玉"] = InvocationDef(name="八尺琼曲玉", power=1)
    db.cards[10010151] = F.card(
        10010151, token=True,
        conditional_keywords=[{"invocation_on_field": "八尺琼曲玉",
                               "keyword": "fast"}])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    F.play(g, 0, 10010151)  # 场上无'八尺琼曲玉'：无瞬发，照付 1 火
    assert pa.orb == 8 and not pa.fast_used
    g.attach_invocation("八尺琼曲玉", player=1,  # 来源敌方也算（不限结附来源）
                        target=Ref(player=0, shikigami=1))
    F.play(g, 0, 10010151)  # 有结附者：瞬发免费、占名额
    assert pa.orb == 8 and pa.fast_used
    s1 = pa.shikigami[1]
    g._remove_invocation(s1, s1.invocations[0], reason="测试")
    pa.fast_used = False  # 清名额变量，隔离验证条件失效
    F.play(g, 0, 10010151)  # 结附移除：恢复付费
    assert pa.orb == 7 and not pa.fast_used


# ---------- 双选择目标（CardDef.target2 + chosen_index，麓鸣·灭） ----------

def test_dual_choose_target(db, make_game):
    """麓鸣·灭"使结附'八尺琼曲玉'的己方式神获得2护甲并攻击一个敌方式神"：
    双 choose——主目标（has_invocation 过滤的己方式神）得护甲并发起额外攻击，
    第二目标（敌方式神）为战斗目标（launch_attack at=chosen + at_index=1）。"""
    db.invocations["八尺琼曲玉"] = InvocationDef(name="八尺琼曲玉", power=1)
    db.cards[10010151] = F.card(  # 麓鸣·灭同构合成卡
        10010151, token=True,
        target=T(kind="choose", pool="friendly_shikigami",
                 has_invocation="八尺琼曲玉"),
        target2=T(kind="choose", pool="enemy_shikigami"),
        steps=[
            F.Step(op="gain_shield", amount=2,
                   target=T(kind="choose", chosen_index=0)),
            F.Step(op="launch_attack", shikigami="target", at="chosen", at_index=1,
                   target=T(kind="choose", chosen_index=0)),
        ])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    g.attach_invocation("八尺琼曲玉", player=0, target=Ref(player=0, shikigami=1))
    s1, e0 = pa.shikigami[1], pb.shikigami[0]  # 1/6+1攻 与 3/4
    c = F.give(g, 0, 10010151)
    with pytest.raises(IllegalAction):
        g.apply({"op": "play_card", "uid": c.uid,
                 "target": Ref(player=0, shikigami=1)})  # 缺第二目标
    g.apply({"op": "play_card", "uid": c.uid,
             "target": Ref(player=0, shikigami=1),
             "target2": Ref(player=1, shikigami=0)})
    assert s1.shield == 0 and s1.health == 5  # 2 护甲被反击 3 打穿（余 1 伤）
    assert e0.health == 2  # 被定向攻击：4 - (1+1)
    assert pb.health == 30  # 定向战斗不打牌手


# ---------- 战斗牌效果步携带选择目标（_resolve_combat_card ctx.chosen，麓鸣·轰） ----------

def test_combat_card_effect_chosen(db, make_game):
    """麓鸣·轰"选择一个己方式神，本次攻击后将'八尺琼曲玉'结附于该式神并使其发起
    攻击"：战斗牌效果步的 ctx 携带 chosen——delay_grant bind=chosen 登记到所选
    式神，本次攻击后=战斗结束后（on_battle_end，裁决(10)）对其结附灵咒并令其
    发起一次无指定目标的额外攻击；战斗被取消（鸦羽疾走）则不发事件、不执行。"""
    db.invocations["八尺琼曲玉"] = InvocationDef(name="八尺琼曲玉", unique="unique",
                                                 power=1)
    db.cards[10010151] = F.card(  # 麓鸣·轰同构合成卡（所属 100101）
        10010151, card_type="combat", token=True,
        target=T(kind="choose", pool="friendly_shikigami"),
        steps=[
            F.Step(op="delay_grant", when="on_battle_end", scope="battle",
                   condition={"attacker_shikigami": 100101}, bind="chosen",
                   steps=[{"op": "attach_invocation", "name": "八尺琼曲玉"},
                          {"op": "launch_attack", "shikigami": "target"}]),
        ])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    s1 = pa.shikigami[1]  # 1/6
    F.play(g, 0, 10010151, target=Ref(player=0, shikigami=1))
    # 攻击后时机在本次出牌内串联结算完毕：本体攻击 3 + 所选式神额外攻击 1+1=2
    assert pb.health == 25
    assert [e["name"] for e in s1.invocations] == ["八尺琼曲玉"]  # 攻击后结附
    assert pa.combat_index == 1  # 额外攻击者进入战斗区
    # 战斗被取消（鸦羽疾走响应）：不发"战斗结束后"，延时效果不执行（裁决(10)）
    db.cards[10010251] = F.card(
        10010251, shikigami=100102, token=True, keywords=["trigger"],
        when="on_before_assault", steps=[F.Step(op="cancel_attack")])
    g2 = make_game()
    pa2, pb2 = F.battle_setup(g2, levels={0: 1, 1: 1})
    F.give(g2, 1, 10010251)
    pb2.orb = 2
    F.play(g2, 0, 10010151, target=Ref(player=0, shikigami=1))
    assert pb2.health == 30  # 攻击被取消：无伤害
    assert pa2.shikigami[1].invocations == []  # 未结附
    assert pa2.shikigami[1].delayed == []  # scope=battle：随本次战斗终止过期
    assert pa2.combat_index == 0  # 无额外攻击（攻击者仍驻留战斗区）
    assert "on_battle_end" not in g2.history


# ---------- 迟钝归零结算次序与灵咒倒计时批次（定案(1)(6)(9)） ----------

def test_invocation_proc_removes_before_attack(db, make_game):
    """迟钝归零：先移除灵咒（含解除眩晕）再发起攻击；多条同名迟钝并存时移除
    全部同名条目（倒计时槽唯一、由后者覆盖——现状保持）。"""
    db.invocations["迟钝"] = InvocationDef(
        name="迟钝", keywords=["stun"],
        abilities=[F.block(F.Step(op="launch_attack"), countdown=2, once=True)])
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]
    g.attach_invocation("迟钝", player=0, target=Ref(player=0, shikigami=0))
    g.attach_invocation("迟钝", player=0, target=Ref(player=0, shikigami=0))  # 同名并存
    assert len(s.invocations) == 2 and s.is_stunned and s.countdown == 2
    calls: list[str] = []
    orig_rm = g._remove_invocation
    orig_cb = g._resolve_combat

    def spy_rm(*a, **kw):
        calls.append("remove")
        return orig_rm(*a, **kw)

    def spy_cb(*a, **kw):
        calls.append("combat")
        return orig_cb(*a, **kw)

    g._remove_invocation = spy_rm
    g._resolve_combat = spy_cb
    F.pass_turns(g, 2)  # 回到己方回合开始：2→1
    F.pass_turns(g, 2)  # 归零生效
    assert calls[:2] == ["remove", "remove"]  # 两条同名均移除
    assert "combat" in calls and calls.index("combat") > 1  # 移除早于攻击    assert s.invocations == [] and not s.is_stunned  # 眩晕随灵咒解除
    assert s.countdown is None
    assert pb.health == 27  # 攻击照常发起（3 力量打空战斗区牌手）


def test_invocation_countdown_lane_after_normal(db, make_game):
    """灵咒倒计时归入"式神灵咒倒计时"批次、晚于非灵咒倒计时扣减：非灵咒车道
    归零效果先击杀灵咒持有者，则同回合灵咒车道不再处理（持有者已气绝）——
    灵咒持有者进场顺序更靠前也不提前（单车道旧口径下会先归零发起攻击）。"""
    db.invocations["迟钝"] = InvocationDef(
        name="迟钝", keywords=["stun"],
        abilities=[F.block(F.Step(op="launch_attack"), countdown=2, once=True)])
    db.shikigami[100102] = F.shiki(  # 座次1：非灵咒倒计时1 一次型，归零点杀迟钝持有者
        100102, abilities=[F.block(
            F.Step(op="damage", amount=30,
                   target=T(kind="all", pool="friendly_shikigami",
                            has_invocation="迟钝")),
            countdown=1, once=True)])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    g._register_ability_countdown(0, 1)  # battle_setup 直设等级不走能力进场，补注册
    assert pa.shikigami[1].countdown == 1
    s0 = pa.shikigami[0]
    g.attach_invocation("迟钝", player=0, target=Ref(player=0, shikigami=0))
    s0.countdown = 1  # 测试注入：本回合开始即归零
    F.pass_turns(g, 2)  # 回到己方回合开始：非灵咒车道先结算
    assert s0.defeated and s0.invocations == []  # 先被点杀（灵咒随气绝移除）
    assert pb.health == 30  # 灵咒车道不再处理：迟钝未发起攻击


def test_response_allows_dying_victim_at_defeat(real_game):
    """不弃响应允许濒死的受害者，气绝前仍正确写入替换旗标。"""
    game = real_game([100402, 100102, 100103, 100104], check_deck=False)
    pa, _ = F.battle_setup(game, levels={0: 1})
    card = F.give(game, 0, 10040203)
    victim = pa.shikigami[0]
    victim.health = 0
    victim.dying = True
    game.state.active = 1  # 响应牌只由非回合方收集

    game.check_defeated(Ref(player=0, shikigami=0))

    assert card in pa.graveyard
    assert victim.ext["coffin_on_defeat"] == 10040299


# ---------- 非召唤物目标过滤（not_summon，不弃定案(12)） ----------

def test_not_summon_target_filter(db, make_game):
    """目标过滤键 not_summon（不弃"使一个非召唤物式神"）：选择目标合法性即排除
    召唤物；any_shikigami 池默认不含气绝者，敌我未气绝的非召唤物式神均可选。"""
    db.shikigami[10010199] = F.shiki(10010199, kind="summon", power=0, health=3)
    db.cards[10010152] = F.card(  # 召唤墙（生成即进战斗区，落座次4）
        10010152, token=True, steps=[F.Step(op="summon", shikigami=10010199)])
    db.cards[10010151] = F.card(  # 不弃位：旗标授予（消费端语义已由棺材节覆盖）
        10010151, token=True,
        target=T(kind="choose", pool="any_shikigami", not_summon=True),
        steps=[F.Step(op="bump_ext", key="coffin_on_defeat", value=10010199)])
    g = make_game()
    pa, pb = F.battle_setup(g, levels={0: 1, 1: 1})
    F.play(g, 0, 10010152)
    assert pa.shikigami[4].kind == "summon"
    with pytest.raises(IllegalAction):  # 召唤物不是合法目标
        F.play(g, 0, 10010151, target=Ref(player=0, shikigami=4))
    F.play(g, 0, 10010151, target=Ref(player=1, shikigami=0))  # 敌方式神可选
    assert pb.shikigami[0].ext.get("coffin_on_defeat") == 10010199
    F.play(g, 0, 10010151, target=Ref(player=0, shikigami=1))  # 己方式神可选
    assert pa.shikigami[1].ext.get("coffin_on_defeat") == 10010199


# ==========================================================================
# 御馔津（真实符咒子牌/爆能/账本）与巫蛊师（蛊蚀）机制
# ==========================================================================

Y_TEAM = [100407, 100101, 100102, 100103]


def _real_talisman_game(gdb, date=None):
    return F.mk_game(gdb.at_date(date), team=Y_TEAM, check_deck=False)


def _talisman(db, cid, amount=1):
    """合成符咒牌（dummy）：法术、subtype=talisman、投射 amount。"""
    db.cards[cid] = F.card(
        cid, subtype="talisman", token=True,
        steps=[F.Step(op="damage", amount=amount,
                      target=T(kind="all", pool="projectile"))])


def _gushi_inv(db):
    """合成'蛊蚀'灵咒：-1/-1、可叠加（unique=none）。"""
    db.invocations["蛊蚀"] = InvocationDef(name="蛊蚀", power=-1, health=-1,
                                           unique="none")


def test_subcard_default_spell_hides_burst_choice(gdb):
    """低能量不展开箭选项，但主牌仍是引导牌：自动使用法术后代，主牌放逐、
    法术后代入墓并以 origin_id 归账到主牌类型。"""
    g = _real_talisman_game(gdb)
    pa, pb = F.battle_setup(g, {0: 1})
    pa.shikigami[0].energy = 0
    target = Ref(player=1, shikigami=1)
    pb.shikigami[1].form = CardInstance(uid=900001, id=10040703)
    main = F.give(g, 0, 10040701)

    options = g.usage_options(0, main)
    assert [(o["id"], o["card_id"], o["is_burst"], o["origin_id"])
            for o in options] == [("choice:0", 10040751, False, 10040701)]
    g.apply({"op": "play_card", "uid": main.uid, "target": target})

    assert main in pa.zones["exiled"]
    assert all(c.id != 10040701 for c in pa.graveyard)
    spell = next(c for c in pa.graveyard if c.id == 10040751)
    assert spell.origin_id == 10040701
    assert spell.appearance_source == 10040701
    assert pb.shikigami[1].ext["defeat_on_damage"] == 1
    assert pa.ext["talisman_ledger"] == [10040701]


def test_subcard_burst_choice_pays_discounted_arrow(gdb):
    """爆能实际可支付时展开法术/箭两个真实子选项；狐狩界折扣同时作用于
    选项展示和支付，选箭后箭牌入墓、主牌仅放逐。"""
    g = _real_talisman_game(gdb)
    pa, pb = F.battle_setup(g, {0: 3})
    s = pa.shikigami[0]
    s.energy = 2
    pa.fields.append(FieldState(
        card=CardInstance(uid=900002, id=10040707), intensity=8,
        shikigami=100407, keywords=["burst_discount"]))
    target = Ref(player=1, shikigami=1)
    pb.shikigami[1].health = 20
    main = F.give(g, 0, 10040708)

    options = g.usage_options(0, main)
    assert [(o["id"], o["card_id"], o["is_burst"], o["origin_id"])
            for o in options] == [("choice:0", 10040755, False, 10040708),
                                  ("choice:1", 10040756, True, 10040708)]
    assert options[1]["energy"] == 2 and options[1]["ok"]
    with pytest.raises(IllegalAction):
        g.apply({"op": "play_card", "uid": main.uid, "target": target})
    assert main in pa.hand
    g.apply({"op": "play_card", "uid": main.uid, "choice": 1, "target": target})

    assert s.energy == 0
    assert main in pa.zones["exiled"]
    assert all(c.id != 10040708 for c in pa.graveyard)
    arrow = next(c for c in pa.graveyard if c.id == 10040756)
    assert arrow.origin_id == 10040708
    assert pb.shikigami[1].health == 12  # 暴击使基础 3 + 箭牌 1 的伤害翻倍
    assert pb.shikigami[1].ext["crit_pierce_mark"] == 1
    assert pa.ext["talisman_ledger"] == [10040708]


@pytest.mark.parametrize(("date", "bonus"), [(20200928, 3), (20201015, 1)])
def test_subcard_arrow_versioned_combat_stats(gdb, date, bonus):
    """破魔箭是带必选爆能方式的真实战斗牌：@20200928 +3/+1，
    @20201015 +1/+1；主牌不再承载旧爆能转化效果。"""
    g = _real_talisman_game(gdb, date)
    pa, pb = F.battle_setup(g, {0: 3})
    pa.shikigami[0].energy = 3
    target = Ref(player=1, shikigami=1)
    pb.shikigami[1].health = 20
    arrow = g.db.cards[10040756]
    assert arrow.card_type == "combat"
    assert [(m.id, m.energy_cost, m.required) for m in arrow.methods] == [("burst", 3, True)]
    main = F.give(g, 0, 10040708)
    g.apply({"op": "play_card", "uid": main.uid, "choice": 1, "target": target})
    assert pb.shikigami[1].health == 20 - 2 * (3 + bonus)
    assert pb.shikigami[1].ext["crit_pierce_mark"] == 1
    assert arrow.id in [c.id for c in pa.graveyard]


def test_subcard_awakened_arrow_battle_immunity(gdb):
    """觉醒免疫合并到箭牌的必选爆能方式，箭牌战斗反击不伤，法术主牌不直接转化。"""
    g = _real_talisman_game(gdb)
    pa, pb = F.battle_setup(g, {0: 2})
    F.play(g, 0, 10040706)
    s = pa.shikigami[0]
    s.energy = 3
    target = Ref(player=1, shikigami=1)
    pb.shikigami[1].health = 20
    pb.shikigami[1].form = CardInstance(uid=900004, id=10040703)
    main = F.give(g, 0, 10040701)
    g.apply({"op": "play_card", "uid": main.uid, "choice": 1, "target": target})
    assert s.health == s.max_health
    assert pb.shikigami[1].defeated and pb.shikigami[1].health == 0
    assert pb.shikigami[1].ext["defeat_on_damage"] == 1
    assert any(c.id == 10040752 for c in pa.graveyard)
    assert main in pa.zones["exiled"]


def test_subcard_arrow_applies_control_effect(gdb):
    """封魔箭先结算原符咒的眩晕与力量归零，再以真实战斗牌发起攻击。"""
    g = _real_talisman_game(gdb)
    pa, pb = F.battle_setup(g, {0: 2})
    pa.shikigami[0].energy = 3
    victim = pb.shikigami[1]
    victim.health = 20
    main = F.give(g, 0, 10040705)
    g.apply({"op": "play_card", "uid": main.uid, "choice": 1,
             "target": Ref(player=1, shikigami=1)})
    assert victim.is_stunned
    assert victim.eff_power == 0
    assert any(c.id == 10040754 for c in pa.graveyard)
    assert main in pa.zones["exiled"]


def test_subcard_auto_use_from_hand_exiles_main(gdb):
    """from_hand 自动使用同样把引导主牌放逐，免费使用真实法术后代并归并账本。"""
    g = _real_talisman_game(gdb)
    pa, pb = F.battle_setup(g, {0: 2})
    main = F.give(g, 0, 10040705)
    trailing = F.give(g, 0, 10010101)  # 主牌之后的牌用于验证 hand_seq 压缩
    target = Ref(player=1, shikigami=1)
    actions_mod.auto_use(g, ExecContext(
        controller=0, source=Ref(player=0, shikigami=0), chosen=[target]),
        targets=[], card_id=10040705, from_hand=True, inherit_target=True)
    assert main in pa.zones["exiled"]
    assert all(c.id != 10040705 for c in pa.graveyard)
    spell = next(c for c in pa.graveyard if c.id == 10040753)
    assert spell.origin_id == 10040705
    assert pb.shikigami[1].is_stunned
    assert pa.ext["talisman_ledger"] == [10040705]
    assert trailing in pa.hand and trailing.hand_seq == len(pa.hand)
    assert sorted(c.hand_seq for c in pa.hand) == list(range(1, len(pa.hand) + 1))


def test_subcard_targeted_prefilter_leaves_no_token(gdb):
    """帷幕目标在生成子牌前即拒绝：不遗留 token、不消耗主牌或资源。"""
    g = _real_talisman_game(gdb)
    pa, pb = F.battle_setup(g, {0: 2})
    pa.shikigami[0].energy = 3
    pb.shikigami[1].keywords.append("veil")
    main = F.give(g, 0, 10040705)
    uid_before = g.state.next_uid
    orb_before = pa.orb
    with pytest.raises(IllegalAction):
        g.apply({"op": "play_card", "uid": main.uid, "choice": 1,
                 "target": Ref(player=1, shikigami=1)})
    assert g.state.next_uid == uid_before
    assert main in pa.hand and main not in pa.zones["exiled"]
    assert not any(c.id == 10040754 for zone in pa.zones.values() for c in zone)
    assert pa.orb == orb_before and pa.shikigami[0].energy == 3


def test_subcard_response_defaults_to_spell(gdb):
    """响应路径不进行手动多择：封魔主牌放逐，自动使用真实法术后代并归并账本。"""
    g = _real_talisman_game(gdb)
    pa, pb = F.battle_setup(g, {0: 1, 1: 1})
    pb.shikigami[0].level = 2
    pb.shikigami[0].energy = 0
    pb.orb = 9
    main = F.give(g, 1, 10040705)
    F.move(g, 1, 0)
    F.move(g, 0, 1)
    g.apply({"op": "assault", "index": 1})
    assert main in pb.zones["exiled"]
    assert all(c.id != 10040705 for c in pb.graveyard)
    spell = next(c for c in pb.graveyard if c.id == 10040753)
    assert spell.origin_id == 10040705
    assert pa.shikigami[1].is_stunned
    assert pb.ext["talisman_ledger"] == [10040705]


def test_subcard_full_hand_active_exiles_main_before_generate(gdb):
    """12 张手牌主动使用：先放逐主牌腾位，子牌正常入手并结算，无爆牌或残留。"""
    g = _real_talisman_game(gdb)
    pa, pb = F.battle_setup(g, {0: 2})
    main = F.give(g, 0, 10040705)
    while len(pa.hand) < 12:
        F.give(g, 0, 10010101)
    traces = []
    g.trace_sink = traces.append
    log_before = len(g.state.log)
    g.apply({"op": "play_card", "uid": main.uid,
             "target": Ref(player=1, shikigami=1)})
    assert len(pa.hand) == 11
    assert main in pa.zones["exiled"] and main not in pa.hand
    spell = next(c for c in pa.graveyard if c.id == 10040753)
    assert spell.origin_id == 10040705
    assert not any(c.id == 10040753 for c in pa.hand)
    assert pb.shikigami[1].is_stunned
    assert not any("爆牌" in message for message in g.state.log[log_before:])
    assert not any(entry["kind"] == "event" and '"reason": "hand_cap"' in entry["message"]
                   for entry in traces)
    assert sorted(c.hand_seq for c in pa.hand) == list(range(1, 12))


def test_subcard_full_hand_response_exiles_main_before_generate(gdb):
    """12 张手牌响应使用同样先放逐主牌：无虚假爆牌，真实子牌正常入墓。"""
    g = _real_talisman_game(gdb)
    pa, pb = F.battle_setup(g, {0: 1, 1: 1})
    pb.shikigami[0].level = 2
    pb.orb = 9
    main = F.give(g, 1, 10040705)
    while len(pb.hand) < 12:
        F.give(g, 1, 10010101)
    F.move(g, 1, 0)
    F.move(g, 0, 1)
    traces = []
    g.trace_sink = traces.append
    log_before = len(g.state.log)
    g.apply({"op": "assault", "index": 1})
    assert len(pb.hand) == 11
    assert main in pb.zones["exiled"] and main not in pb.hand
    spell = next(c for c in pb.graveyard if c.id == 10040753)
    assert spell.origin_id == 10040705
    assert not any(c.id == 10040753 for c in pb.hand)
    assert pa.shikigami[1].is_stunned
    assert not any("爆牌" in message for message in g.state.log[log_before:])
    assert not any(entry["kind"] == "event" and '"reason": "hand_cap"' in entry["message"]
                   for entry in traces)
    assert sorted(c.hand_seq for c in pb.hand) == list(range(1, 12))


def test_talisman_ledger_origin_order_and_auto_cast(gdb):
    """首次使用顺序为破魔箭→驱魔→封魔时，账本保存主牌 08→01→05；奉祝之愿
    依次真实自动使用 55→51→53（来自箭也使用法术），不重复记账，并保留无形态
    驱魔目标的特殊裁决。"""
    g = _real_talisman_game(gdb)
    pa, pb = F.battle_setup(g, {0: 3})
    pa.shikigami[0].energy = 3
    for s in pb.shikigami:
        s.health = 30
    main_arrow = F.give(g, 0, 10040708)
    g.apply({"op": "play_card", "uid": main_arrow.uid, "choice": 1,
             "target": Ref(player=1, shikigami=1)})
    pb.shikigami[2].form = CardInstance(uid=900003, id=10040703)
    F.play(g, 0, 10040701, target=Ref(player=1, shikigami=2))
    F.play(g, 0, 10040705, target=Ref(player=1, shikigami=3))
    assert pa.ext["talisman_ledger"] == [10040708, 10040701, 10040705]

    F.play(g, 0, 10040703)
    victim = pb.shikigami[1]
    victim.form = None
    F.move(g, 1, 1)
    pa.graveyard.clear()
    g.apply({"op": "assault", "index": 0, "target": Ref(player=1, shikigami=1)})

    assert [c.id for c in pa.graveyard] == [10040755, 10040751, 10040753]
    assert [c.origin_id for c in pa.graveyard] == [10040708, 10040701, 10040705]
    assert pa.ext["talisman_ledger"] == [10040708, 10040701, 10040705]
    assert victim.ext["crit_pierce_mark"] == 1
    assert victim.ext["defeat_on_damage"] == 1


def test_cast_ledger_inherited_target_bypasses_veil(gdb):
    """账本自动使用继承已确定的出击目标：帷幕不过滤，驱魔也不要求目标有形态。"""
    g = _real_talisman_game(gdb)
    pa, pb = F.battle_setup(g, {0: 3})
    pa.ext["talisman_ledger"] = [10040701]
    victim = pb.shikigami[1]
    victim.keywords.append("veil")
    target = Ref(player=1, shikigami=1)
    actions_mod.cast_ledger(g, ExecContext(
        controller=0, source=Ref(player=0, shikigami=0)), targets=[target])
    assert victim.ext["defeat_on_damage"] == 1
    spell = next(c for c in pa.graveyard if c.id == 10040751)
    assert spell.origin_id == 10040701
    assert pa.ext["talisman_ledger"] == [10040701]


def test_burst_method_converts_to_combat_card(db, make_game):
    """符咒牌[爆能3]转化为战斗牌（card_aura grant_method 通道，无自带方式时的
    旧式整段授予——兼容路径）：方式按生效类型 card_type="combat" 路由进战斗
    流程——身材取方式 power/shield、原法术效果不结算（类型转化时方式 effects
    整体替换，缺省=空块）、耗能量+鬼火、符咒账本照常记账；非符咒牌无此方式、
    能量不足不可用。"""
    _talisman(db, 10010151)
    db.shikigami[100101] = F.shiki(100101, abilities=[F.block(
        F.Step(op="card_aura", subtype="talisman", scope="ability",
               grant_method={"id": "burst", "energy_cost": 3,
                             "card_type": "combat",
                             "target": {"kind": "choose",
                                        "pool": "enemy_shikigami",
                                        "battle": True},
                             "power": 1, "shield": 1}),
        when="on_ability_enter", condition={"target_shikigami": "self"})])
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]  # 3/4
    s.energy = 3
    t = pb.shikigami[0]  # 3/4
    t.health = 10
    with pytest.raises(IllegalAction):  # 非符咒牌没有被授予的方式
        g.apply({"op": "play_card", "uid": F.give(g, 0, 10010101).uid,
                 "play_method": "burst"})
    inst = F.give(g, 0, 10010151)
    g.apply({"op": "play_card", "uid": inst.uid, "play_method": "burst",
             "target": Ref(player=1, shikigami=0)})
    assert s.energy == 0          # 爆能 3 已付
    assert pa.orb == 8            # 鬼火照付（cost 1）
    assert pb.health == 30        # 原法术效果（投射 1）未结算
    assert t.health == 6          # 转化战斗：力量 3 + 方式 power 1 = 4 伤
    assert s.health == 2          # 反击 3 - 方式 shield 1 = 2 伤
    assert pa.ext["talisman_ledger"] == [10010151]  # 爆能转化使用同记账
    s.energy = 2
    with pytest.raises(IllegalAction):  # 能量不足
        g.apply({"op": "play_card", "uid": F.give(g, 0, 10010151).uid,
                 "play_method": "burst", "target": Ref(player=1, shikigami=0)})


def test_burst_method_merge_over_inherent(db, make_game):
    """光环 grant_method 同 id 命中卡牌自带方式 → 键级合并：显式键覆盖、
    text 追加，其余身材与消耗保留。"""
    db.cards[10010151] = F.card(
        10010151, subtype="talisman", token=True,
        steps=[F.Step(op="damage", amount=1,
                      target=T(kind="all", pool="projectile"))],
        methods=[F.method("burst", energy_cost=3, card_type="combat",
                          target=T(kind="choose", pool="enemy_shikigami",
                                   battle=True),
                          power=3, shield=1,
                          text="爆能使用时变为战斗牌『破魔箭』：+3/+1")])
    db.shikigami[100101] = F.shiki(100101, abilities=[F.block(
        F.Step(op="card_aura", subtype="talisman", scope="ability",
               grant_method={"id": "burst",
                             "effects": {"steps": [{"op": "battle_immunity"}]},
                             "text": "，本次战斗获得免疫战斗伤害"}),
        when="on_ability_enter", condition={"target_shikigami": "self"})])
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]  # 3/4
    s.energy = 3
    t = pb.shikigami[0]
    t.health = 20
    m = next(m for m in g._card_methods(pa, db.cards[10010151]) if m.id == "burst")
    assert (m.energy_cost, m.power, m.shield) == (3, 3, 1)   # 自带方式的键保留
    assert m.text == "爆能使用时变为战斗牌『破魔箭』：+3/+1，本次战斗获得免疫战斗伤害"
    assert m.effects is not None and m.effects.steps[0].op == "battle_immunity"
    inst = F.give(g, 0, 10010151)
    g.apply({"op": "play_card", "uid": inst.uid, "play_method": "burst",
             "target": Ref(player=1, shikigami=0)})
    assert s.energy == 0      # 爆能 3 照付（沿用自带方式）
    assert t.health == 14     # 转化战斗：力量 3 + 自带方式 power 3 = 6 伤
    assert s.health == 4      # 觉醒追加的免疫：反击 3 不伤
    assert pa.ext["talisman_ledger"] == [10010151]


def test_burst_discount_field_keyword(db, make_game):
    """狐狩界型爆能折扣：幻境实体关键字 burst_discount——你的所有[爆能]消耗 -1/个，
    可叠加（同名幻境各算一个）、至少 0。"""
    db.cards[10010151] = F.card(
        10010151, subtype="talisman", token=True,
        steps=[F.Step(op="damage", amount=1,
                      target=T(kind="all", pool="projectile"))],
        methods=[F.method("burst", energy_cost=3, card_type="combat",
                          target=T(kind="choose", pool="enemy_shikigami",
                                   battle=True))])
    db.cards[10010152] = F.card(
        10010152, card_type="field", token=True, intensity=3,
        field_keywords=["burst_discount"])
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]
    t = pb.shikigami[0]
    t.health = 30
    F.play(g, 0, 10010152)  # 召唤幻境（实体关键字拷贝自 field_keywords）
    assert "burst_discount" in pa.fields[0].keywords
    s.energy = 9
    g.apply({"op": "play_card", "uid": F.give(g, 0, 10010151).uid,
             "play_method": "burst", "target": Ref(player=1, shikigami=0)})
    assert s.energy == 7  # 爆能 3 - 折扣 1 = 2
    F.play(g, 0, 10010152)  # 第二个同名幻境：折扣叠加
    s.energy = 9
    g.apply({"op": "play_card", "uid": F.give(g, 0, 10010151).uid,
             "play_method": "burst", "target": Ref(player=1, shikigami=0)})
    assert s.energy == 8  # 爆能 3 - 折扣 2 = 1


def test_talisman_fast_aura_scope_field(db, make_game):
    """狐狩界"你的符咒牌获得[瞬发]"：幻境能力块 card_aura(subtype=talisman,
    keywords=[fast], scope=field)——在场期间符咒牌瞬发免火、非符咒牌不授予；
    幻境离场光环失效。"""
    _talisman(db, 10010151)
    db.cards[10010152] = F.card(
        10010152, card_type="field", token=True, intensity=8,
        abilities=[F.block(
            F.Step(op="card_aura", subtype="talisman", keywords=["fast"],
                   scope="field"),
            when="on_summon_field", condition={"field_self": True})])
    g = make_game()
    pa, pb = F.battle_setup(g)
    F.play(g, 0, 10010152)
    g._drain_queue()
    pa.orb = 0
    F.play(g, 0, 10010151)  # [瞬发]：0 鬼火可用
    assert pa.fast_used and pb.health == 29
    with pytest.raises(IllegalAction):  # 非符咒牌不获[瞬发]
        F.play(g, 0, 10010101)
    g.deal_to_player(0, 8, Ref(player=1, shikigami=0))  # 耐久归零消灭
    g._drain_queue()
    assert pa.fields == []
    F.pass_turns(g, 2)  # 回己方回合（瞬发名额刷新）
    pa.orb = 0
    with pytest.raises(IllegalAction):  # 光环失效：瞬发没了
        F.play(g, 0, 10010151)


def test_talisman_ledger_and_cast_ledger(db, make_game):
    """奉祝之愿（talisman_ledger 账本 + cast_ledger op）：账本记本局使用过的符咒
    **类型**（按使用顺序、去重、至多 3 种）；形态能力挂 on_before_assault，
    出击命中式神时对其真实自动使用每种记录符咒的默认法术后代（不耗火、不重复记账）；
    被攻击者为牌手时不触发。"""
    for i, cid in enumerate((10010151, 10010152, 10010153, 10010154)):
        db.cards[cid] = F.card(  # 符咒位：对选择目标造伤 i+1
            cid, subtype="talisman", token=True, target=F.CHOOSE_ENEMY,
            steps=[F.dmg(i + 1)])
    db.cards[10010155] = F.card(  # 奉祝之愿位：形态能力（形态身材覆盖基础值）
        10010155, card_type="form", form_power=3, form_health=6, token=True,
        abilities=[F.block(
            F.Step(op="cast_ledger", target=T(kind="context", key="victim")),
            when="on_before_assault",
            condition={"attacker_shikigami": "self",
                       "victim_kind": "shikigami"})])
    g = make_game()
    pa, pb = F.battle_setup(g)
    t = pb.shikigami[1]  # 1/6
    t.health = 30
    F.play(g, 0, 10010152, target=Ref(player=1, shikigami=1))
    F.play(g, 0, 10010151, target=Ref(player=1, shikigami=1))
    F.play(g, 0, 10010151, target=Ref(player=1, shikigami=1))  # 重复使用不重复记录
    F.play(g, 0, 10010153, target=Ref(player=1, shikigami=1))
    F.play(g, 0, 10010154, target=Ref(player=1, shikigami=1))  # 第 4 种：至多 3 种不记
    assert pa.ext["talisman_ledger"] == [10010152, 10010151, 10010153]
    assert t.health == 30 - (2 + 1 + 1 + 3 + 4)  # 各符咒真实结算
    F.play(g, 0, 10010155)  # 结附形态
    F.move(g, 1, 0)
    es = pb.shikigami[0]  # 3/4
    es.health = 20
    g.apply({"op": "assault", "index": 0})
    # 出击命中式神：凭空使用 52(2)/51(1)/53(3) 合计 6 伤 + 战斗 3 伤
    assert es.health == 20 - 6 - 3
    assert pa.ext["talisman_ledger"] == [10010152, 10010151, 10010153]  # 不重复记账
    F.pass_turns(g, 2)  # 双方战斗区清空后回己方回合
    hp = pb.health
    g.apply({"op": "assault", "index": 0})
    assert pb.health == hp - 3  # 被攻击者为牌手：不触发凭空使用


def test_crit_pierce_mark_damage_start(db, make_game):
    """破魔标记仅令来源式神的非反击战斗攻击获得[暴击][贯通]：攻击事件翻倍并
    按翻倍后口径贯通溢出；效果伤害与反击均不触发。标记再贴幂等、半回合清除。"""
    db.cards[10010151] = F.card(  # 破魔符位
        10010151, subtype="talisman", token=True, target=F.CHOOSE_ENEMY,
        steps=[F.Step(op="bump_ext", key="crit_pierce_mark", value=1)])
    db.cards[10010152] = F.card(  # 效果伤害位（5 点选择敌方式神）
        10010152, token=True, target=F.CHOOSE_ENEMY,
        steps=[F.dmg(5, T(kind="choose"))])
    g = make_game()
    pa, pb = F.battle_setup(g)
    F.play(g, 0, 10010151, target=Ref(player=1, shikigami=0))
    F.play(g, 0, 10010151, target=Ref(player=1, shikigami=0))  # 再贴：幂等
    es = pb.shikigami[0]  # 3/4
    assert es.ext["crit_pierce_mark"] == 1
    es.health = 10
    F.move(g, 1, 0)
    s = pa.shikigami[0]  # 3/4
    g.apply({"op": "assault", "index": 0})
    assert es.health == 4   # [暴击]：攻击事件 3→6
    assert s.health == 1    # 防守侧（反击伤害受伤者=攻击方）：不增强，3
    assert pb.health == 30  # 无溢出
    # 效果伤害命中带标记者：不获得暴击/贯通，5 点伤害击杀但不溢出。
    F.play(g, 0, 10010152, target=Ref(player=1, shikigami=0))
    assert es.defeated and pb.health == 30
    F.pass_turns(g, 2)      # 旗标半回合清除，重新贴（换一个未气绝的敌方式神）
    F.play(g, 0, 10010151, target=Ref(player=1, shikigami=1))
    es2 = pb.shikigami[1]   # 3/4
    es2.health = 2
    F.move(g, 1, 1)
    g.apply({"op": "assault", "index": 0})
    assert es2.defeated
    # 裁决(3)：先额外护甲计算→提前"扣减生命前"系列（[暴击] 3→6）→贯通分配
    # 按翻倍后口径（6-2=4 溢出）；溢出事件从"护甲计算前2"起不再二次翻倍
    assert pb.health == 26  # 攻击 3→6，击杀 2 血目标后贯通溢出 4
    # 带标记者主动攻击：敌方反击命中标记者也不获得暴击/贯通。
    g2 = make_game()
    pa2, pb2 = F.battle_setup(g2)
    a2 = pa2.shikigami[0]
    a2.ext["crit_pierce_mark"] = 1
    a2.health = 10
    F.move(g2, 1, 0)        # 敌方 3/4 守战斗区
    g2.apply({"op": "assault", "index": 0})
    assert a2.health == 7 and pa2.health == 30


def test_defeat_on_damage_mark(db, make_game):
    """驱魔符（defeat_on_damage 旗标）：本回合"受到伤害时使其气绝"——任意非零
    伤害即入气绝队列（不按致命判定）；半回合边界清除后伤害照常。"""
    db.cards[10010151] = F.card(  # 驱魔符位
        10010151, subtype="talisman", token=True, target=F.CHOOSE_ENEMY,
        steps=[F.Step(op="bump_ext", key="defeat_on_damage", value=1)])
    g = make_game()
    pa, pb = F.battle_setup(g)
    F.play(g, 0, 10010151, target=Ref(player=1, shikigami=0))
    es = pb.shikigami[0]  # 3/4
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 1, Ref(player=0, shikigami=0))
    g._drain_queue()  # 气绝事件延时结算（同必杀通道）
    assert es.defeated  # 仅 1 点伤害即气绝
    F.play(g, 0, 10010151, target=Ref(player=1, shikigami=1))
    F.pass_turns(g, 1)  # 半回合边界：旗标清除
    es2 = pb.shikigami[1]  # 1/6
    assert "defeat_on_damage" not in es2.ext
    g.deal_to_shikigami(Ref(player=1, shikigami=1), 1, Ref(player=0, shikigami=0))
    assert not es2.defeated and es2.health == 5


def test_invocation_lethality_on_attach(db, make_game):
    """蛊蚀致死检查（裁决12）：结附后上限降低先钳当前生命（不发事件）；
    生命上限（含 inv_mod 修饰层）≤0 即气绝；来源可为双方牌手。"""
    _gushi_inv(db)
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]  # 3/4
    g.attach_invocation("蛊蚀", player=1, target=Ref(player=0, shikigami=0))
    assert s.max_health == 3 and s.health == 3  # 上限 -1：当前生命钳制
    assert not s.defeated
    g.attach_invocation("蛊蚀", player=1, target=Ref(player=0, shikigami=0),
                        count=3)
    assert s.defeated and s.invocations == []  # 上限 0：气绝，灵咒随之移除


def test_inv_attach_bonus_vs_count_mod(db, make_game):
    """觉醒·巫蛊师（inv_attach_bonus）与增殖（inv_count_mod）口径（裁决13）：
    '结附'动作按来源牌手增幅整体追加（结附 2 + 增幅 1 = 3，逐条发结附事件）；
    增幅只看来源牌手（敌方来源不加）；存量增减不吃增幅、不发结附事件。"""
    _gushi_inv(db)
    db.cards[10010151] = F.card(  # 觉醒位：使用时赋予牌手结附增幅
        10010151, token=True,
        steps=[F.Step(op="inv_attach_bonus", name="蛊蚀", add=1)])
    db.cards[10010152] = F.card(  # 增殖位：存量 +1
        10010152, token=True,
        steps=[F.Step(op="inv_count_mod", name="蛊蚀", add=1,
                      target=T(kind="all", pool="enemy_shikigami",
                               has_invocation="蛊蚀"))])
    g = make_game()
    pa, pb = F.battle_setup(g)
    F.play(g, 0, 10010151)
    es = pb.shikigami[1]  # 1/6
    seen = []
    orig_emit = g.emit

    def spy(name, **kw):
        if name == "on_invocation_attached":
            seen.append(kw)
        return orig_emit(name, **kw)

    g.emit = spy
    ref = Ref(player=1, shikigami=1)
    g.attach_invocation("蛊蚀", player=0, target=ref, count=2)
    n = lambda: sum(1 for e in es.invocations if e["name"] == "蛊蚀")
    assert n() == 3          # 结附 2 + 增幅 1
    assert len(seen) == 3    # 逐条发结附事件
    g.attach_invocation("蛊蚀", player=1, target=ref)
    assert n() == 4          # 来源敌方：不吃己方增幅
    seen.clear()
    F.play(g, 0, 10010152)   # 增殖：存量 +1
    assert n() == 5 and seen == []  # 不吃增幅、不发结附事件
    assert not es.defeated and es.max_health == 1  # 5 × -1：6→1


def test_inv_count_mod_exclude_chosen(db, make_game):
    """增殖"然后使其他结附'蛊蚀'敌方式神上的'蛊蚀'数量+1"：exclude_chosen
    目标过滤键——选择目标（主目标）不重复 +1，其余结附者各 +1。"""
    _gushi_inv(db)
    db.cards[10010151] = F.card(  # 增殖位：结附 2 + 其他结附者存量 +1
        10010151, token=True, target=F.CHOOSE_ENEMY,
        steps=[F.Step(op="attach_invocation", name="蛊蚀", count=2),
               F.Step(op="inv_count_mod", name="蛊蚀", add=1,
                      target=T(kind="all", pool="enemy_shikigami",
                               has_invocation="蛊蚀", exclude_chosen=True))])
    g = make_game()
    pa, pb = F.battle_setup(g)
    g.attach_invocation("蛊蚀", player=1, target=Ref(player=1, shikigami=1))
    F.play(g, 0, 10010151, target=Ref(player=1, shikigami=0))
    n = lambda i: sum(1 for e in pb.shikigami[i].invocations if e["name"] == "蛊蚀")
    assert n(0) == 2  # 主目标仅结附 2：不被"其他"+1
    assert n(1) == 2  # 其他结附者：存量 +1
    assert n(2) == 0  # 未结附者不受影响


def test_inv_transfer_on_defeat(db, make_game):
    """魔蛊毒爆（inv_transfer_on_defeat）：视作赋予登记目标敌方式神的一次性能力
    （裁决13）——其本回合气绝时由该敌方式神侧触发，其上所有'蛊蚀'（移除前
    快照计数，不论来源敌我）严格等量结附于随机另一名在场敌方式神，不吃登记方
    inv_attach_bonus 增幅；登记一次性消耗、半回合边界清除。"""
    _gushi_inv(db)
    db.cards[10010151] = F.card(
        10010151, token=True, target=F.CHOOSE_ENEMY,
        steps=[F.Step(op="inv_transfer_on_defeat", name="蛊蚀")])
    g = make_game()
    pa, pb = F.battle_setup(g)
    g.attach_invocation("蛊蚀", player=1, target=Ref(player=1, shikigami=0),
                        count=2)
    F.play(g, 0, 10010151, target=Ref(player=1, shikigami=0))
    _kill(g, 1, 0)
    moved = [sum(1 for e in pb.shikigami[i].invocations if e["name"] == "蛊蚀")
             for i in (1, 2, 3)]
    assert sorted(moved) == [0, 0, 2]  # 等量 2 个转移到随机另一名
    dst_i = 1 + moved.index(2)
    assert all(e["player"] == 1 for e in pb.shikigami[dst_i].invocations
               if e["name"] == "蛊蚀")  # 触发者=该敌方式神侧（来源=气绝者方）
    assert "inv_transfer_on_defeat" not in pa.ext  # 一次性消耗
    # 裁决13：登记方持结附增幅（觉醒·巫蛊师）时转移仍严格等量（新局隔离随机落点）
    g2 = make_game()
    pa2, pb2 = F.battle_setup(g2)
    pa2.ext["inv_attach_bonus"] = [{"name": "蛊蚀", "add": 1}]
    g2.attach_invocation("蛊蚀", player=0, target=Ref(player=1, shikigami=0),
                         count=1)  # 增幅生效：结附 2 个
    assert sum(1 for e in pb2.shikigami[0].invocations if e["name"] == "蛊蚀") == 2
    F.play(g2, 0, 10010151, target=Ref(player=1, shikigami=0))
    _kill(g2, 1, 0)
    dst2 = sum(sum(1 for e in pb2.shikigami[i].invocations if e["name"] == "蛊蚀")
               for i in (1, 2, 3))
    assert dst2 == 2  # 严格等量 2（吃增幅则为 3）
    F.play(g, 0, 10010151, target=Ref(player=1, shikigami=2))
    assert pa.ext.get("inv_transfer_on_defeat") is not None
    F.pass_turns(g, 1)
    assert "inv_transfer_on_defeat" not in pa.ext  # 半回合清除


def test_redirect_to_invocation_and_power_eq_destroy(db, make_game):
    """缚蝶蛊狱：双方"式神受到的伤害改为结附等量'蛊蚀'"（on_after_shield
    priority=1 幻境能力块；终止伤害、牌手受伤不改、首个同名生效）+"回合结束时
    消灭所有力量为0的式神"（power_eq 目标过滤键，双方生效）。"""
    _gushi_inv(db)
    db.cards[10010151] = F.card(
        10010151, card_type="field", token=True, intensity=6,
        abilities=[
            F.block(F.Step(op="redirect_to_invocation", name="蛊蚀"),
                    when="on_after_shield", priority=1,
                    condition={"victim_kind": "shikigami"}),
            F.block(F.Step(op="destroy", target=T(
                        kind="all", pool="any_shikigami", power_eq=0)),
                    when="on_turn_end")])
    g = make_game()
    pa, pb = F.battle_setup(g)
    g._summon_field(0, CardInstance(uid=10010151, id=10010151),
                    db.cards[10010151], None)
    n = lambda s: sum(1 for e in s.invocations if e["name"] == "蛊蚀")
    es = pb.shikigami[1]  # 1/6
    g.deal_to_shikigami(Ref(player=1, shikigami=1), 3, Ref(player=0, shikigami=0))
    assert n(es) == 3 and not es.defeated
    assert es.max_health == 3 and es.health == 3  # 伤害终止（上限降低钳制）
    g.deal_to_player(1, 2, Ref(player=0, shikigami=0))
    assert pb.health == 28  # 牌手受伤不改结
    g._summon_field(0, CardInstance(uid=10010151, id=10010151),
                    db.cards[10010151], None)
    g.deal_to_shikigami(Ref(player=1, shikigami=2), 2, Ref(player=0, shikigami=0))
    assert n(pb.shikigami[2]) == 2  # 首个同名生效：不重复改结
    F.pass_turns(g, 1)  # 回合结束：消灭力量为 0 的式神
    assert pb.shikigami[2].defeated  # 2 - 2 = 0 → 消灭
    assert not es.defeated           # 1 - 3 = -2 ≠ 0 → 不消灭


# ---------- 牌库灵咒（梦魇：attach_deck_invocation + 抽到触发 + 离库移除） ----------

def _mengyan_inv(db):
    """梦魇 dummy 灵咒（同 db/04_canghaidaoming/06_shimengmo/invocations.yaml）：
    抽到触发对抽牌者（= 来源牌手的敌方）造成3点伤害。"""
    db.invocations["梦魇"] = InvocationDef(
        name="梦魇", unique="none",
        draw_trigger=F.block(
            F.Step(op="damage", amount=3, target=T(kind="all", pool="enemy_player")),
            when="on_invocation_drawn"))


def test_deck_invocation_attach_and_draw(db, make_game):
    """梦魇结附与抽到触发：随机结附敌方牌库 N 张未标记牌（不重复标记同一张）；
    抽到（deck→hand reason="draw"）触发 3 伤、记惊梦账本、发 on_invocation_drawn、
    灵咒入手移除。"""
    _mengyan_inv(db)
    db.cards[10010151] = F.card(
        10010151, token=True,
        steps=[F.Step(op="attach_deck_invocation", name="梦魇", count=2)])
    g = make_game()
    pa, pb = F.battle_setup(g)
    F.play(g, 0, 10010151)
    marked = [c for c in pb.deck if c.invocations]
    assert len(marked) == 2
    assert all(e["name"] == "梦魇" and e["player"] == 0
               for c in marked for e in c.invocations)
    F.play(g, 0, 10010151)  # 再结附 2 张：已标记牌不重复
    assert len([c for c in pb.deck if c.invocations]) == 4
    card = marked[0]
    g.move_card(pb, card, "hand", reason="draw")
    g._drain_queue()
    assert pb.health == 27  # 抽到触发：对抽牌者牌手 3 伤
    assert card.invocations == []  # 入手移除
    assert pb.ext["drew_invocation_turn"] == ["梦魇"]  # 惊梦账本
    assert "on_invocation_drawn" in g.history
    hand_event = next(e for e in g.state.timeline
                      if e.get("v") == "hand" and e.get("u") == card.uid)
    assert hand_event["inv"] == ["梦魇"]  # 抽牌动画保留入手时标记快照
    damage_event = next(e for e in g.state.timeline
                        if e.get("v") == "damage" and e.get("u") == card.uid)
    assert damage_event["amount"] == 3  # 伤害动画结束后移除该快照标记


def test_deck_invocation_leave_deck_removal(db, make_game):
    """梦魇离库移除：抽牌以外的离库（墓地等）静默清除；回库保留；
    检索入手（非抽牌）移除但不触发伤害。"""
    _mengyan_inv(db)
    g = make_game()
    pa, pb = F.battle_setup(g)
    c1, c2, c3 = pb.deck[0], pb.deck[1], pb.deck[2]
    for c in (c1, c2, c3):
        g.attach_invocation("梦魇", player=0, card=c)
    g.move_card(pb, c1, "graveyard")
    assert c1.invocations == []  # 离库入墓：静默移除
    g.move_card(pb, c2, "deck")
    assert len(c2.invocations) == 1  # 回库：保留
    hp = pb.health
    g.move_card(pb, c3, "hand", reason="search")  # 检索入手：移除不触发
    g._drain_queue()
    assert c3.invocations == [] and pb.health == hp


def test_deck_invocation_count_amount(db, make_game):
    """deck_invocation_count 动态数值键：指定侧牌库中结附指定灵咒的牌数
    （食梦貘"其牌库中'梦魇'总数量"，配 base 底数）。"""
    _mengyan_inv(db)
    db.cards[10010151] = F.card(
        10010151, token=True,
        steps=[F.Step(op="damage", target=T(kind="all", pool="enemy_player"),
                      amount={"base": 1, "deck_invocation_count": {"name": "梦魇"}})])
    g = make_game()
    pa, pb = F.battle_setup(g)
    for c in pb.deck[:2]:
        g.attach_invocation("梦魇", player=0, card=c)
    F.play(g, 0, 10010151)
    assert pb.health == 27  # 1 + 2 张标记
    g.move_card(pb, pb.deck[-1], "graveyard")  # 非标记牌离库：计数不变
    F.play(g, 0, 10010151)
    assert pb.health == 24


def test_enemy_drew_invocation_fast_and_ledger_clear(db, make_game):
    """惊梦型条件[瞬发]（conditional_keywords enemy_drew_invocation）：对方本回合
    抽到过结附'梦魇'的牌才瞬发；账本任一回合开始清除（CLEAR_ANY_TURN_START）。"""
    _mengyan_inv(db)
    db.cards[10010151] = F.card(
        10010151, token=True,
        conditional_keywords=[{"enemy_drew_invocation": "梦魇", "keyword": "fast"}])
    g = make_game()
    pa, pb = F.battle_setup(g)
    c = pb.deck[0]
    g.attach_invocation("梦魇", player=0, card=c)
    F.play(g, 0, 10010151)  # 对方未抽到：照付 1 火
    assert pa.orb == 8 and not pa.fast_used
    g.move_card(pb, c, "hand", reason="draw")
    g._drain_queue()
    F.play(g, 0, 10010151)  # 对方本回合抽到过：瞬发免费、占名额
    assert pa.orb == 8 and pa.fast_used
    F.pass_turns(g, 1)  # 任一回合开始：双方账本清除
    assert not pb.ext.get("drew_invocation_turn")


def test_invocation_drawn_response_combat(real_game):
    """惊梦（10040603）：敌方回合抽到结附梦魇的牌时自动使用战斗牌，
    获得增强护甲并发起一次新攻击。"""
    g, pa, pb = _rg(real_game, [100406, 100101, 100102, 100125], levels={0: 1})
    card = F.give(g, 0, 10040603)
    g.attach_invocation("梦魇", player=0, card=pb.deck[0])
    pa.orb = 1
    F.pass_turns(g, 1)
    assert card in pa.graveyard
    assert pa.shikigami[0].shield == 3
    assert pb.health == 23  # 梦魇3伤 + 惊梦4点战斗伤害


def test_turn_power_debuff_not_refunded_after_revive(real_game):
    """梦中低语与永眠之梦同时存在：对应式神气绝后，本回合减力不会在复活时返还。"""
    g, pa, pb = _rg(real_game, [100406, 100101, 100102, 100125], levels={0: 2})
    F.play(g, 0, 10040602)  # 梦中低语：抽到梦魇牌时对应式神本回合 -2 力量
    F.play(g, 0, 10040606)  # 永眠之梦：同事件消灭对应式神
    marked = pb.deck[0]
    g.attach_invocation("梦魇", player=0, card=marked)
    g.move_card(pb, marked, "hand", reason="draw")
    g._drain_queue()
    target = pb.shikigami[0]
    assert target.defeated and target.temp_power == 0
    target.revive_countdown = 1
    F.pass_turns(g, 1)  # 对应方回合开始：自然复活，已过期的减力不得变成 +2
    assert not target.defeated
    assert target.eff_power == target.base_power


# ---------- 支配者（enemy_deck_invocation 光环 + redirect_deck_invocation 替换） ----------

def test_enemy_deck_invocation_aura(db, make_game):
    """支配者身材光环（stat_aura kind=enemy_deck_invocation）：敌方牌库每有一张
    结附'梦魇'的牌，持有者 +1/+1（读取时求值；标记牌离库移除即减）。"""
    _mengyan_inv(db)
    db.cards[10010151] = F.card(
        10010151, card_type="form", form_power=0, form_health=1, token=True,
        steps=[F.Step(op="stat_aura", kind="enemy_deck_invocation", name="梦魇")])
    g = make_game()
    pa, pb = F.battle_setup(g)
    F.play(g, 0, 10010151)
    s = pa.shikigami[0]
    assert (s.eff_power, s.max_health) == (0, 1)  # 无标记：光环 +0
    marked = pb.deck[:2]
    for c in marked:
        g.attach_invocation("梦魇", player=0, card=c)
    g._refresh_stat_auras()
    assert (s.eff_power, s.max_health) == (2, 3)  # 2 张标记：+2/+2
    g.move_card(pb, marked[0], "graveyard")  # 标记牌离库（灵咒随移除）
    assert (s.eff_power, s.max_health) == (1, 2)


def test_redirect_deck_invocation(db, make_game):
    """支配者受伤替换（redirect_deck_invocation，on_after_shield priority=1 形态
    能力块）：敌方牌库有结附'梦魇'的牌时伤害归零终止、随机移除 min(伤害,3) 张
    入**墓地**；无标记牌时伤害照常。"""
    _mengyan_inv(db)
    db.cards[10010151] = F.card(
        10010151, card_type="form", form_power=0, form_health=7, token=True,
        abilities=[F.block(
            F.Step(op="redirect_deck_invocation", name="梦魇"),
            when="on_after_shield", priority=1,
            condition={"victim_shikigami": "self"})])
    g = make_game()
    pa, pb = F.battle_setup(g)
    F.play(g, 0, 10010151)
    s = pa.shikigami[0]
    for c in pb.deck[:2]:
        g.attach_invocation("梦魇", player=0, card=c)
    src = Ref(player=1, shikigami=0)
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 3, src)
    assert s.health == s.max_health  # 伤害终止
    assert len(pb.zones["graveyard"]) == 2  # 至多3张，实际2张标记全移除入墓地
    assert not any(c.invocations for c in pb.deck)
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 2, src)
    assert s.health == s.max_health - 2  # 无标记牌：伤害照常
    other = pa.shikigami[1]  # 未持形态者受伤不替换（victim_shikigami: self）
    pa.shikigami[1].level = 1
    for c in pb.deck[:1]:
        g.attach_invocation("梦魇", player=0, card=c)
    g.deal_to_shikigami(Ref(player=0, shikigami=1), 2, src)
    assert other.health == other.max_health - 2


def test_redirect_deck_invocation_lethal(db, make_game):
    """支配者替换致死（定案例）：形态 0/0 + 敌方牌库每张'梦魇'+1/+1——
    5 伤改 3、标记不足全移除（2 张入墓地），光环归零形态 0 生命即气绝；
    觉醒永久 +1/+1 情形下保留 1 生命不气绝（再受伤害照常扣减）。"""
    _mengyan_inv(db)
    db.cards[10010151] = F.card(
        10010151, card_type="form", form_power=0, form_health=0, token=True,
        steps=[F.Step(op="stat_aura", kind="enemy_deck_invocation", name="梦魇")],
        abilities=[F.block(
            F.Step(op="redirect_deck_invocation", name="梦魇"),
            when="on_after_shield", priority=1,
            condition={"victim_shikigami": "self"})])
    g = make_game()
    pa, pb = F.battle_setup(g)
    F.play(g, 0, 10010151)
    s = pa.shikigami[0]
    for c in pb.deck[:2]:
        g.attach_invocation("梦魇", player=0, card=c)
    g._refresh_stat_auras()
    assert (s.eff_power, s.max_health) == (2, 2)
    src = Ref(player=1, shikigami=0)
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 5, src)
    assert len(pb.zones["graveyard"]) == 2  # 5 伤改 3、不足 3 全移除 2 张
    assert s.defeated  # 光环归零：形态 0 生命气绝
    # 已觉醒（永久 +1/+1）：同样 5 伤移除 2 张后保留永久身材，不气绝
    g2 = make_game()
    qa, qb = F.battle_setup(g2)
    F.play(g2, 0, 10010151)
    t = qa.shikigami[0]
    t.perm_power += 1
    t.perm_health += 1  # 觉醒永久身材
    for c in qb.deck[:2]:
        g2.attach_invocation("梦魇", player=0, card=c)
    g2._refresh_stat_auras()
    assert (t.eff_power, t.max_health) == (3, 3)
    t.health = t.max_health  # 上限后涨不自动回血，补到满血模拟常态
    g2.deal_to_shikigami(Ref(player=0, shikigami=0), 5, Ref(player=1, shikigami=0))
    assert not t.defeated and t.max_health == 1 and t.health == 1  # 保留永久身材
    g2.deal_to_shikigami(Ref(player=0, shikigami=0), 1, Ref(player=1, shikigami=0))
    assert t.defeated  # 再受伤害照常扣减致死


# ---------- 鬼斩（选择结附 / 敌方回合结束移除 / 三触发 / 视同与复制） ----------

def _guizhan_invs(db):
    """鬼斩三灵咒 dummy 定义（同 db/04_canghaidaoming/09_guiqie/invocations.yaml）。"""
    db.invocations["髭切"] = InvocationDef(
        name="髭切", unique="shikigami_unique",
        abilities=[F.block(
            F.Step(op="announce_invocation", name="髭切", target_from="shikigami"),
            F.Step(op="grant_immunity", kind="all", scope="next_battle", target=T(kind="self")),
            F.Step(op="launch_attack", at="event"),
            when="on_enter_combat", timing="insert",
            condition={"player": "opponent", "holder_in_combat": True})])
    db.invocations["友切"] = InvocationDef(
        name="友切", unique="shikigami_unique",
        abilities=[F.block(
            F.Step(op="announce_invocation", name="友切"),
            F.Step(op="grant_immunity", kind="all", scope="next_battle", target=T(kind="self")),
            F.Step(op="launch_attack", at="targets", ignore_veil=True,
                   target=T(kind="context", key="card_shikigami")),
            when="on_before_card_play",
            condition={"player": "opponent", "card_type": "spell",
                       "holder_in_combat": True})])
    db.invocations["狮子之子"] = InvocationDef(
        name="狮子之子", unique="shikigami_unique",
        abilities=[F.block(
            F.Step(op="announce_invocation", name="狮子之子"),
            F.Step(op="attack_buff", power=2, target=T(kind="self")),
            F.Step(op="launch_attack"),
            when="on_turn_end",
            condition={"player": "opponent", "holder_in_combat": True,
                       "combat_empty": "enemy"})])


def test_choose_invocation(db, make_game):
    """选择结附灵咒（choose_invocation）：>1 候选挂起 invocation_pick 交互作答；
    已结附的剔除候选；仅剩 1 个候选直接结附；全部结附后空操作不挂起。"""
    _guizhan_invs(db)
    db.cards[10010151] = F.card(
        10010151, token=True,
        steps=[F.Step(op="choose_invocation", names=["髭切", "友切", "狮子之子"])])
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]
    F.play(g, 0, 10010151)
    pend = g.state.pending_choice
    assert pend["kind"] == "invocation_pick"
    assert pend["options"] == ["髭切", "友切", "狮子之子"]
    g.apply({"op": "choose", "choice": "髭切", "player": 0})
    assert g.state.pending_choice is None
    assert [e["name"] for e in s.invocations] == ["髭切"]
    F.play(g, 0, 10010151)  # 已结附的剔除候选
    assert g.state.pending_choice["options"] == ["友切", "狮子之子"]
    g.apply({"op": "choose", "choice": "友切", "player": 0})
    F.play(g, 0, 10010151)  # 仅剩 1 候选：直接结附不挂起
    assert g.state.pending_choice is None
    assert [e["name"] for e in s.invocations] == ["髭切", "友切", "狮子之子"]
    F.play(g, 0, 10010151)  # 全部结附：空操作
    assert g.state.pending_choice is None
    assert len(s.invocations) == 3


def test_detach_invocation(db, make_game):
    """移除灵咒（detach_invocation）：目标身上 names 列出的条目逐条移除
    （鬼切"敌方回合结束时移除所有的鬼斩"数据侧 = on_turn_end 能力块 + 本 op）。"""
    _guizhan_invs(db)
    db.cards[10010151] = F.card(
        10010151, token=True,
        steps=[F.Step(op="detach_invocation", names=["髭切", "友切", "狮子之子"])])
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]
    g.attach_invocation("髭切", player=0, target=Ref(player=0, shikigami=0))
    g.attach_invocation("友切", player=0, target=Ref(player=0, shikigami=0))
    F.play(g, 0, 10010151)
    assert s.invocations == []


def test_onimusha_trigger_combat_enter(db, make_game):
    """髭切：敌方式神进入战斗区时（insert 时机）鬼切先攻击该式神且本次攻击
    免疫所有伤害——嵌套攻击在敌方交战阶段前结算，反击被免疫。"""
    _guizhan_invs(db)
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]  # 3/4，鬼切位
    g.attach_invocation("髭切", player=0, target=Ref(player=0, shikigami=0))
    F.move(g, 0, 0)  # 鬼切入战斗区
    F.pass_turns(g, 1)
    g.apply({"op": "assault", "index": 0})  # B0 3/4 出击进战斗区
    assert "on_invocation_trigger" in g.history
    assert pb.shikigami[0].defeated  # 先攻 3 + 交战反击 3
    assert s.health == 1  # 仅交战阶段受 3：嵌套攻击的反击被免疫
    assert pa.combat_index == 0  # 鬼切留在战斗区


def test_onimusha_trigger_spell_play(db, make_game):
    """友切：敌方式神使用法术牌时鬼切攻击该式神（context 键 card_shikigami
    解析被使用牌所属式神的在场座次）且本次攻击免疫所有伤害。"""
    _guizhan_invs(db)
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]
    g.attach_invocation("友切", player=0, target=Ref(player=0, shikigami=0))
    F.move(g, 0, 0)
    F.pass_turns(g, 1)
    pb.orb = 2
    F.play(g, 1, 10010101)  # B0（100101 座次0）使用空白法术
    assert pb.shikigami[0].health == 1  # 被鬼切攻击 3
    assert s.health == 4  # 反击被免疫
    assert any(c.id == 10010101 for c in pb.graveyard)  # 法术照常结算完毕
    # 负例：使用战斗牌/非法术不触发（card_type: spell 门控）——无事发生断言：
    assert not pb.shikigami[1].defeated


def test_onimusha_trigger_any_play_way(db, make_game):
    """友切放宽（定案(4)）：响应使用/自动使用的敌方法术专属牌同样触发（统一
    "使用前"发点 _emit_before_card_play）；友切攻击可对帷幕式神发起
    （ignore_veil——灵咒效果不受帷幕限制）。"""
    _guizhan_invs(db)
    db.cards[10010251] = F.card(  # B 响应法术（被攻击时响应，空白效果）
        10010251, shikigami=100102, keywords=["trigger"], token=True,
        steps=[F.Step(op="draw", count=1)],
        response=F.block(F.Step(op="draw", count=1),
                         when="on_before_assault",
                         condition={"player": "opponent"}))
    db.cards[10010351] = F.card(  # B 自动使用链：01 使用效果自动使用 02
        10010351, shikigami=100103, token=True,
        steps=[F.Step(op="auto_use", card_id=10010352)])
    db.cards[10010352] = F.card(10010352, shikigami=100103, token=True,
                                steps=[F.Step(op="draw", count=1)])
    # 响应使用触发：A 出击 → B 响应使用法术 → 友切攻击其所属式神 B1
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]
    g.attach_invocation("友切", player=0, target=Ref(player=0, shikigami=0))
    F.move(g, 0, 0)
    F.give(g, 1, 10010251)
    pb.orb = 9
    g.apply({"op": "assault", "index": 0})
    assert any(c.id == 10010251 for c in pb.graveyard)  # 响应法术已使用
    assert pb.shikigami[1].health == 3  # B1(1/6) 被友切攻击 3
    assert s.health == 4  # 反击被免疫
    # 自动使用触发：B 使用 01（主动使用先触发一次攻击 B2）→ 自动使用 02 再触发
    g2 = make_game()
    pa2, pb2 = F.battle_setup(g2)
    s2 = pa2.shikigami[0]
    g2.attach_invocation("友切", player=0, target=Ref(player=0, shikigami=0))
    F.move(g2, 0, 0)
    F.pass_turns(g2, 1)
    pb2.orb = 9
    F.play(g2, 1, 10010351)
    assert pb2.shikigami[2].health == 6 - 3 - 3  # B2 被攻击两次（主动+自动各一）
    assert s2.health == 4  # 反击均被免疫
    # 帷幕放行：B0 持帷幕，友切照常对其发起战斗
    g3 = make_game()
    pa3, pb3 = F.battle_setup(g3)
    g3.attach_invocation("友切", player=0, target=Ref(player=0, shikigami=0))
    F.move(g3, 0, 0)
    F.pass_turns(g3, 1)
    pb3.orb = 9
    pb3.shikigami[0].keywords.append("veil")
    F.play(g3, 1, 10010101)  # B0(3/4) 使用法术
    assert pb3.shikigami[0].health == 1  # 帷幕式神仍被友切攻击 3
    assert pb3.health == 30  # 未退化为无目标直击牌手


def test_onimusha_trigger_turn_end(db, make_game):

    """狮子之子：敌方回合结束时鬼切在战斗区且敌方战斗区空——+2力量直击
    敌方牌手（attack_buff 攻击后核销）。"""
    _guizhan_invs(db)
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]
    g.attach_invocation("狮子之子", player=0, target=Ref(player=0, shikigami=0))
    F.move(g, 0, 0)
    F.pass_turns(g, 2)  # A 回合结束（不触发）→ B 回合结束（触发）
    assert pb.health == 25  # (3+2) 直击牌手
    assert s.temp_power == 0  # +2 随攻击后核销
    F.move(g, 0, 0)  # 己方回合开始已移回准备区，重新入战斗区
    F.pass_turns(g, 2)  # 再一轮 B 回合结束：再次触发
    assert pb.health == 20


def test_holder_in_combat_virtual(db, make_game):
    """复仇之刃视同（virtual_combat 伪关键字 → holder_in_combat 条件键）：
    鬼切在准备区视同战斗区触发鬼斩；无关键字且在准备区不触发。"""
    _guizhan_invs(db)
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]
    g.attach_invocation("狮子之子", player=0, target=Ref(player=0, shikigami=0))
    F.pass_turns(g, 2)  # 准备区、无关键字：不触发
    assert pb.health == 30
    s.keywords.append("virtual_combat")
    F.pass_turns(g, 2)
    assert pb.health == 25  # 视同战斗区：触发直击牌手


def test_inv_trigger_echo(db, make_game):
    """刀鸣之刃（inv_trigger_echo 伪关键字）：持有者的灵咒能力块收集两份——
    狮子之子触发两次（announce 双发、攻击两次，attack_buff 各自核销）。"""
    _guizhan_invs(db)
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]
    g.attach_invocation("狮子之子", player=0, target=Ref(player=0, shikigami=0))
    s.keywords.append("inv_trigger_echo")
    F.move(g, 0, 0)
    F.pass_turns(g, 2)
    assert pb.health == 20  # 两次 (3+2) 直击
    assert g.history.count("on_invocation_trigger") == 2


def test_shadow_kill_delayed_strikes_order(db, make_game):
    """影杀延时打击次序（裁决(2)，鬼刃·影杀+狮子之子+刀鸣之刃）：敌方回合结束
    狮子触发——响应本身不产新战斗仅 +2（狮子1 = 3+灵咒2+影杀2 = 7）；两次复制
    打击延时到"战斗结束后"（on_battle_end，狮子1 的 attack_buffs 已在终止点
    核销）各带战斗牌 +2（3+2=5）依次发起；刀鸣复制的狮子2 最后（仅灵咒 +2=5）。"""
    _guizhan_invs(db)
    db.cards[10010151] = F.card(  # 鬼刃·影杀同构（响应覆盖块 = 正式数据结构）
        10010151, card_type="combat", keywords=["trigger"], token=True,
        response=F.block(
            F.Step(op="attack_buff", power=2, target=T(kind="self")),
            F.Step(op="gain_shield", amount=1, target=T(kind="self")),
            F.Step(op="delay_grant", when="on_battle_end",
                   condition={"attacker_shikigami": 100101},
                   steps=[{"op": "attack_buff", "power": 2,
                           "target": {"kind": "self"}},
                          {"op": "launch_attack", "keywords": ["direct"]},
                          {"op": "attack_buff", "power": 2,
                           "target": {"kind": "self"}},
                          {"op": "launch_attack", "keywords": ["direct"]}]),
            when="on_invocation_trigger",
            condition={"invocation": "狮子之子", "player": "self"}))
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]  # 3/4 鬼切位
    g.attach_invocation("狮子之子", player=0, target=Ref(player=0, shikigami=0))
    s.keywords.append("inv_trigger_echo")
    F.move(g, 0, 0)
    F.give(g, 0, 10010151)
    powers: list[int] = []
    orig_cb = g._resolve_combat

    def spy_cb(ref, attacker, **kw):
        powers.append(attacker.eff_power)
        return orig_cb(ref, attacker, **kw)

    g._resolve_combat = spy_cb
    F.pass_turns(g, 2)  # B 回合结束触发
    assert powers == [7, 5, 5, 5]  # 狮子1 → 影杀2 → 影杀3 → 狮子2
    assert pb.health == 30 - (7 + 5 + 5 + 5)  # 四次攻击全部直击牌手
    assert any(c.id == 10010151 for c in pa.graveyard)  # 影杀已使用
    assert s.temp_power == 0  # 全部 attack_buff 已核销


def test_higekiri_nested_kill_aborts_outer_battle(db, make_game):
    """髭切插入击杀原攻击者（裁决(3)）：髭切在战斗准备步骤"攻击者移入战斗区"
    （on_enter_combat）时插入；原攻击者因此气绝则原战斗终止——无交战伤害、
    鬼切不受反击、牌手不掉血；"战斗结束后"（on_battle_end）仅嵌套战斗发一次。"""
    _guizhan_invs(db)
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]  # 鬼切位
    s.perm_power += 5  # 8/4：嵌套攻击直接击杀 3/4
    g.attach_invocation("髭切", player=0, target=Ref(player=0, shikigami=0))
    F.move(g, 0, 0)
    F.pass_turns(g, 1)
    n = len(g.history)
    g.apply({"op": "assault", "index": 0})  # B0 3/4 出击 → 准备阶段被髭切击杀
    assert pb.shikigami[0].defeated
    assert s.health == 4  # 外层战斗终止：无交战反击（嵌套反击本被免疫）
    assert pa.health == 30 and pb.health == 30  # 双方牌手无伤害
    assert g.history[n:].count("on_battle_end") == 1  # 仅髭切嵌套战斗正常完成


# ---------- 鬼斩响应（on_invocation_trigger 响应 + response 覆盖块分派） ----------

def test_response_on_invocation_trigger(db, make_game):
    """两断型响应：鬼切触发髭切时自动使用手牌响应——带 response 覆盖块的响应牌
    按效果块结算（落墓地走 steps），不发起额外战斗（dispatch 改动）；
    attack_buff 强化覆盖随后的鬼斩攻击，护甲授予生效。"""
    _guizhan_invs(db)
    db.cards[10010151] = F.card(  # 响应战斗牌（覆盖块不含必杀——lethal 授予
        10010151, card_type="combat", keywords=["trigger"], token=True,  # 通道另测）
        response=F.block(
            F.Step(op="attack_buff", power=2, target=T(kind="self")),
            F.Step(op="gain_shield", amount=1, target=T(kind="self")),
            when="on_invocation_trigger",
            condition={"invocation": "髭切", "player": "self"}))
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]
    g.attach_invocation("髭切", player=0, target=Ref(player=0, shikigami=0))
    F.move(g, 0, 0)
    F.give(g, 0, 10010151)
    F.pass_turns(g, 1)
    g.apply({"op": "assault", "index": 1})  # B1 1/6 出击：嵌套先攻 5 伤存活
    assert any(c.id == 10010151 for c in pa.graveyard)  # 响应牌已使用（落墓地）
    assert pb.shikigami[1].defeated  # 交战反击 3 击杀（嵌套先攻 5 伤后 1 血）
    # 响应授予的 1 护甲在嵌套战斗中吸收了被免疫的反击（伤害管线：护甲计算
    # 先于免疫判定）；交战阶段 1 伤落到生命
    assert s.health == 3 and s.shield == 0
    assert s.temp_power == 0  # attack_buff 攻击后核销
    # 负例：无响应牌时同样的出击——交战受 1 伤（无护甲）
    g2 = make_game()
    pa2, pb2 = F.battle_setup(g2)
    g2.attach_invocation("髭切", player=0, target=Ref(player=0, shikigami=0))
    F.move(g2, 0, 0)
    F.pass_turns(g2, 1)
    g2.apply({"op": "assault", "index": 1})
    assert pa2.shikigami[0].health == 3


def test_response_counter_on_kill(db, make_game):
    """罗城门反制（counter_on_kill）：响应登记后鬼切击杀式神（友切攻击击杀
    施法者）→ 进行中的该次出牌无效化（on_before_card_play nullified 通道，
    牌照常进墓地）；未击杀则不无效化，挂账随战斗终止清除。"""
    _guizhan_invs(db)
    db.cards[10010151] = F.card(  # 罗城门位：响应战斗牌（覆盖块分派）
        10010151, card_type="combat", keywords=["trigger"], token=True,
        response=F.block(
            F.Step(op="attack_buff", power=2, target=T(kind="self")),
            F.Step(op="counter_on_kill"),
            when="on_invocation_trigger",
            condition={"invocation": "友切", "player": "self"}))
    db.cards[10010155] = F.card(  # 敌方法术：对敌方牌手 2 伤（无效化则不结算）
        10010155, token=True,
        steps=[F.Step(op="damage", amount=2, target=T(kind="all", pool="enemy_player"))])
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]  # 3/4 鬼切位
    g.attach_invocation("友切", player=0, target=Ref(player=0, shikigami=0))
    F.move(g, 0, 0)
    F.give(g, 0, 10010151)
    F.pass_turns(g, 1)
    pb.orb = 4
    F.play(g, 1, 10010155)  # B0（座次0，3/4）使用法术 → 友切攻击 5 伤击杀
    assert pb.shikigami[0].defeated
    assert pa.health == 30  # 反制：法术效果未结算
    assert any(c.id == 10010155 for c in pb.graveyard)  # 牌照常进墓地
    assert any(c.id == 10010151 for c in pa.graveyard)
    assert g._counter_watches == []  # 条目已消耗
    # 负例：B1（1/6）使用法术——5 伤不致死，不无效化；残留挂账随战斗终止清除
    g2 = make_game()
    pa2, pb2 = F.battle_setup(g2)
    g2.attach_invocation("友切", player=0, target=Ref(player=0, shikigami=0))
    F.move(g2, 0, 0)
    F.give(g2, 0, 10010151)
    F.pass_turns(g2, 1)
    pb2.orb = 4
    F.play(g2, 1, 10010201)  # B1（100102 座次1）的空白法术
    assert not pb2.shikigami[1].defeated
    assert any(c.id == 10010201 for c in pb2.graveyard)  # 法术照常结算
    assert g2._counter_watches == []  # 战斗终止点清除残留


def test_response_counter_any_victim_and_echo(db, make_game):
    """罗城门反制定案：① 本次友切战斗中鬼切击杀**双方任一**式神
    即反制（被击杀者不限定为施法者——友切嵌套战斗中鬼切能力击杀另一敌方式神，
    进行中的法术同样无效化）；② 刀鸣之刃复制的第二次友切不携带罗城门效果
    （响应名额=窗口+事件名：同事件第二次触发时名额已占，第二张罗城门留在手牌）。"""
    _guizhan_invs(db)
    # 鬼切斩杀灵咒：友切嵌套战斗的被攻击时击杀 B1（1 力量座次，非施法者）
    db.invocations["测试斩杀"] = InvocationDef(
        name="测试斩杀", unique="none",
        abilities=[F.block(
            F.Step(op="damage", amount=6,
                   target=T(kind="all", pool="enemy_shikigami", power_eq=1)),
            when="on_before_assault")])
    db.cards[10010151] = F.card(  # 罗城门位（同 test_response_counter_on_kill）
        10010151, card_type="combat", keywords=["trigger"], token=True,
        response=F.block(
            F.Step(op="attack_buff", power=2, target=T(kind="self")),
            F.Step(op="counter_on_kill"),
            when="on_invocation_trigger",
            condition={"invocation": "友切", "player": "self"}))
    db.cards[10010155] = F.card(  # 敌方法术：对敌方牌手 2 伤（无效化则不结算）
        10010155, token=True,
        steps=[F.Step(op="damage", amount=2, target=T(kind="all", pool="enemy_player"))])
    g = make_game()
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]  # 3/4 鬼切位
    g.attach_invocation("友切", player=0, target=Ref(player=0, shikigami=0))
    g.attach_invocation("测试斩杀", player=0, target=Ref(player=0, shikigami=0))
    F.move(g, 0, 0)
    F.give(g, 0, 10010151)
    F.pass_turns(g, 1)
    pb.orb = 4
    F.play(g, 1, 10010155)  # B0 使用法术 → 友切战斗中鬼切斩杀 B1（非施法者）
    assert pb.shikigami[1].defeated  # B1 被鬼切能力击杀
    assert pa.health == 30  # 反制成立：法术效果未结算（击杀者不限定为施法者）
    assert g._counter_watches == []
    # echo：第二张罗城门不因复制的第二次友切触发
    g2 = make_game()
    pa2, pb2 = F.battle_setup(g2)
    t = pa2.shikigami[0]
    g2.attach_invocation("友切", player=0, target=Ref(player=0, shikigami=0))
    t.keywords.append("inv_trigger_echo")
    F.move(g2, 0, 0)
    F.give(g2, 0, 10010151)
    F.give(g2, 0, 10010151)
    F.pass_turns(g2, 1)
    pb2.orb = 9
    F.play(g2, 1, 10010155)  # 第一次友切：罗城门#1 反制；第二次名额已占
    assert sum(1 for c in pa2.graveyard if c.id == 10010151) == 1
    assert any(c.id == 10010151 for c in pa2.hand)  # 第二张留在手牌
    assert pa2.health == 30  # 法术被反制


# ---------- 选择生成入手（pick_generate，觉醒·鬼切"选择并凭空生成"） ----------

def test_pick_generate_guqie(db, make_game):
    """觉醒·鬼切通道：选择并**凭空生成**一张战斗牌置入手牌——
    不检索牌库、不洗牌（牌库构成与顺序不变）；>1 候选挂起 pick_generate 交互，
    作答 choice=数据 id；生成的牌 generated 标记。"""
    dummy = [10010161, 10010162, 10010163]
    for cid in dummy:
        db.cards[cid] = F.card(cid, shikigami=100101, card_type="combat",
                               token=True)
    db.cards[10010151] = F.card(
        10010151, token=True,
        steps=[F.Step(op="pick_generate", pool=dummy)])
    g = make_game()
    pa, pb = F.battle_setup(g)
    deck_before = [c.uid for c in pa.deck]
    F.play(g, 0, 10010151)
    pend = g.state.pending_choice
    assert pend["kind"] == "pick_generate"
    assert pend["options"] == dummy
    g.apply({"op": "choose", "choice": 10010162, "player": 0})
    assert g.state.pending_choice is None
    assert pa.hand[-1].id == 10010162 and pa.hand[-1].generated
    assert [c.uid for c in pa.deck] == deck_before  # 不动牌库不洗牌
    # 单候选直接生成不挂起
    db.cards[10010152] = F.card(
        10010152, token=True,
        steps=[F.Step(op="pick_generate", pool=[10010163])])
    g2 = make_game()
    pa2, _ = F.battle_setup(g2)
    F.play(g2, 0, 10010152)
    assert g2.state.pending_choice is None
    assert pa2.hand[-1].id == 10010163


# ==========================================================================
# 真实数据端到端（人面树 100401 / 樱花妖 100403，db/04_canghaidaoming）
#
# 机制边界与负例已在上方 dummy 层覆盖；本节只验真实卡面数据接线（数值、
# 目标池、关键字、形态切换链）。双方同队，A 9 鬼火（battle_setup）。
# ==========================================================================

RMS_TEAM = [100401, 100101, 100102, 100125]  # 人面树/白狼/兵俑/一目连
YHY_TEAM = [100403, 100101, 100102, 100125]  # 樱花妖/白狼/兵俑/一目连


def _rg(real_game, team, levels=None):
    g = real_game(team)
    pa, pb = F.battle_setup(g, levels)
    return g, pa, pb


def test_real_form_no_retreat(real_game):
    """扎根（10040101）：no_retreat 形态出击后己方回合开始不移回准备区。"""
    g, pa, pb = _rg(real_game, RMS_TEAM)
    F.play(g, 0, 10040101)
    s = pa.shikigami[0]
    assert s.form is not None and s.form.id == 10040101
    assert (s.base_power, s.base_health) == (2, 7)  # 形态身材覆盖
    g.apply({"op": "assault", "index": 0})  # 敌方战斗区空：打牌手
    assert pa.combat_index == 0
    F.pass_turns(g, 2)  # 经敌方回合回到己方回合开始
    assert pa.combat_index == 0 and s.form.id == 10040101  # 不移回


def test_real_switch_form_faction(real_game):
    """神木诅咒（10040102）：一目连结附风符·破 → 变诅咒之木（1/6 满血、紫岩覆写、
    旧形态入墓），气绝后派系还原苍叶。"""
    g, pa, pb = _rg(real_game, RMS_TEAM, levels={0: 1, 3: 1})
    F.play(g, 0, 10012501)  # 风符·破结附一目连（index 3）
    s = pa.shikigami[3]
    assert s.form is not None and s.form.id == 10012501
    assert s.faction == "苍叶"
    s.health = 3  # 受伤，验证切换后回满
    F.play(g, 0, 10040102, target=Ref(player=0, shikigami=3))
    assert s.form is not None and s.form.id == 10040151
    assert (s.base_power, s.base_health) == (1, 6) and s.health == 6
    assert s.faction == "紫岩" and s.perm_faction == "苍叶"  # 临时覆写
    assert any(c.id == 10012501 for c in pa.graveyard)  # 旧形态入墓
    _kill(g, 0, 3)
    assert s.form is None and s.faction == "苍叶"  # 形态随气绝离场，派系还原


def test_real_combat_base_health(real_game):
    """神木庇佑（10040104）：白狼获得 combat_base_health，出击以当前生命造伤。"""
    g, pa, pb = _rg(real_game, RMS_TEAM, levels={0: 2, 1: 1})
    F.play(g, 0, 10040104, target=Ref(player=0, shikigami=1))
    s = pa.shikigami[1]  # 白狼 3/4
    s.health = 2
    F.move(g, 1, 2)  # 敌方兵俑（1/6）入战斗区
    g.apply({"op": "assault", "index": 1})
    assert pb.shikigami[2].health == 4  # 受 2（=白狼当前生命）而非 3（力量）
    assert s.health == 1  # 受兵俑反击 1，存活


def test_real_delayed_health_of(real_game):
    """灾厄之花（10040105）：被选式神在其下个回合结束时受等同于自身生命的伤害。"""
    g, pa, pb = _rg(real_game, RMS_TEAM, levels={0: 2})
    F.play(g, 0, 10040105, target=Ref(player=1, shikigami=1))  # 点敌方白狼
    F.pass_turns(g, 1)  # 进入敌方回合：不触发
    assert not pb.shikigami[1].defeated
    F.pass_turns(g, 1)  # 敌方回合结束：白狼受等同于其生命（4）的伤害
    assert pb.shikigami[1].defeated


def test_real_field_half_health(real_game):
    """凋零之森（10040107）：每个牌手回合开始时对其所有角色造成等同于其一半生命
    （向下取整）的伤害。"""
    g, pa, pb = _rg(real_game, RMS_TEAM, levels={0: 3, 1: 1})  # 白狼 lv1 在场才吃幻境伤害
    pb.shikigami[1].health = 5  # 奇数生命验证向下取整
    F.play(g, 0, 10040107)
    F.pass_turns(g, 1)  # 敌方回合开始
    assert pb.shikigami[1].health == 3  # 白狼 5 → 5-floor(5/2)=3
    assert pb.shikigami[0].health == 3  # 人面树 6→3
    assert pb.health == 15  # 牌手 30→15
    F.pass_turns(g, 1)  # 己方回合开始（对己方同样生效）
    assert pa.shikigami[1].health == 2  # 白狼 4→2
    assert pa.health == 15


def test_real_power_eq_health(real_game):
    """觉醒·人面树（10040108）：力量等于当前生命（6+2=8），随生命浮动。"""
    g, pa, pb = _rg(real_game, RMS_TEAM, levels={0: 3})
    F.play(g, 0, 10040108)
    s = pa.shikigami[0]
    assert s.max_health == 8 and s.awakened == 10040108
    g._refresh_stat_auras()
    assert s.eff_power == 8
    s.health = 5
    g._refresh_stat_auras()
    assert s.eff_power == 5
    s.temp_power += 3  # 光环覆写：一次性力量增益（萤草闪烁/封魔符类）不影响（定案(1)）
    s.perm_power += 1
    g._refresh_stat_auras()
    assert s.eff_power == 5
    F.play(g, 0, 10040108)  # 再次觉醒：永久生命变化后立即刷新力量，无需等回合结束
    assert s.max_health == 10
    assert s.eff_power == s.health == 7


def test_full_heal_waits_for_same_turn_repeat_damage(real_game):
    """星陨全部重复伤害完成后才执行人面树的同时机全恢复，最终生命回满。"""
    game = real_game([100304, 100401, 100101, 100102], check_deck=False)
    pa, pb = F.battle_setup(game, {0: 3, 1: 3})
    pb.shikigami[1].level = 3
    pb.orb = 9
    game.state.active = 1
    F.play(game, 1, 10040108)
    game.state.active = 0
    F.play(game, 0, 10030404)
    pa.fields[0].intensity = 2
    tree = pb.shikigami[1]
    tree.health = 5
    game.rng.sample = lambda _seq, _count: [Ref(player=1, shikigami=1)]
    before = len(game.state.timeline)

    game.emit("on_turn_start", player=0)
    game._drain_queue()

    events = [entry["v"] for entry in game.state.timeline[before:]
              if entry.get("p") == 1 and entry.get("s") == 1
              and entry.get("v") in ("damage", "heal")]
    assert events == ["damage", "damage", "heal"]
    assert tree.health == tree.max_health == 8


def test_real_spell_methods(real_game):
    """樱落（10040301）双择：damage 对敌方式神 3 伤 / heal 为己方式神恢复 6（封顶）。"""
    g, pa, pb = _rg(real_game, YHY_TEAM, levels={0: 1, 1: 1})  # 白狼 lv1 在场才入目标池
    c = F.give(g, 0, 10040301)
    g.apply({"op": "play_card", "uid": c.uid,
             "target": Ref(player=1, shikigami=1)})
    assert pb.shikigami[1].health == 1  # 敌方白狼 4→1
    pa.shikigami[1].health = 2
    c = F.give(g, 0, 10040301)
    g.apply({"op": "play_card", "uid": c.uid,
             "target": Ref(player=0, shikigami=1)})
    assert pa.shikigami[1].health == 4  # 2+6 封顶 max 4


def test_real_heal_defeated_countdown(real_game):
    """樱落 heal 法对气绝己方式神：转化倒计时-1（heal_defeated_countdown 基础能力），
    减到 0 立即复活满血。"""
    g, pa, pb = _rg(real_game, YHY_TEAM, levels={0: 1, 2: 1})  # 兵俑 lv1 在场
    _kill(g, 0, 2)  # 己方兵俑气绝，倒计时 3
    s = pa.shikigami[2]
    c = F.give(g, 0, 10040301)
    g.apply({"op": "play_card", "uid": c.uid,
             "target": Ref(player=0, shikigami=2)})
    assert s.defeated and s.revive_countdown == 2  # 转化 -1 而非回血
    s.revive_countdown = 1
    c = F.give(g, 0, 10040301)
    g.apply({"op": "play_card", "uid": c.uid,
             "target": Ref(player=0, shikigami=2)})
    assert not s.defeated and s.health == s.max_health == 6  # 减到 0 复活满血


def test_real_awaken_keyword_rebind(real_game):
    """觉醒·樱花妖（10040305）：能力伪关键字换绑为 heal+damage 双转化通道。"""
    g, pa, pb = _rg(real_game, YHY_TEAM, levels={0: 2})
    s = pa.shikigami[0]
    assert s.perm_keywords == ["heal_defeated_countdown"]  # 基础能力伪关键字
    F.play(g, 0, 10040305)
    assert s.awakened == 10040305
    assert set(s.perm_keywords) == {"heal_defeated_countdown",
                                    "damage_defeated_countdown"}


def test_real_after_assault_convert(real_game):
    """绚烂之舞（10040304）：敌方式神攻击后对其 2 伤；攻击者已气绝时转化倒计时+1。"""
    g, pa, pb = _rg(real_game, YHY_TEAM, levels={0: 2})
    F.play(g, 0, 10040304)  # 樱花妖结附绚烂之舞
    F.move(g, 0, 1)  # 己方白狼（3/4）入战斗区
    F.pass_turns(g, 1)  # 敌方回合
    es = pb.shikigami[1]  # 敌方白狼
    es.health = 3
    g.apply({"op": "assault", "index": 1})  # 撞己方白狼：受反击 3 → 气绝（cd3）
    assert es.defeated and es.revive_countdown == 4  # 绚烂之舞转化 +1


def test_real_repeat_heal_all_friendly(real_game):
    """绽放（10040303）：为己方所有式神恢复3生命并重复一次；气绝目标经基础
    能力逐段减少倒计时，敌方气绝式神不受影响，也不再对牌手造成倒计时伤害。"""
    g, pa, pb = _rg(real_game, YHY_TEAM, levels={0: 2, 1: 1, 2: 1})
    pa.shikigami[1].health = 1
    _kill(g, 0, 2, countdown=2)  # 己方兵俑 cd2，两段后复活
    _kill(g, 1, 1)  # 敌方白狼 cd3
    F.play(g, 0, 10040303)
    assert pa.shikigami[1].health == 4
    assert not pa.shikigami[2].defeated and pa.shikigami[2].health == 6
    assert pb.shikigami[1].defeated and pb.shikigami[1].revive_countdown == 3
    assert pa.health == 30 and pb.health == 30


def test_real_wave_repeat(real_game):
    """樱吹雪（10040307，0928 改版）：伤害池=所有敌方式神、治疗池=所有己方式神
    （含樱花妖自己）；"重复此效果一次"= 至多重复 1 次（repeat_on_kill/revive=1），
    伤害段全部重复完才进治疗段；气绝目标按结算时能力转化——未觉醒气绝敌方
    不受伤害转化、气绝己方治疗 -1（复活触发治疗整波重复）；觉醒后气绝敌方
    伤害转化 +1。"""
    # 局 1（未觉醒）：伤害波 白狼(2血)首波致死→重复 1 波；一目连(4血)第二波致死
    # ——其新击杀不再引出第三波（兵俑 6→4→2 存活即证据）；己方不受伤害；
    # 治疗波复活己方兵俑(cd1)→重复 1 波
    g, pa, pb = _rg(real_game, YHY_TEAM, levels={0: 3, 2: 1})
    pb.shikigami[1].health = 2  # 敌方白狼 2 血（首波致死）
    pb.shikigami[3].health = 4  # 敌方一目连 4 血（次波致死——新击杀不引第三波）
    _kill(g, 0, 2, countdown=1)  # 己方兵俑气绝 cd1（治疗波转化复活）
    F.play(g, 0, 10040307)
    w = pb.shikigami[1]
    assert w.defeated and w.revive_countdown == 3  # 未觉醒：气绝敌方伤害拦截（cd 不变）
    assert pb.shikigami[3].defeated                # 一目连：第二波 2→0
    assert pb.shikigami[2].health == 2  # 敌方兵俑 6→4→2：无第三波（至多重复 1 次）
    assert pa.shikigami[0].health == 5  # 樱花妖满血未变：己方不入伤害池
    assert not pa.shikigami[2].defeated and pa.shikigami[2].health == 6  # 治疗波复活满血
    # 局 2（觉醒）：气绝敌方目标伤害转化 +1；敌方不受治疗；无复活则治疗波不重复
    g, pa, pb = _rg(real_game, YHY_TEAM, levels={0: 3})
    F.play(g, 0, 10040305)  # 觉醒·樱花妖（换绑双通道）
    pb.shikigami[1].health = 2
    F.play(g, 0, 10040307)
    w = pb.shikigami[1]
    assert w.defeated and w.revive_countdown == 4  # 波1 击杀 cd3 → 波2 转化 +1
    assert pb.shikigami[2].health == 2  # 敌方兵俑 6→4→2（无治疗——治疗池仅己方）
    assert pb.shikigami[0].health == 1  # 镜像同名樱花妖在敌方池照常受伤害两波 5→3→1


def test_real_switch_form_chain(real_game):
    """落英缤纷⇄晚樱之意（10040351/52）：己方式神复活→按复活者基础力量次数打敌方
    后切晚樱；敌方式神气绝→按气绝者基础力量次数奶己方（优先受伤）后切回；
    落英缤纷进场羁绊奶（桃花妖在场）。"""
    team = [100403, 100119, 100102, 100103]  # 樱花妖/桃花妖/兵俑/茨木（紫岩+红莲两派系）
    g, pa, pb = _rg(real_game, team, levels={0: 2, 1: 1, 2: 1, 3: 1})
    pa.shikigami[2].health = 3  # 己方兵俑受伤（羁绊唯一目标）
    F.play(g, 0, 10040351)  # 结附落英缤纷（协战衍生牌直接发手打出）
    s = pa.shikigami[0]
    assert s.form is not None and s.form.id == 10040351
    assert pa.shikigami[2].health == 6  # 羁绊：桃花妖奶受伤兵俑 3
    _kill(g, 0, 3, countdown=1)  # 己方茨木气绝 cd1
    b_total = sum(x.health for x in pb.shikigami)  # 5+6+6+4=21
    F.play(g, 0, 10040303)  # 绽放复活茨木 → 落英缤纷触发
    assert not pa.shikigami[3].defeated
    assert pa.health == 30  # 新版绽放不再有倒计时造伤
    # 茨木基础力量 3 → 随机对敌方式神 1 伤 ×3（总量断言规避随机）
    assert sum(x.health for x in pb.shikigami) == b_total - 3
    assert s.form.id == 10040352  # 切晚樱之意
    pa.shikigami[2].health = 4  # 兵俑再受伤（晚樱唯一受伤目标）
    _kill(g, 1, 0)  # 敌方樱花妖气绝 → 晚樱之意触发
    g._drain_queue()  # 直调 check_defeated 后手动排空（on_shikigami_defeated 为延时时机）
    assert pa.shikigami[2].health == 6  # 樱花妖基础力量 2 → 奶 2×2 全落兵俑
    assert s.form.id == 10040351  # 切回落英缤纷


def test_real_bond_include_player(real_game):
    """落英缤纷（10040351）羁绊"己方受伤角色"含牌手（维护者答复定案）：
    仅己方牌手受伤时必奶牌手。"""
    team = [100403, 100119, 100102, 100103]  # 樱花妖/桃花妖/兵俑/茨木
    g, pa, pb = _rg(real_game, team, levels={0: 2, 1: 1})
    pa.health = 27  # 己方牌手受伤（式神全满血，池内唯一目标）
    F.play(g, 0, 10040351)  # 结附落英缤纷 → 羁绊：桃花妖奶己方受伤角色 3
    assert pa.health == 30


# ---------- 灵咒真实数据（迟钝 100402 / 鸮之守护 100405 / 八尺琼曲玉 100408） ----------

def test_real_invocations_loaded(gdb):
    """三张灵咒定义入库：字段与 text（逐字 = card_data_raw.md）校验；环境解析
    at_date 在发布日期前不可用、当日可用。"""
    d = gdb.invocations["迟钝"]
    assert d.unique == "unique" and d.keywords == ["stun"]
    assert d.abilities[0].countdown == 2 and d.abilities[0].once
    assert d.text == "[唯一]。[眩晕]。[倒计时2]：{使跳跳哥哥发起一次攻击}。生效后移除。"
    x = gdb.invocations["鸮之守护"]
    assert x.unique == "unique" and x.abilities[0].when == "on_before_health"
    assert x.text == "[唯一]。受到伤害时减少1点。"
    y = gdb.invocations["八尺琼曲玉"]
    assert y.unique == "unique" and y.power == 1
    assert y.text == "[唯一]。结附的式神获得1力量。"
    old = gdb.at_date(20200624)  # 03 月夜幻响环境：04 包灵咒尚未发布
    assert "迟钝" not in old.invocations and "鸮之守护" not in old.invocations
    assert "迟钝" in gdb.at_date(20200928).invocations


def test_real_invocations_pack04_new_loaded(gdb):
    """梦魇（06_shimengmo）与鬼斩三灵咒（09_guiqie）入库：字段与 text
    （逐字 = card_data_raw.md）校验。"""
    m = gdb.invocations["梦魇"]
    assert m.unique == "none" and m.draw_trigger is not None
    step = m.draw_trigger.steps[0]
    assert step.op == "damage" and step.amount == 3
    assert m.text == ("当敌方抽到结附‘梦魇’的牌时，对敌方牌手造成3点伤害。"
                      "当结附‘梦魇’的牌离开牌库时，移除结附于其上的‘梦魇’。")
    z = gdb.invocations["髭切"]
    assert z.unique == "shikigami_unique"
    ab = z.abilities[0]
    assert ab.when == "on_enter_combat" and ab.timing == "insert"
    # 最新版（20201224）：敌方进入战斗区 + 鬼切视同战斗区 + 敌方回合限定
    assert ab.condition["player"] == "opponent"
    assert ab.condition["holder_in_combat"] is True
    assert ab.condition["active"] == "opponent"
    assert [s.op for s in ab.steps] == ["announce_invocation", "grant_immunity",
                                        "launch_attack"]
    assert (ab.steps[1].model_extra or {}).get("kind") == "all"
    y = gdb.invocations["友切"]
    assert y.abilities[0].when == "on_before_card_play"
    assert y.abilities[0].condition.get("card_type") == "spell"
    assert (y.abilities[0].steps[2].model_extra or {}).get("at") == "targets"
    sh = gdb.invocations["狮子之子"]
    assert sh.abilities[0].when == "on_turn_end"
    assert sh.abilities[0].condition.get("combat_empty") == "enemy"
    assert (sh.abilities[0].steps[1].model_extra or {}).get("power") == 2
    old = gdb.at_date(20200928)
    for name in ("髭切", "友切"):
        invocation = old.invocations[name]
        grant = next(step for step in invocation.abilities[0].steps
                     if step.op == "grant_immunity")
        assert (grant.model_extra or {}).get("kind") == "all"


def test_real_invocation_damage_reduce(real_game):
    """鸮之守护在扣减生命前减伤：护甲先按原伤害量吸收，破甲先按原伤害量增幅。"""
    g, pa, pb = _rg(real_game, [100405, 100101, 100102, 100125], levels={0: 1, 1: 1})
    s0, s1 = pa.shikigami[0], pa.shikigami[1]
    g.attach_invocation("鸮之守护", player=0, target=Ref(player=0, shikigami=0))
    hp0, hp1 = s0.health, s1.health
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 3, None)
    g.deal_to_shikigami(Ref(player=0, shikigami=1), 3, None)
    assert s0.health == hp0 - 2  # 减少 1 点
    assert s1.health == hp1 - 3  # 未结附者全额

    s0.shield = 3
    hp0 = s0.health
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 3, None)
    assert s0.health == hp0 and s0.shield == 0  # 3 点护甲全部吸收，不减免护甲消耗
    s0.shield = -2
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 1, None)
    assert s0.health == hp0 - 2 and s0.shield == 0  # (1 + 2 破甲) - 1 减伤


def test_real_coffin_entity_loaded(gdb):
    """棺材占位实体（10040299）入库：kind=transform 不能攻击 0/3、coffin_assault
    跳跳家族名单、倒计时1 一次型能力块（归零=coffin_revive），text 逐字。"""
    d = gdb.at_date(20200928).shikigami[10040299]  # 旧版[不屈]；20210330 另见版本回归
    assert d.kind == "transform" and d.no_attack
    assert (d.power, d.health) == (0, 3)
    assert d.coffin_assault == [100402, 100131, 100120]
    ab = d.abilities[0]
    assert ab.countdown == 1 and ab.once
    assert ab.steps[0].op == "coffin_revive" and ab.steps[0].target.kind == "self"
    assert d.text == ("不能攻击。[倒计时1]：{移除此牌，复活原式神。"
                      "若该式神是跳跳哥哥、跳跳妹妹或跳跳弟弟，使其发起一次攻击，"
                      "本次战斗获得[不屈]。}")
    assert 10040299 not in gdb.at_date(20200624).shikigami  # 发布前环境不可用


SM_TEAM = [100404, 100101, 100102, 100125]  # 三目/白狼/兵俑/一目连


def test_real_clue_self_trigger(real_game):
    """线索·休憩（10040462，定案(6)）：线索也是委托牌（subtype=quest）；"使用牌时"
    晚于法术牌能力进场——线索自身使用即触发回血，此后使用委托牌再触发。"""
    g, pa, pb = _rg(real_game, SM_TEAM, levels={0: 3, 1: 1})
    pa.health = 10
    F.play(g, 0, 10040462)  # 自身（委托牌）使用：能力进场后触发
    assert pa.health == 13
    F.play(g, 0, 10040462)  # 第二张：旧监听 + 自身各触发一次
    assert pa.health == 19
    F.play(g, 0, 10010101)  # 非委托牌不触发
    assert pa.health == 19


def test_real_clue_damage_choose_target(real_game):
    """线索·判明（10040466，定案(6)）：主动使用时选择合法目标（双方任一角色）——
    选择敌方式神造成 30 伤。"""
    g, pa, pb = _rg(real_game, SM_TEAM, levels={0: 3, 1: 1})
    pa.quest_counts["quest_used"] = 10
    c = F.give(g, 0, 10040466)
    g.apply({"op": "play_card", "uid": c.uid,
             "target": Ref(player=1, shikigami=1)})
    assert pb.shikigami[1].defeated  # 30 伤致气绝


def test_real_assault_defeated_gate(real_game):
    """飘零之舞（10040308，定案(2)）：出击目标含气绝者按樱花妖门控——己方气绝
    （基础/觉醒在场）可指定，攻击己方气绝转化为恢复→每段气绝倒计时 -1、无反击；
    敌方气绝仅觉醒（damage_defeated_countdown 在场）后可指定，每段战斗伤害转化
    倒计时 +1；连击两段均不因气绝状态变化而跳过，未觉醒指定敌方气绝非法。"""
    g, pa, pb = _rg(real_game, YHY_TEAM, levels={0: 3, 2: 1})
    F.play(g, 0, 10040308)  # 飘零之舞结附樱花妖
    _kill(g, 0, 2)  # 己方兵俑气绝 cd3
    g.apply({"op": "assault", "index": 0,
             "target": {"player": 0, "shikigami": 2}})  # 攻击己方气绝兵俑
    assert pa.shikigami[2].revive_countdown == 1  # 连击两段恢复转化各 -1
    assert pa.shikigami[0].health == 7  # 无反击（3/7 形态满血）
    # 未觉醒：敌方气绝不可指定
    F.pass_turns(g, 2)  # 回到己方回合
    _kill(g, 1, 1)  # 敌方白狼气绝 cd3
    with pytest.raises(IllegalAction):
        g.apply({"op": "assault", "index": 0,
                 "target": {"player": 1, "shikigami": 1}})
    # 觉醒后：敌方气绝可指定，战斗伤害转化 +1、无反击
    F.play(g, 0, 10040305)  # 觉醒·樱花妖（换绑双通道）
    hp0 = pa.shikigami[0].health
    g.apply({"op": "assault", "index": 0,
             "target": {"player": 1, "shikigami": 1}})
    assert pb.shikigami[1].revive_countdown == 5  # 连击两段伤害转化各 +1
    assert pa.shikigami[0].health == hp0  # 气绝者不反击


def test_real_raw_text_updates(gdb):
    d = gdb.at_date(20200928)
    expected = {
        10040702: "选择一张御馔津的符咒牌置入手牌，御馔津获得3能量。",
        10040708: "使一个敌方式神本回合获得‘对其攻击的式神获得[暴击]和[贯通]’。",
        10040755: "使一个敌方式神本回合获得‘对其攻击的式神获得[暴击]和[贯通]’。",
        10040756: "使一个敌方式神本回合获得‘对其攻击的式神获得[暴击]和[贯通]’。",
        10040801: "[贯通]。将‘八尺琼曲玉’结附于大岳丸。",
        10040802: "将‘八尺琼曲玉’结附于一个己方式神，并使其获得[屏障]。[响应]：{当己方式神被攻击时，自动对其使用此牌。}",
        10040805: "将‘八尺琼曲玉’结附于一个己方式神。[觉醒]：{‘八尺琼曲玉’结附于大岳丸时效果翻倍。当结附‘八尺琼曲玉’的己方式神消灭敌方式神时，‘八尺琼曲玉’效果+1。}",
    }
    assert {cid: d.cards[cid].text for cid in expected} == expected
    assert [s.op for s in d.cards[10040805].effects.steps] == [
        "attach_invocation", "inv_bonus_on_kill"]


def test_real_piercing_invocation_combat_without_conditional_fast(real_game, gdb):
    """20200928 麓鸣·穿自带贯通并结附灵咒；已有场上灵咒也不触发旧增强瞬发。"""
    team = [100408, 100101, 100102, 100103]
    g = F.mk_game(gdb.at_date(20200928), team=team, check_deck=False)
    pa, pb = F.battle_setup(g, {0: 1, 1: 1})
    g.attach_invocation("八尺琼曲玉", player=0, target=Ref(player=0, shikigami=1))
    pb.shikigami[1].health = 4
    F.move(g, 1, 1)
    F.play(g, 0, 10040801)
    assert g.db.cards[10040801].keywords == ["piercing"]
    assert not g.db.cards[10040801].conditional_keywords
    assert pa.orb == 8 and not pa.fast_used
    assert any(e["name"] == "八尺琼曲玉" for e in pa.shikigami[0].invocations)
    assert pb.health == 29  # 结附后 5 攻，4 血目标段 + 1 贯通溢出


def test_real_invocation_barrier_active_and_response(real_game):
    """覆土之术主动/响应均授予一次性屏障：首次伤害归零并消耗，第二次正常受伤。"""
    team = [100408, 100101, 100102, 100103]
    g = real_game(team, check_deck=False)
    pa, pb = F.battle_setup(g, {0: 1, 1: 1})
    target = Ref(player=0, shikigami=1)
    F.play(g, 0, 10040802, target=target)
    s = pa.shikigami[1]
    assert "barrier" in s.one_shot_keywords
    assert not any(e.get("once") for e in s.immunities)
    hp = s.health
    g.deal_to_shikigami(target, 3, Ref(player=1, shikigami=0))
    assert s.health == hp and "barrier" not in s.one_shot_keywords
    g.deal_to_shikigami(target, 3, Ref(player=1, shikigami=0))
    assert s.health == hp - 3

    g2 = real_game(team, check_deck=False)
    pa2, pb2 = F.battle_setup(g2, {0: 1, 1: 1})
    pb2.orb = 9
    F.give(g2, 1, 10040802)
    pa2.shikigami[1].perm_power = -3  # 0 攻：响应授予后不消耗屏障
    F.move(g2, 1, 0)
    F.move(g2, 0, 1)
    g2.apply({"op": "assault", "index": 1})
    assert "barrier" in pb2.shikigami[0].one_shot_keywords
    assert not any(e.get("once") for e in pb2.shikigami[0].immunities)


def test_real_battle_immunity_requires_preexisting_invocation(real_game):
    """麓鸣·袭：本牌结附的灵咒不令增强自满足；使用前已有灵咒才免疫反击。"""
    team = [100408, 100101, 100102, 100103]
    g = real_game(team, check_deck=False)
    pa, pb = F.battle_setup(g, {0: 2})
    F.move(g, 1, 1)  # 敌方兵俑驻战斗区，反击 1
    F.play(g, 0, 10040803)
    assert pa.shikigami[0].health == 3  # 4 - 1：本牌刚结附，未获得免疫

    g2 = real_game(team, check_deck=False)
    pa2, pb2 = F.battle_setup(g2, {0: 2, 1: 1})
    g2.attach_invocation("八尺琼曲玉", player=0, target=Ref(player=0, shikigami=1))
    F.move(g2, 1, 1)
    F.play(g2, 0, 10040803)
    assert pa2.shikigami[0].health == 4  # 使用前已有：免疫反击


def test_parallel_wave_conversions_share_visual_groups(real_game):
    """樱吹雪每波伤害/治疗及气绝倒计时转化均为同组并行动画。"""
    g, pa, pb = _rg(real_game, YHY_TEAM, levels={0: 3, 2: 1})
    F.play(g, 0, 10040305)
    for index in range(4):
        _kill(g, 1, index)
    _kill(g, 0, 2, countdown=2)
    for index, shiki in enumerate(pa.shikigami):
        if not shiki.defeated:
            shiki.health = 1
    g.state.timeline.clear()
    F.play(g, 0, 10040307)
    damage_wave = [entry for entry in g.state.timeline
                   if entry.get("k") == "v" and entry.get("v") == "countdown"
                   and entry.get("p") == 1]
    assert len(damage_wave) == 4
    assert len({entry.get("g") for entry in damage_wave}) == 1
    assert damage_wave[0].get("g") is not None
    heal_wave = [entry for entry in g.state.timeline
                 if entry.get("k") == "v" and entry.get("p") == 0
                 and entry.get("v") in ("heal", "countdown")]
    assert any(entry["v"] == "heal" for entry in heal_wave)
    assert any(entry["v"] == "countdown" for entry in heal_wave)
    assert len({entry.get("g") for entry in heal_wave}) == 1
    assert heal_wave[0].get("g") is not None


def test_parallel_aoe_stat_changes_share_visual_group(real_game):
    """蜃楼观光的力量/生命与全部己方式神在同一组同步刷新。"""
    g, pa, _pb = _rg(real_game, SM_TEAM, levels={0: 3, 1: 1, 2: 1, 3: 1})
    g.state.timeline.clear()
    F.play(g, 0, 10040407)
    stats = [entry for entry in g.state.timeline
             if entry.get("k") == "v" and entry.get("v") == "stat"
             and entry.get("p") == 0 and (entry.get("r") or {}).get("reason") != "orb_spend"]
    assert len(stats) == 4
    assert len({entry.get("g") for entry in stats}) == 1
    assert stats[0].get("g") is not None
    assert all(entry["r"]["power"] == pa.shikigami[entry["s"]].eff_power
               and entry["r"]["max_health"] == pa.shikigami[entry["s"]].max_health
               for entry in stats)
