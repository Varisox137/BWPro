"""占卜及关联选择在热坐/联机共用视图层的指令 schema。"""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication

from client.gui.battle import HotseatView
from client.gui.card_options import resolve_card_option
from core.model import GameConfig
from tests import factories
from tests.test_divination import DIVINE_CARD, _divine_card


class _View:
    def __init__(self, game):
        self.game = game
        self.commands = []

    def apply_command(self, command):
        self.commands.append(command)
        return True


def test_divine_answer_sends_zone_and_uses_pending_preview(db, make_game):
    _divine_card(db, count=1, side="enemy")
    game = make_game()
    game.state.players[0].orb = 3
    card = factories.give(game, 0, DIVINE_CARD)
    game.apply({"op": "play_card", "uid": card.uid})
    pending = game.state.pending_choice
    view = _View(game)

    assert HotseatView.answer_pending(view, (pending["options"][0], "bottom"))
    assert view.commands == [{"op": "choose", "player": 0,
                              "uid": pending["options"][0], "zone": "bottom"}]

    option = resolve_card_option(game, 0, pending, pending["options"][0],
                                 pending["previews"][0])
    assert option.cdef.id == pending["previews"][0]["card_id"]
    assert option.instance is None


@pytest.fixture
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def hotseat(qapp, db, tmp_path):
    widget = HotseatView(db, store_path=tmp_path / "decks.json")
    widget.timeline_timer.stop()
    yield widget
    widget.close()
    widget.deleteLater()
    qapp.processEvents()


def test_hotseat_divine_dialog_places_selected_card_at_bottom(qapp, hotseat):
    db = hotseat.db
    _divine_card(db, count=1, side="self")
    players = [("玩家A", list(factories.TEAM), factories.deck_of(*factories.TEAM)),
               ("玩家B", list(factories.TEAM), factories.deck_of(*factories.TEAM))]
    hotseat.start_game(*players, seed=7, first=0, shuffle_team=False, mulligan=False,
                       config=GameConfig(auto_skip_upgrade=True))
    game = hotseat.game
    p = game.state.players[0]
    p.orb = 3
    first, second = p.deck[:2]
    card = factories.give(game, 0, DIVINE_CARD)
    game.apply({"op": "play_card", "uid": card.uid})
    hotseat.refresh()
    dialog = hotseat.choice_dialog

    assert dialog is not None
    assert dialog.divine_zone is not None
    dialog.divine_zone.setCurrentIndex(1)
    dialog._answer(first.uid)
    qapp.processEvents()

    assert game.state.pending_choice is None
    assert p.deck[0] is second
    assert p.deck[-1] is first
