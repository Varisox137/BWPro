"""Room：一间对局房间 = 一个 authoritative Game + 两名玩家连接 + 计时器。

- 座位（seat）固定：创建者 0、加入者 1；seat→players 下标映射在开局时按随机先手确定。
- 计时器权威在服务端：并行调度全阶段共用 mulligan_timeout 秒（自调度阶段开始计，
  一方 ready/超时不重置另一方倒计时），每回合 turn_timeout 秒
  （含升级阶段）。游戏逻辑在事件循环内同步执行，计时器回调只能排在当前 apply
  返回后运行——天然满足"回合超时等结算完后立即结束回合"。
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import random
import secrets
import string
import time

from core.engine import Game, IllegalAction
from core.model import GameConfig
from core.setup import new_game
from client.presentation import (
    card_status_badge, card_status_entries, deck_invocation_counts, hand_cards_info,
)
from db import deckcode
from db.deck import standard_rules_for
from server import protocol

logger = logging.getLogger("bwpro.room")

ROOM_ID_ALPHABET = string.ascii_uppercase.replace("I", "").replace("O", "") + "23456789"
_TRACE_MESSAGE_CHARS = 4096
_RECONNECT_FAILURE_WINDOW = 60.0
_RECONNECT_FAILURE_LIMIT = 5


def new_room_id(rng: random.Random, length: int = 6) -> str:
    return "".join(rng.choices(ROOM_ID_ALPHABET, k=length))


def _room_game_seed(host, guest, seconds: int) -> int:
    """以房间静态信息和服务器秒级时间生成可跨进程复现的 32 位 seed。"""
    material = "\0".join((
        str(seconds),
        hashlib.sha256(host.name.encode("utf-8")).hexdigest(), host.deck_code,
        hashlib.sha256(guest.name.encode("utf-8")).hexdigest(), guest.deck_code,
    ))
    return int.from_bytes(hashlib.sha256(material.encode("utf-8")).digest()[:4], "big")


# 占位卡：牌库完全匿名；对手暗手牌另保留非秘密的稳定 uid/hand_seq。
_HIDDEN_CARD = {"uid": 0, "id": 0, "mods": {}, "hand_seq": 0}


def sanitize_state(payload: dict, viewer: int) -> dict:
    """按视角脱敏完整状态：对手的手牌与牌库抹除卡牌内容（张数公开、内容保密），
    暗手牌保留稳定 uid/hand_seq 供客户端区分图元与排序，牌库完全匿名。
    对手式神标记 secret 的延迟能力（会）抹除选择目标，防止修改客户端窥探。
    对手的剩余调度次数一并抹除（调度阶段信息隐藏；mulligan_done 状态保留）。
    墓地/计数器等在本游戏中为公开信息，保留。
    例外（"已展示"机制）：对手手牌中 mods.revealed 的卡保留真实内容——
    牌面本就对该玩家公开，不再抹除。"""
    import copy

    payload = copy.deepcopy(payload)
    opponent = payload["players"][1 - viewer]
    zones = opponent.get("zones", {})
    for zone in ("hand", "deck"):
        if zone not in zones:
            continue
        if zone == "hand":
            zones[zone] = [c if (c.get("mods") or {}).get("revealed") else {
                **_HIDDEN_CARD, "uid": c.get("uid", 0),
                "hand_seq": c.get("hand_seq", 0),
            } for c in zones[zone]]
        else:
            zones[zone] = [dict(_HIDDEN_CARD) for _ in zones[zone]]
    opponent["mulligans_left"] = 0  # 调度次数对对手隐藏
    opponent.setdefault("ext", {})["quest_clues_seen"] = []
    for s in opponent.get("shikigami", []):
        for entry in s.get("delayed", []):
            if entry.get("secret"):
                entry["chosen"] = None
    for entry in opponent.get("delayed", []):  # 牌手级延迟能力（bind="player"）同口径
        if entry.get("secret"):
            entry["chosen"] = None
    pending = payload.get("pending_choice")
    if pending is not None and pending.get("player") != viewer:
        # 结算中交互选择（青灯夜谈）：可检视牌内容仅选择方可见，其余视角以占位 uid 抹除
        pending["options"] = [0] * len(pending.get("options", []))
        pending.pop("previews", None)
    # 非公开日志/明细（改进②）：state 负载内嵌的完整 log/settle_log/timeline 按
    # 可见性对齐过滤（"o" 键/log_vis/settle_vis，见 Game._log/_settle），vis 列表
    # 本身不下发（否则泄露各行归属）。调度详细/通用行也由引擎按所属方分别标记。
    log_vis = payload.pop("log_vis", [])
    settle_vis = payload.pop("settle_vis", [])
    payload["log"] = [l for l, v in zip(payload.get("log", []), log_vis)
                      if v is None or v == viewer]
    payload["settle_log"] = [l for l, v in zip(payload.get("settle_log", []), settle_vis)
                             if v is None or v == viewer]
    payload["timeline"] = _visible_entries(payload.get("timeline", []), viewer)
    return payload


def _online_deck_info(game: Game, viewer: int, target: int) -> list[dict]:
    """已知卡仅下发身份与脱敏状态文本；原始实例修饰/灵咒明细留在服务端。"""
    return [
        {**group, "card": {
            "uid": group["card"].get("uid"), "id": group["card"].get("id"),
            "status_entries": card_status_entries(group["card"], game.db),
        }} if group["kind"] == "card" else group
        for group in game.deck_info(viewer, target)
    ]


def _online_pending_status(game: Game, viewer: int, payload: dict) -> dict:
    """占卜作答方只额外获得 BWPDIY 状态标代码，不下发原始卡牌修饰。"""
    pending = game.state.pending_choice
    visible = payload.get("pending_choice")
    if (pending is None or visible is None or pending.get("kind") != "divine"
            or pending.get("player") != viewer):
        return payload
    cards = {card.uid: card for card in game.state.players[pending["target_player"]].deck}
    for preview in visible.get("previews", []):
        card = cards.get(preview.get("uid"))
        if card is not None:
            preview["status"] = card_status_badge(card_status_entries(card, game.db))
    return payload


def sanitize_trace(entry, viewer):
    owner = entry.get("owner")
    if owner is not None and owner != viewer:
        return None
    if owner is None:
        entry = dict(entry)
        entry["message"] = entry.get("summary", entry["kind"])
    return entry


def _visible_entries(entries: list[dict], viewer: int) -> list[dict]:
    """非公开信息过滤：owner 行仅所属方可见；敌方非公开移动不携带卡面与灵咒快照。"""
    visible = []
    for entry in entries:
        if entry.get("o") is not None and entry.get("o") != viewer:
            continue
        if (entry.get("v") in ("hand", "deck") and entry.get("p") != viewer
                and not entry.get("pub")):
            entry = dict(entry)
            entry.pop("c", None)
            entry.pop("inv", None)
        visible.append(entry)
    return visible


def _visible_lines(lines: list[str], vis: list[int | None], viewer: int) -> list[str]:
    """log/settle_log 通道的同款过滤：vis 与 lines 逐条对齐（None=双方可见）。"""
    return [l for l, o in zip(lines, vis) if o is None or o == viewer]


class Connection:
    """一名玩家的连接槽位（seat 固定，断线只换 ws 不换槽）。"""

    def __init__(self, seat: int, name: str, token: str | None = None,
                 cardback: str | None = None) -> None:
        self.seat = seat
        self.name = name
        self.token = token or secrets.token_hex(4)
        self.cardback = cardback
        self.client_ip: str | None = None  # 入座时客户端自报公网 IP
        self.machine_id: str | None = None  # 入座时客户端机器码（自动重连辅助凭证）
        self.ws = None  # 当前 WebSocket；断线时为 None

    @property
    def connected(self) -> bool:
        return self.ws is not None

    async def send(self, msg: dict) -> None:
        ws = self.ws
        if ws is not None:
            try:
                await ws.send_text(json.dumps(msg, ensure_ascii=False))
            except Exception:
                if self.ws is ws:
                    self.ws = None  # 发送失败视为断线


class Room:
    def __init__(self, room_id: str, db, *, debug: bool = False,
                 turn_timeout: float = 120.0, mulligan_timeout: float = 30.0,
                 ready_timeout: float = 15.0, starting_timeout: float = 3.0,
                 env_date: int | None = None, mode: str = "standard",
                 diy: bool = False, official_db=None, rules_mode: str = "standard",
                 rng: random.Random | None = None) -> None:
        self.id = room_id
        self.db = db
        self.diy = diy
        self.official_db = official_db or db
        self._trusted_db = db
        self.mode = mode  # standard=固定最新数据 / free=可选历史数据环境
        self.rules_mode = rules_mode
        self.deck_rules = standard_rules_for(env_date) if rules_mode == "standard" else None
        self.env_date = env_date  # 数据环境（平衡性版本日期；None = 最新数据）
        self.env_db = db.at_date(env_date)  # 环境下解析后的数据库（构筑校验/开局/渲染用）
        self.diy_packages: dict[int, dict] = {}
        self._diy_manifests: dict[int, dict[int, str]] = {}
        self._diy_required: dict[int, str] = {}
        self._diy_delivered: set[tuple[int, int]] = set()
        self._diy_upload_requests: set[tuple[int, int]] = set()
        self._diy_done: set[int] = set()
        self._diy_db_ready = False
        self._diy_completed = False
        self.debug = debug
        self.turn_timeout = turn_timeout
        self.mulligan_timeout = mulligan_timeout
        self.ready_timeout = ready_timeout  # 一方准备后，另一方自动准备的时长
        self.starting_timeout = starting_timeout  # 双方准备后到正式开局的倒计时
        self.rng = rng or random.Random()
        self.conns: list[Connection | None] = [None, None]
        self.ready_seats: set[int] = set()  # 准备阶段已确认准备的座位
        self._lobby_timer: asyncio.Task | None = None
        self._lobby_deadline: float | None = None
        # lobby：idle → countdown → starting；DIY 房在双方准备后先进入
        # diy_syncing，完成才进入 starting，失败为 diy_failed 并由客户端退房。
        self._lobby_phase = "idle"
        self.game: Game | None = None
        self.game_seed: int | None = None
        self.game_seed_override: int | None = None
        self.seat_to_player = [0, 1]
        self._timer: asyncio.Task | None = None
        self._timer_key: tuple | None = None  # ("mulligan",)（并行共用）/ ("turn", 总回合数)
        self._timer_deadline: float | None = None  # 当前计时器的 unix 截止时刻（随 state 下发）
        self._sent_log = 0
        self._sent_settle = 0
        self._sent_timeline = 0
        self._trace_pending = []
        self._over_sent = False
        self._reconnect_failures: list[float] = []
        # 最近人员变动时刻（join/reconnect/lobby_leave 刷新；纯断线 disconnect
        # 不算人员变动、不刷新）——看门狗据此解散长期无变动的未开局房间
        self.last_activity = time.time()

    # ---------- 加入 / 重连 / 断线 ----------

    @property
    def full(self) -> bool:
        return all(c is not None for c in self.conns)

    def seat_of_token(self, token: str) -> int | None:
        for c in self.conns:
            if c is not None and c.token == token:
                return c.seat
        return None

    def reconnect_throttled(self) -> bool:
        now = time.monotonic()
        self._reconnect_failures = [
            stamp for stamp in self._reconnect_failures
            if now - stamp < _RECONNECT_FAILURE_WINDOW
        ]
        return len(self._reconnect_failures) >= _RECONNECT_FAILURE_LIMIT

    def record_reconnect_failure(self) -> None:
        self.reconnect_throttled()
        self._reconnect_failures.append(time.monotonic())

    def _parse_deck(self, deck_code: str | None) -> tuple[list[int], list[int]]:
        """解析卡组码（必须提供，无默认卡组；按房间环境 env_db 校验）；非法抛 ValueError。"""
        if not deck_code:
            raise ValueError("必须提供卡组码（无默认卡组）")
        try:
            if self.diy:
                decoded = deckcode.decode_deck(deck_code)
                return ([sid for sid, _ in decoded],
                        [cid for _, cards in decoded for cid in cards])
            return deckcode.deck_from_code(self.env_db, deck_code, rules=self.deck_rules)
        except ValueError as e:
            if self.env_date is not None and not self.diy:
                raise ValueError(
                    f"卡组在当前环境（{self.env_date}）不可用：{e}") from e
            raise

    async def join(self, seat: int, name: str, ws, deck_code: str | None,
                   cardback: str | None = None) -> Connection:
        """新玩家入座。卡组码非法时抛 ValueError（房间保留，可重新入座）。"""
        if self.game is not None:
            raise ValueError("对局已开始，不能加入")
        if self.conns[seat] is not None:
            raise ValueError("该座位已被占用")
        ids, cards = self._parse_deck(deck_code)  # DIY 在同步后按房间库复核
        conn = Connection(seat, name, cardback=cardback)
        conn.ws = ws
        conn.deck = (ids, cards)
        conn.deck_code = deck_code
        self.conns[seat] = conn
        self.last_activity = time.time()  # 人员变动：刷新看门狗计时
        return conn

    async def reconnect(self, token: str, ws, client_ip: str | None = None,
                        machine_id: str | None = None) -> Connection | None:
        seat = self.seat_of_token(token)
        if seat is None:
            return None
        conn = self.conns[seat]
        if client_ip is not None and conn.client_ip != client_ip:
            return None
        if machine_id is not None and conn.machine_id != machine_id:
            return None
        old_ws = conn.ws
        conn.ws = ws
        if old_ws is not None and old_ws is not ws:
            try:
                await old_ws.close(code=1000)
            except Exception:
                pass
        self.last_activity = time.time()  # 重连回房也算人员变动
        if self.game is None and self.full and self._lobby_phase == "idle" and self.ready_seats:
            # 断线暂停的准备/开始倒计时在座位恢复后续接：双方已准备直接重进开始倒计时，
            # 单方已准备则给另一方重新计算自动准备时限。
            if len(self.ready_seats) == 2:
                await self._enter_starting()
            else:
                self._start_lobby_timer("countdown", self.ready_timeout)
        return conn

    def disconnect(self, conn: Connection) -> None:
        if conn.ws is not None:
            conn.ws = None  # 仅标记断线；对局计时继续，准备倒计时暂停
            if self.game is None and self._lobby_phase in ("countdown", "starting"):
                self._cancel_lobby_timer()
                self.ready_seats.discard(conn.seat)
            # 纯断线不算人员变动：不刷新 last_activity（看门狗口径）

    @property
    def abandoned(self) -> bool:
        """可回收：两名玩家都曾入座且均已断线。"""
        return self.full and not any(c.connected for c in self.conns)

    # ---------- 开局前：准备阶段 ----------

    def _log(self, msg: str) -> None:
        print(f"[房间 {self.id}] {msg}", flush=True)

    def _trace_sink(self, entry: dict) -> None:
        entry = dict(entry)
        entry["message"] = str(entry["message"])[:_TRACE_MESSAGE_CHARS]
        logging.getLogger("bwpro.battle").info(
            "房间 %s %s seq=%s owner=%s：%s", self.id, entry["kind"],
            entry.get("seq"), entry.get("owner"), entry["message"])
        self._trace_pending.append(entry)

    def _log_rejection(self, seat: int | None, cmd: dict, reason: str) -> None:
        op = str(cmd.get("op", ""))[:64]
        reason = str(reason)[:64]
        logger.info("房间 %s 座位=%s 指令=%s 被拒绝：%s",
                    self.id, seat, op, reason)

    def lobby_msg(self) -> dict:
        """当前 lobby 状态消息（广播与重连补发共用）：IDLE/STARTING 不带 deadline。"""
        ready = [self.conns[s].name for s in sorted(self.ready_seats) if self.conns[s]]
        deadline = self._lobby_deadline if self._lobby_phase == "countdown" else None
        return protocol.lobby(ready, deadline, env_date=self.env_date, mode=self.mode,
                              diy=self.diy, rules_mode=self.rules_mode)

    async def set_env(self, seat: int, date: int | None) -> None:
        """更改对局环境（平衡性版本日期，None = 最新）：仅房主（seat 0）在双方
        均未准备时可用；更改后重新校验双方已入座卡组，任一不可用则拒绝。"""
        if self.game is not None or not self.full:
            return
        if self.mode == "standard":
            await self.conns[seat].send(
                protocol.error("标准模式使用最新平衡性环境，不可更改"))
            return
        if seat != 0:
            await self.conns[seat].send(protocol.error("只有房主可以更改对局环境"))
            return
        if self.ready_seats:
            await self.conns[seat].send(
                protocol.error("双方均未准备时才能更改环境（请先取消准备）"))
            return
        new_db = self.db.at_date(date)
        new_rules = standard_rules_for(date) if self.rules_mode == "standard" else None
        if not self.diy:  # DIY 未知 id 待同步形成房间库后统一校验
            for c in self.conns:
                try:
                    c.deck = deckcode.deck_from_code(new_db, c.deck_code, rules=new_rules)
                except ValueError as error:
                    await self.conns[seat].send(protocol.error(
                        f"{c.name} 的卡组在环境（{date}）下不可用：{error}"))
                    return
        self.env_date = date
        self.deck_rules = new_rules
        self.env_db = new_db
        self._log(f"对局环境已更改为 {date or '最新'}")
        await self._broadcast(protocol.notice(
            f"对局环境已更改为 {date or '最新'}"))
        await self._broadcast(self.lobby_msg())

    async def on_seat_filled(self) -> None:
        """双方都位后进入准备阶段（不计时）：广播 lobby 状态，等待玩家准备。"""
        if self.game is not None or not self.full:
            return
        await self._broadcast(self.lobby_msg())
        self._log(f"双方都位（{self.conns[0].name} / {self.conns[1].name}），等待准备")

    async def _run_lobby_timer(self, phase: str, seconds: float) -> None:
        try:
            await asyncio.sleep(seconds)
        except asyncio.CancelledError:
            return
        if self.game is not None or not self.full or self._lobby_phase != phase:
            return
        if phase == "countdown":
            # 未准备方超时 → 自动准备 → 进入开始倒计时（不直接开局）
            for seat in (0, 1):
                if seat not in self.ready_seats:
                    self.ready_seats.add(seat)
                    name = self.conns[seat].name
                    self._log(f"{name} 准备超时，自动准备")
                    await self._broadcast(protocol.notice(f"{name} 准备超时，自动准备"))
            await self._enter_starting()
        else:  # starting 倒计时结束，正式开局
            await self.start_game()

    def _start_lobby_timer(self, phase: str, seconds: float) -> None:
        self._cancel_lobby_timer()
        self._lobby_phase = phase
        self._lobby_deadline = time.time() + seconds
        self._lobby_timer = asyncio.ensure_future(self._run_lobby_timer(phase, seconds))

    def _cancel_lobby_timer(self) -> None:
        if self._lobby_timer is not None:
            self._lobby_timer.cancel()
            self._lobby_timer = None
        self._lobby_deadline = None
        self._lobby_phase = "idle"

    async def _enter_starting(self) -> None:
        """双方均已准备：DIY 先同步，其余房间直接进入开始倒计时。"""
        if self.diy and not self._diy_completed:
            await self._begin_diy_sync()
            return
        self._start_lobby_timer("starting", self.starting_timeout)
        self._log(f"双方已准备，{self.starting_timeout:.0f}s 后开局")
        await self._broadcast(protocol.starting(self._lobby_deadline))

    async def lobby_ready(self, seat: int) -> None:
        """准备/取消准备切换：
        - 未准备 → 准备：另一方也未准备则对其启动自动准备计时；双方均准备则进入开始倒计时。
        - 已准备 → 取消准备：回到双方未准备的无计时状态（开始倒计时中不可取消）。"""
        if self.game is not None or not self.full:
            return
        name = self.conns[seat].name
        if seat in self.ready_seats:
            if self._lobby_phase == "starting":
                await self.conns[seat].send(protocol.error("对局即将开始，不能取消准备"))
                return
            if self._lobby_phase in ("diy_syncing", "diy_failed"):
                await self.conns[seat].send(protocol.error("当前阶段不能取消准备"))
                return
            self.ready_seats.discard(seat)
            self._cancel_lobby_timer()
            self._log(f"{name} 取消准备")
            await self._broadcast(protocol.notice(f"{name} 取消准备"))
            await self._broadcast(self.lobby_msg())
            return
        self.ready_seats.add(seat)
        self._log(f"{name} 已准备（{len(self.ready_seats)}/2）")
        await self._broadcast(protocol.notice(
            f"{name} 已准备（{len(self.ready_seats)}/2）"))
        if len(self.ready_seats) == 2:
            await self._enter_starting()
        else:
            other = self.conns[1 - seat].name
            self._start_lobby_timer("countdown", self.ready_timeout)
            await self._broadcast(protocol.notice(
                f"{other} 请在 {self.ready_timeout:.0f}s 内准备，超时将自动准备"))
            await self._broadcast(self.lobby_msg())

    async def lobby_leave(self, seat: int) -> bool:
        """准备阶段主动离开或断线（任意 lobby 阶段均可，含开始倒计时）：
        清出座位并通知对手，房间回到等人状态。
        对局已开始则不允许（断线走断线重连通道）。"""
        if self.game is not None:
            return False
        conn = self.conns[seat]
        if conn is None:
            return False
        self.conns[seat] = None
        self.ready_seats.discard(seat)
        self._cancel_lobby_timer()
        if self.diy:
            self._reset_diy_sync()
        self.last_activity = time.time()  # 人员变动：刷新看门狗计时
        self._log(f"{conn.name} 离开房间")
        peer = self.conns[1 - seat]
        if peer is not None:
            await peer.send(protocol.peer_left(conn.name))
        return True

    async def dissolve(self) -> None:
        """看门狗解散未开局房间：向所有连接发送 dissolved 通知后关闭连接。
        仅对未开局房间调用（由 RoomManager.dissolve_idle 保证口径）。"""
        self._cancel_lobby_timer()
        self._log("长时间无人员变动，房间自动解散")
        for c in self.conns:
            if c is not None:
                await c.send(protocol.dissolved("房间长时间无人加入或离开，已自动解散"))
        for c in self.conns:
            if c is not None and c.ws is not None:
                try:
                    await c.ws.close(code=1000)
                except Exception:
                    pass
                c.ws = None

    # ---------- DIY 房间同步 ----------

    def release_diy_snapshots(self) -> None:
        self.diy_packages.clear()
        self._diy_manifests.clear()
        self._diy_required.clear()
        self._diy_delivered.clear()
        self._diy_upload_requests.clear()
        self._diy_done.clear()
        self._diy_db_ready = False
        self._diy_completed = False

    def _reset_diy_sync(self) -> None:
        self.release_diy_snapshots()
        self.db = self._trusted_db
        self.env_db = self.db.at_date(self.env_date)

    async def _begin_diy_sync(self) -> None:
        self._cancel_lobby_timer()
        self._reset_diy_sync()
        self._lobby_phase = "diy_syncing"
        self._log("双方已准备，开始 DIY 内容同步")
        await self._broadcast(protocol.diy_sync_request())

    async def resume_diy_sync(self, conn: Connection) -> None:
        if self._lobby_phase != "diy_syncing":
            return
        self._diy_manifests.pop(conn.seat, None)
        self._diy_done.discard(conn.seat)
        self._diy_delivered = {item for item in self._diy_delivered
                               if item[0] != conn.seat}
        self._diy_upload_requests = {item for item in self._diy_upload_requests
                                     if item[0] != conn.seat}
        await conn.send(protocol.diy_sync_request())

    async def resync_diy(self, conn: Connection) -> None:
        if not self.diy:
            return
        for pack_id in sorted(self.diy_packages):
            await conn.send(protocol.diy_package(self.diy_packages[pack_id]))

    async def _fail_diy_sync(self, reason: str) -> None:
        if self._lobby_phase != "diy_syncing":
            return
        reason = str(reason)[:2000]
        self._lobby_phase = "diy_failed"
        self._log(f"DIY 同步失败：{reason}")
        self.diy_packages.clear()
        self._diy_db_ready = False
        await self._broadcast(protocol.diy_sync_failed(reason))

    async def handle_diy_manifest(self, seat: int, entries) -> None:
        if not self.diy or self._lobby_phase != "diy_syncing":
            await self.conns[seat].send(protocol.error("当前不在 DIY 同步阶段"))
            return
        from diy.sync import validate_manifest
        try:
            reported = validate_manifest(entries)
        except ValueError as error:
            await self._fail_diy_sync(str(error))
            return
        previous = self._diy_manifests.get(seat)
        if previous == reported:
            return
        if previous is not None:
            await self._fail_diy_sync("同一同步阶段的 DIY 包清单发生变化")
            return
        self._diy_manifests[seat] = reported
        if len(self._diy_manifests) == 2:
            await self._plan_diy_sync()

    async def _plan_diy_sync(self) -> None:
        from diy.sync import read_package, validate_package
        required = {}
        for reported in self._diy_manifests.values():
            for pack_id, digest in reported.items():
                previous = required.get(pack_id)
                if previous is not None and previous != digest:
                    await self._fail_diy_sync(
                        f"DIY 包 {pack_id} 在双方客户端的版本哈希不一致")
                    return
                required[pack_id] = digest
        self._diy_required = required
        trusted_packs = getattr(self._trusted_db, "diy_packs", {})
        for pack_id, digest in required.items():
            cached = self.diy_packages.get(pack_id)
            if cached is not None and cached["content_hash"] != digest:
                await self._fail_diy_sync(f"DIY 包 {pack_id} 与房间快照哈希冲突")
                return
            if cached is None:
                trusted = trusted_packs.get(pack_id)
                if trusted and trusted.get("content_hash") == digest:
                    try:
                        self.diy_packages[pack_id] = validate_package(
                            read_package(trusted["source"]),
                            expected_pack_id=pack_id, expected_hash=digest)
                    except (OSError, ValueError) as error:
                        await self._fail_diy_sync(f"读取可信 DIY 包 {pack_id} 失败：{error}")
                        return
            if pack_id not in self.diy_packages:
                holder = next((seat for seat in (0, 1)
                               if self._diy_manifests.get(seat, {}).get(pack_id) == digest), None)
                if holder is None:
                    await self._fail_diy_sync(f"DIY 包 {pack_id} 没有可用持有方")
                    return
                key = (holder, pack_id)
                if key not in self._diy_upload_requests:
                    self._diy_upload_requests.add(key)
                    await self.conns[holder].send(
                        protocol.diy_upload_request(pack_id, digest))
        if len(self.diy_packages) == len(required):
            try:
                self._refresh_diy_database()
            except (ValueError, RuntimeError, KeyError, TypeError) as error:
                await self._fail_diy_sync(str(error))
                return
        for seat in (0, 1):
            for pack_id, digest in required.items():
                if self._diy_manifests.get(seat, {}).get(pack_id) == digest:
                    continue
                package = self.diy_packages.get(pack_id)
                key = (seat, pack_id)
                if package is not None and key not in self._diy_delivered:
                    self._diy_delivered.add(key)
                    await self.conns[seat].send(protocol.diy_package(package))
        required_list = [{"pack_id": pack_id, "content_hash": digest}
                         for pack_id, digest in sorted(required.items())]
        await self._broadcast(protocol.diy_sync_state(required_list))

    def _refresh_diy_database(self) -> None:
        if self._diy_db_ready:
            return
        from core.events import CORE_EVENTS
        from core.yamlio import safe_load
        from diy.runtime import _merge
        from diy.sync import database_from_package, validate_capabilities

        trusted_events = set(CORE_EVENTS) | set(self._trusted_db.custom_events)
        databases = [self.official_db]
        packs = {}
        for pack_id in sorted(self._diy_required):
            package = self.diy_packages[pack_id]
            validate_capabilities(package, trusted_events=trusted_events)
            loaded = database_from_package(package)
            unknown = loaded.custom_events - trusted_events
            if unknown:
                raise ValueError(f"DIY 包 {pack_id} 使用未注册事件：{'、'.join(sorted(unknown))}")
            databases.append(loaded)
            metadata = safe_load(package["files"]["pack.yaml"]) or {}
            packs[pack_id] = {**metadata, "content_hash": package["content_hash"]}
        merged = _merge(databases)
        merged.diy_packs = packs
        self.db = merged
        self.env_db = merged.at_date(self.env_date)
        self._diy_db_ready = True

    async def handle_diy_pack(self, seat: int, package) -> None:
        if not self.diy or self._lobby_phase != "diy_syncing":
            await self.conns[seat].send(protocol.error("当前不在 DIY 同步阶段"))
            return
        from diy.sync import validate_package
        try:
            if not isinstance(package, dict):
                raise ValueError("DIY 包结构非法")
            pack_id, digest = package.get("pack_id"), package.get("content_hash")
            if self._diy_required.get(pack_id) != digest \
                    or self._diy_manifests.get(seat, {}).get(pack_id) != digest:
                raise ValueError("上传包不在当前同步请求中")
            if pack_id in self.diy_packages:
                if self.diy_packages[pack_id]["content_hash"] != digest:
                    raise ValueError(f"DIY 包 {pack_id} 与房间快照哈希冲突")
                return
            validated = validate_package(package, expected_pack_id=pack_id,
                                         expected_hash=digest)
            self.diy_packages[pack_id] = validated
            self._log(f"已校验 DIY 包 {pack_id}（{digest}）")
        except (ValueError, OSError) as error:
            await self._fail_diy_sync(str(error))
            return
        await self._plan_diy_sync()

    async def handle_diy_sync_done(self, seat: int) -> None:
        if not self.diy or self._lobby_phase != "diy_syncing":
            await self.conns[seat].send(protocol.error("当前不在 DIY 同步阶段"))
            return
        if seat in self._diy_done:
            return
        if not self._diy_db_ready or seat not in self._diy_manifests:
            await self._fail_diy_sync("DIY 内容尚未同步完成")
            return
        for pack_id, digest in self._diy_required.items():
            if self._diy_manifests[seat].get(pack_id) != digest \
                    and (seat, pack_id) not in self._diy_delivered:
                await self._fail_diy_sync(f"客户端尚未接收 DIY 包 {pack_id}")
                return
        self._diy_done.add(seat)
        if self._diy_done != {0, 1}:
            return
        for conn in self.conns:
            try:
                conn.deck = deckcode.deck_from_code(
                    self.env_db, conn.deck_code, rules=self.deck_rules)
            except ValueError as error:
                await self._fail_diy_sync(
                    f"{conn.name} 的卡组在同步后的环境（{self.env_date or '最新'}）不可用：{error}")
                return
        self._diy_completed = True
        await self._enter_starting()

    async def handle_diy_sync_error(self, seat: int, reason: str) -> None:
        name = self.conns[seat].name
        await self._fail_diy_sync(f"{name} 处理 DIY 内容失败：{str(reason)[:500]}")

    # ---------- 开局 ----------

    async def start_game(self) -> None:
        if self.game is not None or not self.full \
                or (self.diy and not self._diy_completed):
            return
        self._cancel_lobby_timer()
        self.game_seed = (self.game_seed_override if self.game_seed_override is not None
                          else _room_game_seed(self.conns[0], self.conns[1], int(time.time())))
        self.rng = random.Random(self.game_seed)
        first = self.rng.randint(0, 1)  # players[0] 恒为先手；与引擎共用同一随机序列
        self.seat_to_player = [0, 1] if first == 0 else [1, 0]
        by_player = sorted(self.conns, key=lambda c: self.seat_to_player[c.seat])
        config = GameConfig(enable_debug_commands=self.debug)
        self.game = new_game(
            self.env_db,
            (by_player[0].name, *by_player[0].deck),
            (by_player[1].name, *by_player[1].deck),
            seed=self.game_seed,
            rng=self.rng,
            config=config,
            first=0,  # by_player 已按先手排序，无需 new_game 再换
            check_deck=False,  # 入座/环境变更/DIY 同步时已按房间规则校验
            trace_sink=self._trace_sink,
        )
        env_note = f"，环境 {self.env_date}" if self.env_date else ""
        self._log(f"对战开始{env_note}：{by_player[0].name}（先手） vs "
                  f"{by_player[1].name}，RNG seed {self.game_seed}")
        for c in self.conns:
            await c.send(protocol.start(
                self.seat_to_player[c.seat],
                self.conns[1 - c.seat].name,
                self.seat_to_player[c.seat] == 0,
                env_date=self.env_date, mode=self.mode,
                reconnect_code=c.token, rules_mode=self.rules_mode))
        self.reschedule_timer()
        await self.broadcast_state()

    # ---------- 指令 ----------

    async def handle_cmd(self, seat: int, cmd: dict) -> None:
        """处理一名玩家的游戏指令。cmd 中的 player 字段被强制改写为该座位对应的
        players 下标（mulligan/ready/debug 指令统一以此为准）。"""
        if self.game is None:
            reason = "对局尚未开始"
            self._log_rejection(seat, cmd, reason)
            await self.conns[seat].send(protocol.error(reason))
            return
        # 回合内操作只能由当前行动方发出（热坐共用终端无此问题，联机必须校验）
        if cmd.get("op") in ("play_card", "assault", "upgrade", "end_turn"):
            if self.game.state.active != self.seat_to_player[seat]:
                reason = "还没到你的回合"
                self._log_rejection(seat, cmd, reason)
                await self.conns[seat].send(protocol.error(reason))
                return
        cmd = dict(cmd)
        cmd["player"] = self.seat_to_player[seat]
        await self._apply_and_broadcast(seat, cmd)

    async def debug_apply(self, cmd: dict) -> None:
        """服务端控制台 debug 指令；设种仅限未开局，其余指令需已创建 Game。"""
        if cmd.get("op") == "debug_set_rng_seed":
            seed = cmd.get("args", {}).get("seed")
            if self.game is not None or isinstance(seed, bool) or not isinstance(seed, int):
                self._log("仅在未开局时接受整数 RNG seed")
                return
            self.game_seed_override = seed
            self._log(f"已设置开局 RNG seed：{seed}")
            return
        if self.game is None:
            return
        await self._apply_and_broadcast(None, cmd)

    async def _apply_and_broadcast(self, seat: int | None, cmd: dict) -> None:
        trace_length = len(self._trace_pending)
        try:
            self.game.apply(cmd)
        except IllegalAction as e:
            del self._trace_pending[trace_length:]
            reason = str(e)
            self._log_rejection(seat, cmd, reason)
            if seat is not None:
                await self.conns[seat].send(protocol.error(reason))
            return
        except (TypeError, ValueError, AttributeError, KeyError):
            del self._trace_pending[trace_length:]
            reason = "指令格式或参数非法"
            self._log_rejection(seat, cmd, reason)
            if seat is not None:
                await self.conns[seat].send(protocol.error(reason))
            return
        except Exception as e:  # 引擎异常：终止对局，避免房间卡死
            del self._trace_pending[trace_length:]
            logger.exception("房间 %s 引擎异常，对局终止", self.id)
            await self._broadcast(protocol.error(f"引擎异常，对局终止（{e}）"))
            await self._broadcast(protocol.game_over(None, "engine_error"))
            self._over_sent = True
            self._cancel_timer()
            return
        pending = self.game.state.pending_choice
        if (cmd.get("op") == "choose" and cmd.get("confirm") is False
                and pending is not None and pending.get("kind") == "divine"):
            return  # 占卜排列镜像只保存在服务端，不广播无变化状态
        self.reschedule_timer()
        await self.broadcast_state()

    # ---------- 广播 ----------

    async def _broadcast(self, msg: dict) -> None:
        for c in self.conns:
            if c is not None:
                await c.send(msg)

    def _current_timer(self) -> dict | None:
        """当前有效计时器（kind/deadline），随 state 下发；无或已过期切换时为 None。"""
        key = self._timer_key
        if key is not None and self._timer_deadline is not None \
                and key == self.current_timer_key():
            return {"kind": key[0], "deadline": self._timer_deadline}
        return None

    async def broadcast_state(self) -> None:
        """向双方下发完整状态（按各自视角脱敏）+ 新增日志；对局结束时补发 game_over。
        附带当前计时器的 timer（kind/deadline），客户端状态栏倒计时显示用。"""
        st = self.game.state
        log = st.log[self._sent_log:]
        log_vis = st.log_vis[self._sent_log:]  # 与 log 增量逐条对齐的可见性
        self._sent_log = len(st.log)
        settle = st.settle_log[self._sent_settle:]
        settle_vis = st.settle_vis[self._sent_settle:]
        self._sent_settle = len(st.settle_log)
        timeline = st.timeline[self._sent_timeline:]
        self._sent_timeline = len(st.timeline)
        trace = self._trace_pending[:]
        self._trace_pending.clear()
        base = st.model_dump(mode="json")
        timer = self._current_timer()
        for c in self.conns:
            viewer = self.seat_to_player[c.seat]
            vlog = _visible_lines(log, log_vis, viewer)
            vsettle = _visible_lines(settle, settle_vis, viewer)  # 非公开行仅所属方可见
            vtimeline = _visible_entries(timeline, viewer)
            vtrace = [v for entry in trace
                      if (v := sanitize_trace(entry, viewer)) is not None]
            payload = _online_pending_status(self.game, viewer, sanitize_state(base, viewer))
            # 己方手牌实时信息（使用方式枚举/数值段等，引擎求值结果随状态下发，
            # 远程客户端不重复实现规则计算；仅含己方手牌，键为 uid）
            payload["hand_info"] = hand_cards_info(self.game, viewer)
            payload["deck_invocations"] = [deck_invocation_counts(self.game, pi)
                                           for pi in (0, 1)]
            payload["deck_info"] = [_online_deck_info(self.game, viewer, pi)
                                    for pi in (0, 1)]
            opponent = self.conns[1 - c.seat]
            await c.send(protocol.state(
                payload, vlog, timer=timer, settle=vsettle,
                timeline=vtimeline, trace=vtrace,
                opponent_cardback=opponent.cardback if opponent is not None else None))
        if st.winner is not None and not self._over_sent:
            self._over_sent = True
            self._log(f"对战结束：{st.players[st.winner].name} 获胜")
            await self._broadcast(protocol.game_over(st.winner, "player_defeated"))
            self._cancel_timer()

    async def resync(self, conn: Connection) -> None:
        """断线重连后的全量补发（仅发给该连接，不动广播游标）：
        断线期间的广播游标照常前进，重连者错过的日志按全量 state.log 补发；
        结算明细历史不补（回放节奏打扰），以最新完整 state 场况为准。
        payload 全量含 pending_choice——重连者若正待检视选牌，客户端按状态提示作答；
        计时器一并补发（状态栏倒计时不断档）。"""
        st = self.game.state
        base = st.model_dump(mode="json")
        viewer = self.seat_to_player[conn.seat]
        payload = _online_pending_status(self.game, viewer, sanitize_state(base, viewer))
        payload["hand_info"] = hand_cards_info(self.game, viewer)  # 同 broadcast_state
        payload["deck_invocations"] = [deck_invocation_counts(self.game, pi)
                                       for pi in (0, 1)]
        payload["deck_info"] = [_online_deck_info(self.game, viewer, pi)
                                for pi in (0, 1)]
        opponent = self.conns[1 - conn.seat]
        await conn.send(protocol.state(
            payload,
            # 全量补发同样隐藏非所属方信息行（含对方调度次数）
            _visible_lines(list(st.log), list(st.log_vis), viewer),
            timer=self._current_timer(),
            opponent_cardback=opponent.cardback if opponent is not None else None))

    # ---------- 计时器 ----------

    def current_timer_key(self) -> tuple | None:
        """当前应当计时的对象：("mulligan", 玩家下标) 或 ("turn", 总回合数)。"""
        if self.game is None:
            return None
        st = self.game.state
        if st.winner is not None or st.pending_end:
            return None
        if st.phase == "mulligan":
            # 并行调度：双方自阶段开始共用同一个截止时刻，不按玩家轮流计时
            # （否则一方 ready/超时后会给另一方重启一个完整的调度时长）
            if any(not p.mulligan_done for p in st.players):
                return ("mulligan",)
            return None
        return ("turn", st.turn)

    def reschedule_timer(self) -> None:
        """计时对象变化时重启计时器（同一对象不重置，保证 120s 覆盖整个回合）。
        deadline 随 state 消息下发（客户端状态栏倒计时显示用，裁决仍在服务端）。"""
        key = self.current_timer_key()
        if key == self._timer_key:
            return
        self._cancel_timer()
        self._timer_key = key
        if key is not None:
            seconds = self.mulligan_timeout if key[0] == "mulligan" else self.turn_timeout
            self._timer_deadline = time.time() + seconds
            self._timer = asyncio.ensure_future(self._run_timer(key, seconds))

    def _cancel_timer(self) -> None:
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None
        self._timer_key = None
        self._timer_deadline = None

    async def _run_timer(self, key: tuple, seconds: float) -> None:
        try:
            await asyncio.sleep(seconds)
        except asyncio.CancelledError:
            return
        if self._timer_key != key or self.game is None:
            return
        await self._on_timeout(key)

    def _timeout_choice_command(self, pending: dict) -> tuple[dict, str]:
        """按交互类型生成默认作答；占卜与调度不随机改变玩家当前安排。"""
        kind = pending.get("kind")
        cmd = {"op": "choose", "player": pending["player"]}
        if kind == "divine":
            placed = list(pending.get("placements", []))
            used = {item["uid"] for item in placed}
            placed += [{"uid": uid, "zone": "top"} for uid in pending["options"]
                       if uid not in used]
            cmd.update(placements=placed, confirm=True)
            return cmd, "占卜超时，按当前排列完成"
        if kind == "mulligan_pick":
            return cmd, "调度超时，保留当前手牌"
        if kind in ("card_name", "field_summon_pick", "field_pick", "pick_generate",
                    "invocation_pick", "effect_pick"):
            cmd["choice"] = self.rng.choice(pending["options"])
        else:
            cmd["uid"] = self.rng.choice(pending["options"])
        return cmd, "交互选择超时，已随机选择"

    async def _on_timeout(self, key: tuple) -> None:
        st = self.game.state
        try:
            if key[0] == "mulligan":
                names = [st.players[pi].name for pi in (0, 1)
                         if not st.players[pi].mulligan_done]
                await self._broadcast(protocol.notice(
                    f"{'、'.join(names)} 调度超时，自动结束调度"))
                for pi in (0, 1):  # 超时统一收尾所有未完成调度的玩家
                    if not st.players[pi].mulligan_done:
                        self.game.apply({"op": "ready", "player": pi})
            else:  # 回合超时：先收尾交互，再随机升级并结束回合
                if st.pending_choice is not None:
                    chooser = st.players[st.pending_choice["player"]].name
                    notices = []
                    while st.pending_choice is not None:
                        cmd, notice = self._timeout_choice_command(st.pending_choice)
                        self.game.apply(cmd)
                        if notice not in notices:
                            notices.append(notice)
                    for notice in notices:
                        await self._broadcast(protocol.notice(f"{chooser}：{notice}"))
                p = st.players[st.active]
                if st.phase == "upgrade":
                    while st.phase == "upgrade" and p.upgrades > 0:
                        idxs = self.game.legal_upgrade_indices(st.active)
                        if not idxs:
                            break
                        self.game.apply({"op": "upgrade", "index": self.rng.choice(idxs)})
                    await self._broadcast(protocol.notice(
                        f"{p.name} 回合超时：已随机完成升级"))
                if st.winner is None and not st.pending_end:
                    await self._broadcast(protocol.notice(
                        f"{p.name} 回合超时，自动结束回合"))
                    self.game.apply({"op": "end_turn"})
        except IllegalAction:
            pass
        self.reschedule_timer()
        await self.broadcast_state()
