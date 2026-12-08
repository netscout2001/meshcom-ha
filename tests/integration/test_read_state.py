"""Read state of the chat panel: stored per Home Assistant user and node."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.meshcom.const import CONF_SEND_USERS
from custom_components.meshcom.read_state import (
    READ_CONVERSATIONS_LIMIT,
    READ_SAVE_DELAY,
    READ_USERS_LIMIT,
    ReadState,
)

T1 = "2026-12-08T12:00:00.000000+00:00"
T2 = "2026-12-08T12:05:00.000000+00:00"
T3 = "2026-12-08T12:10:00.000000+00:00"


async def _call(client: Any, **msg: Any) -> dict[str, Any]:
    await client.send_json_auto_id(msg)
    result: dict[str, Any] = await client.receive_json()
    return result


async def _mark(client: Any, entry_id: str, marks: Any) -> dict[str, Any]:
    return await _call(client, type="meshcom/chat/mark_read", entry_id=entry_id, marks=marks)


def _release(hass: HomeAssistant, entry: MockConfigEntry, user: User) -> None:
    hass.config_entries.async_update_entry(entry, options={CONF_SEND_USERS: [user.id]})


async def test_read_state_round_trip(
    hass: HomeAssistant, init_integration: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """None before anything is stored; marks only move forward."""
    entry_id = init_integration.entry_id
    client = await hass_ws_client(hass)
    result = await _call(client, type="meshcom/chat/read_state", entry_id=entry_id)
    assert result["result"] == {"read": None}

    result = await _call(
        client,
        type="meshcom/chat/mark_read",
        entry_id=entry_id,
        marks={"group:262": T2, "dm:QR1ABC-12": T1},
    )
    assert result["success"]
    # Older times do not undo newer ones; invalid items are skipped.
    result = await _call(
        client,
        type="meshcom/chat/mark_read",
        entry_id=entry_id,
        marks={
            "group:262": T1,
            "dm:QR1ABC-12": T3,
            "all": T3,
            "dm:<b>": T3,
            "group:9": "yesterday",
            "other:TEST": "2026-12-08T12:00:00",  # no time zone
        },
    )
    assert result["success"]
    result = await _call(client, type="meshcom/chat/read_state", entry_id=entry_id)
    assert result["result"] == {"read": {"group:262": T2, "dm:QR1ABC-12": T3}}


async def test_empty_marks_store_a_state(
    hass: HomeAssistant, init_integration: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """An empty history still leaves a state, so the next device does not start over."""
    client = await hass_ws_client(hass)
    entry_id = init_integration.entry_id
    await _mark(client, entry_id, {})
    result = await _call(client, type="meshcom/chat/read_state", entry_id=entry_id)
    assert result["result"] == {"read": {}}


async def test_mark_read_validation(
    hass: HomeAssistant, init_integration: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """Oversized requests are refused by the schema."""
    client = await hass_ws_client(hass)
    entry_id = init_integration.entry_id
    for marks in (
        {"x" * 17: T1},
        {"group:262": "x" * 41},
        {f"group:{n}": T1 for n in range(501)},
        ["group:262"],
    ):
        result = await _call(client, type="meshcom/chat/mark_read", entry_id=entry_id, marks=marks)
        assert result["error"]["code"] == "invalid_format"


async def test_read_state_per_user(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
    hass_read_only_user: User,
) -> None:
    """Each user has their own state; users without access get nothing."""
    entry = init_integration
    reader = await hass_ws_client(hass, hass_read_only_access_token)
    result = await _mark(reader, entry.entry_id, {"group:262": T1})
    assert result["error"]["code"] == "unauthorized"

    hass.config_entries.async_update_entry(
        entry, options={CONF_SEND_USERS: [hass_read_only_user.id]}
    )
    await hass.async_block_till_done()
    reader = await hass_ws_client(hass, hass_read_only_access_token)
    admin = await hass_ws_client(hass)
    await _mark(reader, entry.entry_id, {"group:262": T1})
    result = await _call(reader, type="meshcom/chat/read_state", entry_id=entry.entry_id)
    assert result["result"] == {"read": {"group:262": T1}}
    result = await _call(admin, type="meshcom/chat/read_state", entry_id=entry.entry_id)
    assert result["result"] == {"read": None}


async def test_read_elsewhere_is_pushed(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
    hass_read_only_user: User,
) -> None:
    """Another device of the same user gets the change; other users do not."""
    entry = init_integration
    hass.config_entries.async_update_entry(
        entry, options={CONF_SEND_USERS: [hass_read_only_user.id]}
    )
    await hass.async_block_till_done()
    office = await hass_ws_client(hass)
    other_user = await hass_ws_client(hass, hass_read_only_access_token)
    result = await _call(office, type="meshcom/chat/subscribe", entry_id=entry.entry_id)
    sub_id = result["id"]
    await _call(other_user, type="meshcom/chat/subscribe", entry_id=entry.entry_id)

    home = await hass_ws_client(hass)
    await _mark(home, entry.entry_id, {"group:262": T2})
    event = await office.receive_json()
    assert event["id"] == sub_id
    assert event["event"] == {"read": {"group:262": T2}}

    # Nothing changed: no event. The other user's next message is their own reply.
    await _mark(home, entry.entry_id, {"group:262": T1})
    result = await _call(other_user, type="meshcom/chat/read_state", entry_id=entry.entry_id)
    assert result["result"] == {"read": None}

    # After unsubscribing, read changes are no longer sent.
    result = await _call(office, type="unsubscribe_events", subscription=sub_id)
    assert result["success"]
    assert entry.runtime_data.read._listeners.__len__() == 1


async def test_read_state_survives_restart(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Saved with a delay and on unload; loaded again after a reload."""
    entry = init_integration
    client = await hass_ws_client(hass)
    await _mark(client, entry.entry_id, {"group:262": T2})
    freezer.tick(timedelta(seconds=READ_SAVE_DELAY + 1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    result = await _call(client, type="meshcom/chat/read_state", entry_id=entry.entry_id)
    user_id = next(iter(entry.runtime_data.read._users))
    assert entry.runtime_data.read.get(user_id) == {"group:262": T2}
    assert result["result"] == {"read": {"group:262": T2}}


async def test_read_state_removed_with_entry(
    hass: HomeAssistant, init_integration: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """Removing the node deletes its read state."""
    client = await hass_ws_client(hass)
    await _call(
        client,
        type="meshcom/chat/mark_read",
        entry_id=init_integration.entry_id,
        marks={"group:262": T1},
    )
    assert await hass.config_entries.async_remove(init_integration.entry_id)
    await hass.async_block_till_done()
    fresh = ReadState(hass, init_integration.entry_id)
    await fresh.async_load()
    assert fresh._users == {}


async def test_read_state_limits_and_bad_store(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """Malformed stored data is dropped; users and conversations are capped."""
    hass_storage["meshcom.read.x"] = {
        "version": 1,
        "key": "meshcom.read.x",
        "data": {
            "users": {
                "good": {"group:262": T1, "dm:<b>": T1, "group:9": 5},
                "bad": ["group:262"],
                "": {"group:262": T1},
                "x" * 65: {"group:262": T1},
            }
        },
    }
    state = ReadState(hass, "x")
    await state.async_load()
    assert state._users == {"good": {"group:262": T1}}
    assert state.get("nobody") is None
    assert state.mark("", {"group:262": T1}) == {}

    many = {
        f"group:{n}": f"2026-12-08T12:{n // 60:02d}:{n % 60:02d}+00:00"
        for n in range(READ_CONVERSATIONS_LIMIT + 20)
    }
    state.mark("good", many)
    kept = state.get("good")
    assert kept is not None
    assert len(kept) == READ_CONVERSATIONS_LIMIT
    assert "group:0" not in kept  # the oldest go first
    assert f"group:{READ_CONVERSATIONS_LIMIT + 19}" in kept

    for n in range(READ_USERS_LIMIT + 5):
        state.mark(f"user{n}", {"group:262": T1})
    assert len(state._users) == READ_USERS_LIMIT
    assert state.get("good") is None  # least recently active user dropped first
    assert state.get(f"user{READ_USERS_LIMIT + 4}") == {"group:262": T1}


async def test_broken_store_shapes(hass: HomeAssistant, hass_storage: dict[str, Any]) -> None:
    """A file without the expected structure starts empty."""
    data: Any
    for data in ({"users": []}, ["x"], {}):
        hass_storage["meshcom.read.y"] = {"version": 1, "key": "meshcom.read.y", "data": data}
        state = ReadState(hass, "y")
        await state.async_load()
        assert state._users == {}
