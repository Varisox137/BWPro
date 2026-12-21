from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from core.model import GameState, Ref
from db.schema import EffectBlock


@dataclass
class TriggerEntry:
    seq: int
    kind: str
    block: EffectBlock
    controller: int
    holder: Ref | None = None
    source: Ref | None = None
    card_id: int | None = None
    card_uid: int | None = None
    scope: str | None = None
    payload: Any = None


class TriggerRegistry:
    def __init__(self, state: GameState) -> None:
        self._state = state
        self._entries: list[list[TriggerEntry]] = [[] for _ in state.players]

    def register(
        self,
        *,
        controller: int,
        kind: str,
        block: EffectBlock,
        holder: Ref | None = None,
        source: Ref | None = None,
        card_id: int | None = None,
        card_uid: int | None = None,
        scope: str | None = None,
        payload: Any = None,
    ) -> TriggerEntry:
        entry = TriggerEntry(
            seq=self._state.next_ability_seq(),
            kind=kind,
            block=block,
            controller=controller,
            holder=holder,
            source=source,
            card_id=card_id,
            card_uid=card_uid,
            scope=scope,
            payload=payload,
        )
        self._entries[controller].append(entry)
        return entry

    def unregister(self, entry: TriggerEntry) -> None:
        for entries in self._entries:
            for index, candidate in enumerate(entries):
                if candidate is entry:
                    del entries[index]
                    return

    def entries(self, player: int) -> tuple[TriggerEntry, ...]:
        return tuple(self._entries[player])
