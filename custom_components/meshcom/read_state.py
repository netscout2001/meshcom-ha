"""Read state of the chat panel, per Home Assistant user and node.

The panel kept it in the browser, so every browser (and every address, e.g. the
Nabu Casa link) started from scratch and showed no unread badges. Stored here,
all devices of a user show the same badges, and what is read on one device is
read on all of them.

For every conversation the time of the newest message the user has seen. It only
moves forward, so a device that is behind cannot undo what another one read.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from datetime import datetime
from typing import Any

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .chat import CHAT_HISTORY_LIMIT, is_valid_conversation
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

READ_STORE_VERSION = 1
#: Users kept per node; the ones who read least recently go first.
READ_USERS_LIMIT = 50
#: Conversations kept per user: as many as the history can hold.
READ_CONVERSATIONS_LIMIT = CHAT_HISTORY_LIMIT
READ_SAVE_DELAY = 10
_USER_ID_MAX = 64
_TIME_MAX = 40


def parse_read_time(value: Any) -> datetime | None:
    """A message time as the history writes it (ISO 8601 with time zone)."""
    if not isinstance(value, str) or not 0 < len(value) <= _TIME_MAX:
        return None
    parsed = dt_util.parse_datetime(value)
    if parsed is None or parsed.tzinfo is None:
        return None
    return parsed


def _valid_user(value: Any) -> bool:
    return isinstance(value, str) and 0 < len(value) <= _USER_ID_MAX and value.isascii()


class ReadState:
    """Per user: conversation -> time of the newest message seen."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self._users: dict[str, dict[str, str]] = {}
        self._listeners: list[Callable[[str, dict[str, str]], None]] = []
        self._store: Store[dict[str, Any]] = Store(
            hass, READ_STORE_VERSION, f"{DOMAIN}.read.{entry_id}"
        )

    async def async_load(self) -> None:
        """Read the stored state; anything malformed is dropped."""
        try:
            data = await self._store.async_load()
        except (ValueError, OSError):  # pragma: no cover - broken file, start empty
            _LOGGER.warning("Stored chat read state is unreadable and is ignored")
            return
        users = data.get("users") if isinstance(data, Mapping) else None
        if not isinstance(users, Mapping):
            return
        for user_id, marks in list(users.items())[-READ_USERS_LIMIT:]:
            if _valid_user(user_id) and isinstance(marks, Mapping):
                self._users[user_id] = {}
                self._apply(user_id, marks)

    def get(self, user_id: str) -> dict[str, str] | None:
        """The user's read state, or None if nothing was ever stored for them."""
        marks = self._users.get(user_id)
        return dict(marks) if marks is not None else None

    def mark(self, user_id: str, marks: Mapping[str, Any]) -> dict[str, str]:
        """Move the user's state forward; returns what changed (invalid items are skipped).

        A user without a stored state gets one, even an empty one: from then on
        the panel no longer counts the whole history as read on a new device.
        """
        if not _valid_user(user_id):
            return {}
        if user_id not in self._users:
            self._users[user_id] = {}
            self._trim_users()
        else:
            # Most recently active users last, so trimming drops the oldest.
            self._users[user_id] = self._users.pop(user_id)
        changed = self._apply(user_id, marks)
        self._store.async_delay_save(self._data, READ_SAVE_DELAY)
        if changed:
            for listener in list(self._listeners):
                listener(user_id, dict(changed))
        return changed

    def _apply(self, user_id: str, marks: Mapping[str, Any]) -> dict[str, str]:
        state = self._users[user_id]
        changed: dict[str, str] = {}
        for conversation, value in marks.items():
            if not is_valid_conversation(conversation) or conversation == "all":
                continue
            new = parse_read_time(value)
            if new is None:
                continue
            old = parse_read_time(state.get(conversation))
            if old is not None and new <= old:
                continue
            state[conversation] = value
            changed[conversation] = value
        if len(state) > READ_CONVERSATIONS_LIMIT:
            newest = sorted(state.items(), key=lambda item: item[1])[-READ_CONVERSATIONS_LIMIT:]
            self._users[user_id] = dict(newest)
        return changed

    def _trim_users(self) -> None:
        while len(self._users) > READ_USERS_LIMIT:
            self._users.pop(next(iter(self._users)))

    @callback
    def async_subscribe(self, listener: Callable[[str, dict[str, str]], None]) -> CALLBACK_TYPE:
        """Call ``listener(user_id, changed)`` when a user's state moves forward."""
        self._listeners.append(listener)

        @callback
        def _remove() -> None:
            if listener in self._listeners:
                self._listeners.remove(listener)

        return _remove

    def _data(self) -> dict[str, Any]:
        return {"users": self._users}

    async def async_save_now(self) -> None:
        """Write immediately (unload)."""
        await self._store.async_save(self._data())

    async def async_remove(self) -> None:
        """Delete the file (config entry removed)."""
        await self._store.async_remove()
