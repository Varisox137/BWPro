"""对局美术资源、配置与结构化视觉事件测试。"""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from PySide6.QtCore import QEvent
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication

from client.gui.portrait import bwpdiy_root
from client.gui.ui_assets import (
    dice_face, end_turn_button_pixmap, load_gui_settings, named_cardbacks,
    save_gui_settings, turn_pixmap, unnamed_misc_images,
)
from core.model import Ref
from tests import factories as F
from tests.factories import play


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app
    QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    app.processEvents()


def test_dice_faces_preserve_six_face_template_frame(qapp):
    faces = [dice_face(value) for value in range(1, 7)]
    assert all(face.size().width() == 128 and face.size().height() == 128 for face in faces)
    assert len({face.toImage().cacheKey() for face in faces}) == 6
    dice_root = bwpdiy_root() / "assets" / "dice"
    template = QPixmap(str(dice_root / "black_6.png")).toImage()
    for value, face in enumerate(faces, 1):
        assert (dice_root / f"black_{value}.png").is_file()
        image = face.toImage()
        for y in range(128):
            for x in range(128):
                if x < 12 or y < 12 or x >= 116 or y >= 116:
                    assert image.pixelColor(x, y) == template.pixelColor(x, y)


def test_named_cardbacks_and_persistent_defaults(tmp_path):
    root = bwpdiy_root() / "assets" / "cardbacks"
    names = named_cardbacks(root)
    assert "月明风清" in names
    assert "f8694068" not in names
    assert not any(name.startswith("empty_deck_") for name in names)
    path = tmp_path / "gui.json"
    assert load_gui_settings(path) == {
        "own_cardback": "月明风清", "enemy_cardback": "月明风清",
        "end_turn_background": "", "opponent_turn_background": "", "turn_background": "",
        "end_turn_variant": "golden", "opponent_turn_variant": "golden",
        "defeated_variant": "rose", "upgrade_variant": "yellow",
        "player_name": "玩家", "last_started_version": "",
        "fixed_seed_enabled": "0", "fixed_seed": "1",
    }
    save_gui_settings({"own_cardback": "三途花境", "enemy_cardback": "月明风清"}, path)
    assert load_gui_settings(path)["own_cardback"] == "三途花境"
    path.write_text('{"defeated_variant": "white"}', encoding="utf-8")
    assert load_gui_settings(path)["defeated_variant"] == "rose"
    assert (bwpdiy_root() / "assets" / "animations" / "defeat_rose.png").is_file()
    assert not (bwpdiy_root() / "assets" / "animations" / "defeat_white.png").exists()


def test_cardbacks_use_same_body_size_despite_decorative_alpha(qapp):
    from client.gui.ui_assets import cardback_pixmap

    for name in named_cardbacks():
        assert cardback_pixmap("own", name=name).size().toTuple() == (276, 512)


def test_empty_deck_pixmap_crops_sidebar_and_uses_cardback_orientation(qapp):
    from PySide6.QtCore import QRect, Qt
    from PySide6.QtGui import QTransform
    from client.gui import ui_assets

    for light in (True, False):
        name = "light" if light else "dark"
        source = QPixmap(str(bwpdiy_root() / "assets" / "cardbacks" / f"empty_deck_{name}.png"))
        cropped = source.copy(QRect(120, 0, 268, 512))  # 左侧 8px 纯黑条也须去掉
        assert ui_assets.empty_deck_pixmap(light).toImage() == cropped.toImage()
        expected = cropped.transformed(QTransform().rotate(-90), Qt.SmoothTransformation)
        assert ui_assets.empty_deck_pixmap(light, landscape=True).toImage() == expected.toImage()


def test_end_turn_background_is_optional_and_persistent(qapp, tmp_path, monkeypatch):
    from client.gui import ui_assets

    path = tmp_path / "gui.json"
    monkeypatch.setattr(ui_assets, "gui_settings_path", lambda: path)
    names = unnamed_misc_images()
    assert len(names) > 5 and "immune" not in names
    default = end_turn_button_pixmap(208)
    save_gui_settings({"end_turn_background": names[0]}, path)
    assert load_gui_settings(path)["end_turn_background"] == names[0]
    custom = end_turn_button_pixmap(208)
    assert default.width() == default.height() == 125
    assert custom.width() == custom.height() == 208
    assert custom.cacheKey() != default.cacheKey()
    save_gui_settings({"end_turn_background": ""}, path)
    assert load_gui_settings(path)["end_turn_background"] == ""
    assert end_turn_button_pixmap(208).toImage() == default.toImage()
    opponent_default = end_turn_button_pixmap(208, opponent=True)
    save_gui_settings({"end_turn_variant": "blue", "opponent_turn_variant": "silver"}, path)
    assert end_turn_button_pixmap(208).toImage() != default.toImage()
    assert end_turn_button_pixmap(208, opponent=True).toImage() != opponent_default.toImage()


