"""Restored message sensors, signal of the last message, web values, node id migration."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    mock_restore_cache_with_extra_data,
)

from custom_components.meshcom.aiomeshcom.webapi import WebApiError
from custom_components.meshcom.const import (
    CONF_ACCESS,
    CONF_CALLSIGN,
    CONF_KISS_PORT,
    CONF_LISTEN_PORT,
    CONF_NODE_ID,
    DOMAIN,
)
from custom_components.meshcom.migration import async_migrate_entry, callsign_node_id

from .conftest import (
    INCOMING_MESSAGE,
    NODE_HOST,
    NODE_ID,
    OWN_POSITION,
    FakeWebClient,
    datagram,
    inject,
)

PREFIX = "sensor.meshcom_qx1yz_12_"

STATION_POSITION = datagram(
    src_type="lora",
    type="pos",
    src="TST3-12",
    msg="",
    lat=50.6,
    lat_dir="N",
    long=9.1,
    long_dir="E",
    aprs_symbol="-",
    aprs_symbol_group="/",
    hw_id=12,
    msg_id="40000ED9",
    alt=500,
    lora_mod=8,
    max_hop=2,
    batt=70,
    firmware=40,
    fw_sub="a",
    rssi=-90,
    snr=8,
)
SERVER_MESSAGE = datagram(
    src_type="udp",
    type="msg",
    src="TST4-12",
    dst="262",
    msg="via server",
    msg_id="40000EDA",
    firmware=40,
    fw_sub="a",
    rssi=0,
    snr=0,
    hw_id=3,
    lora_mod=8,
    max_hop=4,
)


def _timestamp(value: str) -> dict[str, str]:
    return {"__type": "<class 'datetime.datetime'>", "isoformat": value}


async def test_message_sensors_survive_restart(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """Last message, sender, time and signal stay; counters continue."""
    mock_restore_cache_with_extra_data(
        hass,
        [
            (
                State(f"{PREFIX}last_message", "Hallo"),
                {"native_value": "Hallo", "native_unit_of_measurement": None},
            ),
            (
                State(f"{PREFIX}last_sender", "TST9-1"),
                {"native_value": "TST9-1", "native_unit_of_measurement": None},
            ),
            (
                State(f"{PREFIX}last_message_received", "2026-11-09T11:00:00+00:00"),
                {
                    "native_value": _timestamp("2026-11-09T11:00:00+00:00"),
                    "native_unit_of_measurement": None,
                },
            ),
            (
                State(f"{PREFIX}messages_received", "41"),
                {"native_value": 41, "native_unit_of_measurement": None},
            ),
            (
                State(f"{PREFIX}messages_sent", "3"),
                {"native_value": 3, "native_unit_of_measurement": None},
            ),
        ],
    )
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(f"{PREFIX}last_message").state == "Hallo"  # type: ignore[union-attr]
    assert hass.states.get(f"{PREFIX}last_sender").state == "TST9-1"  # type: ignore[union-attr]
    assert hass.states.get(f"{PREFIX}last_message_received").state == "2026-11-09T11:00:00+00:00"  # type: ignore[union-attr]
    assert hass.states.get(f"{PREFIX}messages_received").state == "41"  # type: ignore[union-attr]
    assert hass.states.get(f"{PREFIX}messages_sent").state == "3"  # type: ignore[union-attr]

    inject(mock_config_entry, INCOMING_MESSAGE)
    await hass.async_block_till_done()
    assert hass.states.get(f"{PREFIX}last_sender").state == "TST1-12"  # type: ignore[union-attr]
    assert hass.states.get(f"{PREFIX}messages_received").state == "42"  # type: ignore[union-attr]


async def test_counter_ignores_garbage(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """Only a plain non-negative number continues the counter."""
    mock_restore_cache_with_extra_data(
        hass,
        [
            (
                State(f"{PREFIX}messages_received", "x"),
                {"native_value": -5, "native_unit_of_measurement": None},
            )
        ],
    )
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_config_entry.runtime_data.node.messages_received == 0


async def test_signal_of_last_packet(
    hass: HomeAssistant, init_integration: MockConfigEntry
) -> None:
    """Any packet received over the air sets the signal; server packets keep it."""
    node = init_integration.runtime_data.node
    assert node.last_radio == (None, None)
    inject(init_integration, STATION_POSITION)
    await hass.async_block_till_done()
    assert node.last_radio == (-90, 8.0)
    inject(init_integration, INCOMING_MESSAGE)
    await hass.async_block_till_done()
    assert node.last_radio == (-110, -5)
    # Via the server there is no signal: the last value from the air stays.
    inject(init_integration, SERVER_MESSAGE)
    await hass.async_block_till_done()
    assert node.last_message is not None
    assert node.last_message.sender == "TST4-12"
    assert node.last_radio == (-110, -5)
    # Own frames carry no reception values either.
    inject(init_integration, OWN_POSITION)
    await hass.async_block_till_done()
    assert node.last_radio == (-110, -5)


async def test_signal_restored_until_next_packet(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """After a restart the last values are shown until a packet brings new ones."""
    mock_restore_cache_with_extra_data(
        hass,
        [
            (
                State(f"{PREFIX}last_rssi", "-101"),
                {"native_value": -101, "native_unit_of_measurement": "dBm"},
            ),
            (
                State(f"{PREFIX}last_snr", "4.0"),
                {"native_value": 4.0, "native_unit_of_measurement": "dB"},
            ),
        ],
    )
    registry = er.async_get(hass)
    for key in ("last_rssi", "last_snr"):
        registry.async_get_or_create(
            "sensor", DOMAIN, f"{NODE_ID:06x}_{key}", suggested_object_id=f"meshcom_qx1yz_12_{key}"
        )
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(f"{PREFIX}last_rssi").state == "-101"  # type: ignore[union-attr]
    inject(mock_config_entry, STATION_POSITION)
    await hass.async_block_till_done()
    assert hass.states.get(f"{PREFIX}last_rssi").state == "-90"  # type: ignore[union-attr]
    assert hass.states.get(f"{PREFIX}last_snr").state == "8.0"  # type: ignore[union-attr]


async def test_web_firmware_and_voltage(
    hass: HomeAssistant, init_integration: MockConfigEntry, web_client: FakeWebClient
) -> None:
    """Firmware (until a packet tells it) and battery voltage come from the web page."""
    assert hass.states.get(f"{PREFIX}firmware").state == "4.40a"  # type: ignore[union-attr]
    voltage = hass.states.get(f"{PREFIX}battery_voltage")
    assert voltage is not None
    assert float(voltage.state) == 4.012
    assert voltage.attributes["unit_of_measurement"] == "V"

    web_client.battery_voltage = None  # USB, no battery
    await init_integration.runtime_data.web.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(f"{PREFIX}battery_voltage").state == "unknown"  # type: ignore[union-attr]


async def test_battery_level_from_web_and_beacon(
    hass: HomeAssistant, init_integration: MockConfigEntry, web_client: FakeWebClient
) -> None:
    """The info page's level wins while it is newer; a later beacon takes over."""
    battery = f"{PREFIX}battery"
    inject(init_integration, OWN_POSITION)  # batt=96
    await hass.async_block_till_done()
    assert hass.states.get(battery).state == "96"  # type: ignore[union-attr]

    web = init_integration.runtime_data.web
    web_client.battery_percent = 94
    await web.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(battery).state == "94"  # type: ignore[union-attr]

    # The web API fails from now on: its last read stays, a newer beacon counts.
    web_client.error = WebApiError("down")
    await web.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(battery).state == "94"  # type: ignore[union-attr]
    later = OWN_POSITION.replace(b'"batt": 96', b'"batt": 91').replace(b"63CF32D3", b"63CF32D4")
    inject(init_integration, later)
    await hass.async_block_till_done()
    assert hass.states.get(battery).state == "91"  # type: ignore[union-attr]

    # Web back: the fresh read wins again.
    web_client.error = None
    web_client.battery_percent = 90
    await web.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(battery).state == "90"  # type: ignore[union-attr]

    # No battery on the page (USB): the beacon value is shown.
    web_client.battery_percent = None
    await web.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(battery).state == "91"  # type: ignore[union-attr]


