"""移除灵咒进行额外出击的通用规则。"""
from client.gui.battle import HotseatView
from core.model import CardInstance, Ref
from db.schema import InvocationDef
from tests import factories


def _setup_invocation_assault(db, game):
    db.invocations["测试宵月"] = InvocationDef(name="测试宵月", unique="unique")
    db.cards[10010152] = factories.card(
        10010152, shikigami=100101, card_type="form", form_power=3, form_health=5,
        tags=["assault_invocation:测试宵月"])
    p = game.state.players[0]
    form = CardInstance(uid=game.state.next_uid, id=10010152)
    game.state.next_uid += 1
    p.shikigami[0].form = form
    p.shikigami[1].level = 1
    game.attach_invocation("测试宵月", player=0,
                           target=Ref(player=0, shikigami=0))
    game.state.players[1].shield = 0
    return p


def test_invocation_assault_ignores_normal_count_and_orb(db, make_game):
    game = make_game()
    p = _setup_invocation_assault(db, game)
    p.assaults_left = 0
    p.orb = 0
    old_health = game.state.players[1].health

    assert game.assault_error(0, 1) is None
    game.apply({"op": "assault", "index": 1, "use_invocation": "测试宵月"})

    assert game.state.players[1].health == old_health - p.shikigami[1].eff_power
    assert p.assaults_left == 0
    assert p.orb == 0
    assert not p.shikigami[0].invocations
    assert game.assault_error(0, 1) == "本回合已没有出击次数"


def test_normal_assault_does_not_consume_invocation(db, make_game):
    game = make_game()
    p = _setup_invocation_assault(db, game)
    p.assaults_left = 1
    p.orb = 1

    game.apply({"op": "assault", "index": 1})

    assert p.assaults_left == 0
    assert p.orb == 0
    assert len(p.shikigami[0].invocations) == 1


def test_battle_view_assault_sends_invocation_option(db, make_game):
    game = make_game()
    p = _setup_invocation_assault(db, game)
    p.assaults_left = 0
    p.orb = 0

    class View:
        def __init__(self):
            self.game = game
            self.commands = []

        def _inputs_open(self):
            return True

        def apply_command(self, command):
            self.commands.append(command)
            return True

    view = View()
    assert HotseatView.assault(view, 1)
    assert view.commands == [{"op": "assault", "index": 1,
                              "use_invocation": "测试宵月"}]