@pytest.mark.parametrize("with_background", [False, True])
def test_end_turn_word_art_is_60_percent_of_button(
        qapp, tmp_path, monkeypatch, with_background):
    from PySide6.QtCore import QRect, Qt
    from client.gui import ui_assets

    path = tmp_path / "gui.json"
    monkeypatch.setattr(ui_assets, "gui_settings_path", lambda: path)
    if with_background:
        save_gui_settings({"end_turn_background": "aabbccdd"}, path)

    def fake_pixmap(relative, *, root=None):
        del root
        if relative.endswith("aabbccdd.png"):
            pixmap = QPixmap(200, 200)
            pixmap.fill(Qt.transparent)
        else:
            pixmap = QPixmap(100, 40)
            pixmap.fill(0xFFFFFFFF)
        return pixmap

    monkeypatch.setattr(ui_assets, "ui_pixmap", fake_pixmap)
    image = end_turn_button_pixmap(200).toImage()
    bounds = QRect()
    for y in range(image.height()):
        for x in range(image.width()):
            if image.pixelColor(x, y).alpha():
                bounds = bounds.united(QRect(x, y, 1, 1))
    assert (bounds.width(), bounds.height()) == (120, 48)


def test_turn_word_art_follows_theme(qapp):
    light = turn_pixmap(True, "light")
    dark = turn_pixmap(True, "dark")
    opponent = turn_pixmap(False, "light")
    assert not light.isNull() and not dark.isNull() and not opponent.isNull()
    assert light.cacheKey() != dark.cacheKey() != opponent.cacheKey()
    expected = QPixmap(str(bwpdiy_root() / "assets" / "animations" / "your_turn_dark.png"))
    assert light.toImage() == expected.toImage()


@pytest.mark.parametrize("status", ["shown", "nightmare", "multi_status"])
def test_card_status_badges_render(qapp, tmp_path, status):
    from client.gui.cardart import card_pixmap
    from db.loader import CardDatabase

    db = CardDatabase.load()
    image = card_pixmap(db.cards[10040603], db, cache_dir=tmp_path,
                        status=status, height=156, image_only=True)
    assert image is not None and not image.isNull()


def test_engine_emits_structured_defeat_and_luck_events(db, make_game):
    game = make_game()
    shiki = game.state.players[0].shikigami[0]
    shiki.health = 0
    game.check_defeated(Ref(player=0, shikigami=0))
    defeat = next(entry for entry in game.state.timeline
                  if entry.get("k") == "v" and entry.get("v") == "defeated")
    assert (defeat["p"], defeat["s"]) == (0, 0)
    assert defeat["r"]["defeated"] is True
    assert defeat["r"]["revive_countdown"] == 3

    db.cards[10010151] = F.card(
        10010151, token=True,
        steps=[F.Step(op="luck_roll", x=4, then=[])])
    game = make_game()
    game.state.players[0].orb = 9
    play(game, 0, 10010151)
    luck_events = [entry for entry in game.state.timeline
                   if entry.get("k") == "v" and entry.get("v", "").startswith("luck_")]
    assert [entry["v"] for entry in luck_events] == ["luck_dice", "luck_result"]
    dice, result = luck_events
    assert dice["p"] == 0 and 1 <= dice["dice"] <= 6
    assert result["dice"] == dice["dice"]
    assert result["success"] is (result["dice"] >= 4)


def test_engine_emits_actual_heal_visuals_only(db, make_game):
    game = make_game()
    player = game.state.players[0]
    player.health = 20
    player.shikigami[0].health = 1
    game.heal(Ref(player=0), 5)
    game.heal(Ref(player=0, shikigami=0), 9)
    game.heal(Ref(player=1), 2)  # 满血：实际恢复 0，不播放数值动画
    heals = [entry for entry in game.state.timeline
             if entry.get("k") == "v" and entry.get("v") == "heal"]
    assert [(entry["p"], entry["s"], entry["amount"]) for entry in heals] == [
        (0, None, 5), (0, 0, 3),
    ]