# --- node id migration (config entry 1.1 -> 1.2) --------------------------------

OLD_UDP_ID = 0x63CF32D3 >> 10


def _old_udp_entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="QX1YZ-12",
        unique_id=f"{OLD_UDP_ID:06x}",
        minor_version=1,
        data={
            CONF_HOST: NODE_HOST,
            CONF_LISTEN_PORT: 1799,
            CONF_CALLSIGN: "QX1YZ-12",
            CONF_NODE_ID: OLD_UDP_ID,
        },
    )


async def test_migrate_udp_node_id(hass: HomeAssistant) -> None:
    """Entities and devices keep their entity ids and settings under the new id."""
    entry = _old_udp_entry()
    entry.add_to_hass(hass)
    entities = er.async_get(hass)
    devices = dr.async_get(hass)
    old = f"{OLD_UDP_ID:06x}"
    node_device = devices.async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, old)}
    )
    station_device = devices.async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, f"{old}_TST1-12")}
    )
    battery = entities.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{old}_battery",
        config_entry=entry,
        device_id=node_device.id,
        suggested_object_id="meshcom_qx1yz_12_battery",
    )
    entities.async_update_entity(battery.entity_id, name="Akku Dachboden")

    # The migration on its own: setup removes station devices in "data" mode.
    assert await async_migrate_entry(hass, entry)
    assert devices.async_get(station_device.id).identifiers == {  # type: ignore[union-attr]
        (DOMAIN, f"{NODE_ID:06x}_TST1-12")
    }

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert entry.minor_version == 2
    assert entry.data[CONF_NODE_ID] == NODE_ID
    assert entry.unique_id == f"{NODE_ID:06x}"
    migrated = entities.async_get(battery.entity_id)
    assert migrated is not None
    assert migrated.unique_id == f"{NODE_ID:06x}_battery"
    assert migrated.name == "Akku Dachboden"
    assert devices.async_get(node_device.id).identifiers == {(DOMAIN, f"{NODE_ID:06x}")}  # type: ignore[union-attr]


