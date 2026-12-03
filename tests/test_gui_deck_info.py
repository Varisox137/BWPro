"""热坐与联机共用的牌库详情弹窗。"""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication, QDialog

from client.gui.battle import DeckInvocationDialog, HotseatView
from client.gui.deck_info import DeckInfoDialog
from client.gui.online import OnlineBattleView
from core.model import GameConfig
from tests import factories as F
from tests.test_divination import _answer_all, _divine_card


@pytest.fixture
def qapp():
    return QApplication.instance() or QApplication([])


def _color_pixmap(width, height):
    pixmap = QPixmap(width, height)
    pixmap.fill()
    return pixmap


def test_deck_info_dialog_shows_positions_card_art_backs_and_invocations(
        qapp, db, monkeypatch):
    groups = [
        {"kind": "card", "card": {"uid": 1, "id": 10010101}, "position": 1},
        {"kind": "backs", "first": 2, "last": 19},
        {"kind": "card", "card": {"uid": 2, "id": 10010201}, "position": 20},
    ]
    monkeypatch.setattr("client.gui.deck_info.card_pixmap",
                        lambda *_args, **_kwargs: _color_pixmap(180, 360))
    monkeypatch.setattr("client.gui.deck_info.cardback_pixmap",
                        lambda *_args, **_kwargs: _color_pixmap(180, 360))

    dialog = DeckInfoDialog(groups, {"梦魇": 2, "缘结": 1}, db=db,
                            player_name="玩家A", cardback_side="own")

    assert dialog.position_texts == ["1", "2-19", "20"]
    assert [label.text() for label in dialog.invocation_labels] == ["梦魇 × 2", "缘结 × 1"]
    assert [item.cdef.id for item in dialog.known_cards] == [10010101, 10010201]
    assert len(dialog.back_ranges) == 1 and dialog.back_ranges[0] == (2, 19)
    assert all(not item.art_label.pixmap().isNull() for item in dialog.group_widgets)
    assert all(item.art_label.height() >= 330 for item in dialog.group_widgets)
    assert dialog.windowTitle() == "玩家A的牌库详情"
    assert dialog.title_label.text() == "正在查看玩家A的牌库"
    from PySide6.QtCore import Qt
    assert dialog.scroll_area.horizontalScrollBarPolicy() == Qt.ScrollBarAlwaysOff
    dialog.close()


def test_deck_info_dialog_shows_single_unknown_position_without_range(qapp, db):
    dialog = DeckInfoDialog([{"kind": "backs", "first": 7, "last": 7}], {}, db=db)
    assert dialog.position_texts == ["7"]
    dialog.close()


def test_hotseat_deck_dialog_uses_real_groups_and_shared_implementation(
        qapp, db, tmp_path, monkeypatch):
    _divine_card(db, count=1)
    view = HotseatView(db, store_path=tmp_path / "decks.json")
    players = [("玩家A", list(F.TEAM), F.deck_of(*F.TEAM)),
               ("玩家B", list(F.TEAM), F.deck_of(*F.TEAM))]
    view.start_game(*players, seed=7, first=0, shuffle_team=False, mulligan=False,
                    config=GameConfig(auto_skip_upgrade=True))
    game = view.game
    player = game.state.players[0]
    player.orb = 3
    known = player.deck[0]
    known.invocations.append({"name": "梦魇"})
    card = F.give(game, 0, 10010151)
    game.apply({"op": "play_card", "uid": card.uid})
    _answer_all(game, [(known.uid, "top")])
    opened = []
    monkeypatch.setattr(QDialog, "exec", lambda dialog: opened.append(dialog))

    view._scene_read_detail("deck_back", ("deck_back", 0, 0))

    assert len(opened) == 1
    assert type(opened[0]) is DeckInfoDialog
    assert DeckInvocationDialog is DeckInfoDialog
    assert opened[0].position_texts[0] == "1"
    assert [label.text() for label in opened[0].invocation_labels] == ["梦魇 × 1"]
    view.close()


def test_online_deck_dialog_uses_server_groups_instead_of_sanitized_cards(
        qapp, db, make_game, monkeypatch):
    game = make_game()
    payload = game.state.model_dump(mode="json")
    target_card = game.state.players[1].deck[0]
    payload["deck_info"] = [
        [{"kind": "backs", "first": 1, "last": len(game.state.players[0].deck)}],
        [{"kind": "card", "card": target_card.model_dump(mode="json"), "position": 1},
         {"kind": "backs", "first": 2, "last": len(game.state.players[1].deck)}],
    ]
    payload["deck_invocations"] = [{}, {"梦魇": 1}]
    view = OnlineBattleView(db, send_command=lambda _command: None)
    view.me = 0
    view.set_state(payload, log=[], timeline=[])
    opened = []
    monkeypatch.setattr(QDialog, "exec", lambda dialog: opened.append(dialog))

    view._scene_read_detail("deck_back", ("deck_back", 1, 0))

    assert len(opened) == 1 and type(opened[0]) is DeckInfoDialog
    assert opened[0].groups == payload["deck_info"][1]
    assert opened[0].position_texts == ["1", f"2-{len(game.state.players[1].deck)}"]
    assert opened[0].known_cards[0].cdef.id == target_card.id
    assert [label.text() for label in opened[0].invocation_labels] == ["梦魇 × 1"]
    view.close()