def test_engine_emits_immune_and_upgrade_visuals(db, make_game):
    game = make_game()
    pa, _pb = F.battle_setup(game)
    source = Ref(player=1, shikigami=0)
    pa.shikigami[0].immunities.append({"kind": "effect", "from": "enemy"})
    game.deal_to_shikigami(Ref(player=0, shikigami=0), 3, source)
    pa.immunities.append({"kind": "all", "turn": game.state.turn})
    game.deal_to_player(0, 4, source)
    immunes = [entry for entry in game.state.timeline
               if entry.get("k") == "v" and entry.get("v") == "immune"]
    assert [(entry["p"], entry["s"]) for entry in immunes] == [(0, 0), (0, None)]
    assert pa.shikigami[0].health == 4 and pa.health == 30

    game.state.phase = "upgrade"
    pa.upgrades = 1
    index = game.legal_upgrade_indices(0)[0]
    game.apply({"op": "upgrade", "index": index})
    upgrade = next(entry for entry in reversed(game.state.timeline)
                   if entry.get("k") == "v" and entry.get("v") == "upgrade")
    assert (upgrade["p"], upgrade["s"]) == (0, index)


def test_engine_emits_damage_visuals_for_shikigami_and_player(db, make_game):
    game = make_game()
    pa, _pb = F.battle_setup(game)
    source = Ref(player=1, shikigami=0)
    game.deal_to_shikigami(Ref(player=0, shikigami=0), 3, source)
    game.deal_to_player(0, 4, source)
    pa.shikigami[0].immunities.append({"kind": "effect", "from": "enemy"})
    game.deal_to_shikigami(Ref(player=0, shikigami=0), 9, source)
    damages = [entry for entry in game.state.timeline
               if entry.get("k") == "v" and entry.get("v") == "damage"]
    assert [(entry["p"], entry["s"], entry["amount"]) for entry in damages] == [
        (0, 0, 3), (0, None, 4),
    ]


def test_hand_visual_events_cover_draw_generate_return_and_burst(db, make_game):
    """入手事件携带卡面/公开性；爆牌以 burst 标记进入渐隐动画。"""
    from core.model import CardInstance

    game = make_game()
    player = game.state.players[0]
    game.state.timeline.clear()
    drawn = player.deck[0]
    game.draw_cards(0, 1)
    generated = CardInstance(uid=game.state.next_uid, id=drawn.id)
    game.state.next_uid += 1
    game.move_card(player, generated, "hand", reason="generate")
    returned = player.hand[0]
    game.move_card(player, returned, "graveyard")
    game.move_card(player, returned, "hand")

    events = [entry for entry in game.state.timeline
              if entry.get("k") == "v" and entry.get("v") == "hand"]
    assert [(entry["u"], entry["from"], entry["reason"]) for entry in events] == [
        (drawn.uid, "deck", "draw"),
        (generated.uid, None, "generate"),
        (returned.uid, "graveyard", None),
    ]
    assert all(entry["c"] == expected and not entry["pub"] and not entry["burst"]
               for entry, expected in zip(events, (drawn.id, generated.id, returned.id)))

    while len(player.hand) < 12:
        game.move_card(player, player.deck[0], "hand", reason="generate")
    burst = player.deck[0]
    game.draw_cards(0, 1)
    assert burst in player.zones["graveyard"]
    burst_event = next(entry for entry in game.state.timeline
                       if entry.get("v") == "hand" and entry.get("u") == burst.uid)
    assert burst_event["burst"] is True


def test_generate_public_metadata_and_online_sanitization(db, make_game):
    """明确 id 的生成默认公开，随机池默认非公开；联机仅隐藏非公开卡面 id。"""
    from core.model import ExecContext, Ref
    from db.schema import EffectBlock, Step
    from server.room import _visible_entries

    game = make_game()
    public_id = game.state.players[1].hand[0].id
    game._resolve_block(EffectBlock(steps=[
        Step(op="generate", card_id=public_id)]), ExecContext(controller=1))
    public = next(entry for entry in reversed(game.state.timeline)
                  if entry.get("v") == "hand")
    game._resolve_block(EffectBlock(steps=[
        Step(op="generate", shikigami="self")]),
        ExecContext(controller=1, source=Ref(player=1, shikigami=0)))
    private = next(entry for entry in reversed(game.state.timeline)
                   if entry.get("v") == "hand")

    assert public["pub"] and public["c"] == public_id
    assert not private["pub"]
    assert _visible_entries([public], 0)[0]["c"] == public_id
    assert "c" not in _visible_entries([private], 0)[0]
    assert _visible_entries([private], 1)[0]["c"] == private["c"]