async def test_migrate_kiss_unique_id(hass: HomeAssistant) -> None:
    """KISS entries keep their ids; only the entry's unique id changes."""
    call = "QX1YZ-9"
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=call,
        unique_id=f"kiss_{call}",
        minor_version=1,
        data={
            CONF_HOST: "192.0.2.9",
            CONF_CALLSIGN: call,
            CONF_NODE_ID: callsign_node_id(call),
            CONF_ACCESS: "kiss",
            CONF_KISS_PORT: 8001,
        },
    )
    entry.add_to_hass(hass)
    with patch("custom_components.meshcom.kiss_link.KissLink.async_start"):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    assert entry.minor_version == 2
    assert entry.unique_id == f"{callsign_node_id(call):06x}"


async def test_migrate_conflict_and_future_version(hass: HomeAssistant) -> None:
    """A clash or a newer version stops the migration instead of guessing."""
    entry = _old_udp_entry()
    entry.add_to_hass(hass)
    MockConfigEntry(
        domain=DOMAIN, unique_id=f"{NODE_ID:06x}", minor_version=2, data={}
    ).add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.MIGRATION_ERROR

    future = MockConfigEntry(domain=DOMAIN, version=2, data={CONF_CALLSIGN: "TST7-1"})
    future.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(future.entry_id)
    assert future.state is ConfigEntryState.MIGRATION_ERROR


# --- node monitoring --------------------------------------------------------------

ACTIVE = "binary_sensor.meshcom_qx1yz_12_active"


async def test_last_packet_restored_keeps_active(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """After a restart "Active" follows the restored time of the last packet."""
    recent = dt_util.utcnow() - timedelta(minutes=10)
    mock_restore_cache_with_extra_data(
        hass,
        [
            (
                State(f"{PREFIX}last_packet", recent.isoformat()),
                {
                    "native_value": _timestamp(recent.isoformat()),
                    "native_unit_of_measurement": None,
                },
            )
        ],
    )
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(ACTIVE).state == "on"  # type: ignore[union-attr]
    assert mock_config_entry.runtime_data.node.last_packet == recent


async def test_inactive_after_option(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """The time until "Active" turns off comes from the options."""
    mock_config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(mock_config_entry, options={"inactive_minutes": 20})
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    node = mock_config_entry.runtime_data.node
    assert node.active_timeout == timedelta(minutes=20)
    node.last_packet = dt_util.utcnow() - timedelta(minutes=25)
    assert node.active is False
    node.last_packet = dt_util.utcnow() - timedelta(minutes=15)
    assert node.active is True
