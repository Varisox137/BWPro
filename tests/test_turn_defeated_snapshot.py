"""上一半回合开始时的气绝快照效果。"""
from db.schema import Step
from tests import factories


SNAP_CARD = 10010153


def test_previous_half_turn_defeated_snapshot_drives_destroy_and_revive(db, make_game):
    db.cards[SNAP_CARD] = factories.card(
        SNAP_CARD, steps=[Step(op="reconcile_defeated_snapshot")])
    game = make_game()
    for p in game.state.players:
        for s in p.shikigami:
            s.level = 1
    p0, p1 = game.state.players
    # 快照：双方各一座已气绝、一座未气绝；另一座 0 级未出战不参与。
    p0.shikigami[0].defeated = False
    p0.shikigami[1].defeated = True
    p1.shikigami[0].defeated = True
    p1.shikigami[1].defeated = False
    p0.shikigami[3].level = 0
    p0.shikigami[3].defeated = True
    game._record_turn_start_defeated()
    game._record_turn_start_defeated()  # 推进一半回合：上一快照成为效果读取对象

    # 当前状态与快照相反；对应消灭/复活仍按快照执行。
    p0.shikigami[0].defeated = True
    p0.shikigami[1].defeated = False
    p1.shikigami[0].defeated = False
    p1.shikigami[1].defeated = True
    game.state.active = 1
    p1.orb = 3
    card = factories.give(game, 1, SNAP_CARD)
    game.apply({"op": "play_card", "uid": card.uid})

    assert not p0.shikigami[0].defeated
    assert p0.shikigami[1].defeated
    assert p1.shikigami[0].defeated
    assert not p1.shikigami[1].defeated
    assert p0.shikigami[3].defeated