def test_deck_visual_events_distinguish_source_privacy(db, make_game):
    from server.room import _visible_entries

    game = make_game()
    player = game.state.players[0]
    private = player.hand[0]
    game.move_card(player, private, "deck")
    private_event = game.state.timeline[-1]
    public = player.hand[0]
    game.move_card(player, public, "graveyard")
    game.move_card(player, public, "deck")
    public_event = game.state.timeline[-1]
    generated_id = player.hand[0].id
    from core.model import ExecContext
    from db.schema import EffectBlock, Step
    game._resolve_block(EffectBlock(steps=[
        Step(op="generate", card_id=generated_id, zone="deck")]), ExecContext(controller=0))
    generated_event = next(entry for entry in reversed(game.state.timeline)
                           if entry.get("v") == "deck")

    assert not private_event["pub"]
    assert public_event["pub"] and generated_event["pub"]
    assert "c" not in _visible_entries([private_event], 1)[0]
    assert _visible_entries([public_event], 1)[0]["c"] == public.id
    assert _visible_entries([generated_event], 1)[0]["c"] == generated_id


def test_online_private_card_move_sanitizes_invocation_snapshot(db, make_game):
    """非公开敌方入手/置库同时脱敏卡面 id 与灵咒快照，己方及公开正面保留。"""
    from db.schema import InvocationDef
    from server.room import _visible_entries

    game = make_game()
    game.db.invocations["缘结"] = InvocationDef(name="缘结", draw_trigger=F.block())
    player = game.state.players[0]
    card = player.hand[0]
    game.attach_invocation("缘结", player=0, card=card)
    game.move_card(player, card, "deck")
    deck_event = game.state.timeline[-1]
    game.move_card(player, card, "hand", reason="search")
    hand_event = game.state.timeline[-1]

    for event in (deck_event, hand_event):
        assert event["inv"] == ["缘结"]
        opponent = _visible_entries([event], 1)[0]
        assert "c" not in opponent and "inv" not in opponent
        assert _visible_entries([event], 0)[0]["inv"] == ["缘结"]
        public = dict(event, pub=True)
        assert _visible_entries([public], 1)[0]["inv"] == ["缘结"]


def test_combat_movement_and_card_animation_precede_effects(db, make_game):
    game = make_game()
    pa, pb = F.battle_setup(game)
    pb.combat_index = 0
    pa.shikigami[0].health = 1
    pb.shikigami[0].base_power = 10
    pa.shikigami[0].base_power = 1
    game.apply({"op": "assault", "index": 0})
    kinds = [entry["v"] for entry in game.state.timeline if entry.get("k") == "v"]
    assault_index = kinds.index("assault")
    assert kinds[assault_index:assault_index + 2] == ["assault", "move"]
    assert kinds[-2:] == ["defeated", "move"]
    assert any(entry.get("k") == "l" and "出击" in entry.get("m", "")
               for entry in game.state.timeline)

    cid = 10010153
    db.cards[cid] = F.card(cid, token=True,
                           steps=[F.dmg(1, F.T(kind="all", pool="enemy_player"))])
    game = make_game()
    F.battle_setup(game)
    game.apply({"op": "play_card", "uid": F.give(game, 0, cid).uid})
    animation_index = next(index for index, entry in enumerate(game.state.timeline)
                           if entry.get("k") == "a")
    damage_index = next(index for index, entry in enumerate(game.state.timeline)
                        if entry.get("k") == "v" and entry.get("v") == "damage")
    assert animation_index < damage_index


def test_remote_cardback_override_rejects_unknown_names_and_paths(
        qapp, tmp_path, monkeypatch):
    from client.gui import ui_assets

    path = tmp_path / "gui.json"
    monkeypatch.setattr(ui_assets, "gui_settings_path", lambda: path)
    remote = next(name for name in named_cardbacks() if name != ui_assets.DEFAULT_CARDBACK)
    save_gui_settings({"enemy_cardback": remote}, path)
    default = ui_assets.cardback_pixmap("enemy", name=ui_assets.DEFAULT_CARDBACK)
    selected = ui_assets.cardback_pixmap("enemy", name=remote)
    assert selected.cacheKey() != default.cacheKey()
    for invalid in ("未知卡背", "../gui", "/tmp/secret", "cardbacks/月明风清"):
        assert ui_assets.cardback_pixmap("enemy", name=invalid).toImage() == default.toImage()
