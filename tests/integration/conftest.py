"""Fixtures for the Home Assistant integration tests."""

from __future__ import annotations

import json
from collections.abc import Generator
from typing import TYPE_CHECKING, Any
from unittest.mock import patch

import pytest
from homeassistant.auth.models import User
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.meshcom.aiomeshcom.webapi import MHeardEntry, NodeStatus
from custom_components.meshcom.aiomeshcom.webpages import (
    GpsInfo,
    NodeInfo,
    RadioStats,
    UpdateStatus,
)
from custom_components.meshcom.const import (
    CONF_CALLSIGN,
    CONF_LISTEN_PORT,
    CONF_NODE_ID,
    DOMAIN,
)
from custom_components.meshcom.hub import UdpHub
from custom_components.meshcom.migration import callsign_node_id

if TYPE_CHECKING:
    from custom_components.meshcom.aiomeshcom.webapi import WebApiError

NODE_HOST = "192.168.1.50"
#: Node id of QX1YZ-12 (derived from the callsign since config entry 1.2).
NODE_ID = callsign_node_id("QX1YZ-12")


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable loading the custom integration."""


@pytest.fixture(autouse=True)
def no_deprecated_calls(caplog: pytest.LogCaptureFixture) -> Generator[None]:
    """Home Assistant reports no deprecated use of its API by the integration."""
    yield
    reports = [
        record.getMessage()
        for when in ("setup", "call")
        for record in caplog.get_records(when)
        if "custom integration 'meshcom'" in record.getMessage()
        or "was used from meshcom" in record.getMessage()
    ]
    assert not reports


@pytest.fixture(autouse=True)
def no_socket() -> Generator[None]:
    """Tests do not open a real UDP socket; datagrams are injected."""
    with patch.object(UdpHub, "async_start", return_value=None):
        yield


class FakeWebClient:
    """Stands in for the node web API; one shared state for all instances."""

    def __init__(self) -> None:
        self.no_msg_all = False
        self.groups = ["262", "26298"]
        self.firmware: str | None = "4.40a"
        self.battery_voltage: float | None = 4.012
        #: Battery level on the info page; None leaves the beacon value alone.
        self.battery_percent: int | None = None
        #: MHeard list of the node; None: page unreadable.
        self.mheard: list[MHeardEntry] | None = None
        #: Info page, position page and LoRa queue values.
        self.info: NodeInfo | None = None
        self.gps: GpsInfo | None = None
        self.radio: RadioStats | None = None
        self.radio_requested = False
        #: Built-in firmware update; None: firmware without it.
        self.update: UpdateStatus | None = None
        #: Answers of get_update_status in order (the last one repeats).
        self.update_script: list[UpdateStatus | Exception | None] = []
        self.action_results: dict[str, bool] = {"updinstall": True, "updapply": True}
        self.open = False
        self.error: WebApiError | None = None
        self.calls: list[tuple[str, ...]] = []
        self.passwords: list[str | None] = []
        #: Login method the node offers: "hmac" or "legacy" (4.40a).
        self.method = "legacy"
        self.allow_legacy = True
        self.auth_method: str | None = None
        self._password: str | None = None

    def factory(
        self, _session: object, host: str, password: str | None, *, allow_legacy: bool = True
    ) -> FakeWebClient:
        """Called like ``MeshComWebClient(session, host, password, allow_legacy=...)``."""
        self.passwords.append(password)
        self._password = password
        self.allow_legacy = allow_legacy
        return self

    def _raise(self) -> None:
        if self.error is not None:
            raise self.error
        if self._password is None:
            return
        if self.method == "legacy" and not self.allow_legacy:
            from custom_components.meshcom.aiomeshcom.webapi import (  # noqa: PLC0415
                WebDowngradeError,
            )

            raise WebDowngradeError("secure login not offered")
        self.auth_method = self.method

    async def get_status(self) -> tuple[bool, list[str]]:
        """Read nomsgall and the groups."""
        self.calls.append(("get_status",))
        self._raise()
        return self.no_msg_all, list(self.groups)

    async def get_overview(self, *, radio_stats: bool = False) -> NodeStatus:
        """Settings, firmware and voltage in one session."""
        self.calls.append(("get_status",))
        self.radio_requested = radio_stats
        self._raise()
        return NodeStatus(
            self.no_msg_all,
            list(self.groups),
            self.firmware,
            self.battery_voltage,
            None if self.mheard is None else list(self.mheard),
            info=self.info,
            gps=self.gps,
            radio=self.radio if radio_stats else None,
            update=self.update,
            battery_percent=self.battery_percent,
        )

    async def get_update_status(self) -> UpdateStatus | None:
        """State of the built-in update, scripted per call."""
        self.calls.append(("get_update_status",))
        self._raise()
        if self.update_script:
            item = (
                self.update_script.pop(0) if len(self.update_script) > 1 else self.update_script[0]
            )
            if isinstance(item, Exception):
                raise item
            self.update = item
        return self.update

    async def update_action(self, action: str) -> bool:
        """Download or install request."""
        self.calls.append(("update_action", action))
        self._raise()
        return self.action_results.get(action, False)

    async def get_param(self, name: str) -> str:
        """Read one parameter."""
        self.calls.append(("get_param", name))
        self._raise()
        return "on" if self.no_msg_all else "off"

    async def set_param(self, name: str, value: str) -> str:
        """Write one parameter."""
        self.calls.append(("set_param", name, value))
        self._raise()
        self.no_msg_all = value == "on"
        return value

    async def is_open(self) -> bool:
        """True if the node answers without a password."""
        self.calls.append(("is_open",))
        self._raise()
        return self.open


@pytest.fixture(autouse=True)
def web_client() -> Generator[FakeWebClient]:
    """No real HTTP to the node; tests drive the fake."""
    fake = FakeWebClient()
    with (
        patch("custom_components.meshcom.MeshComWebClient", side_effect=fake.factory),
        patch("custom_components.meshcom.config_flow.MeshComWebClient", side_effect=fake.factory),
    ):
        yield fake


def datagram(**fields: Any) -> bytes:
    """Encode a packet like the node does."""
    return json.dumps(fields).encode()


OWN_POSITION = datagram(
    src_type="node",
    type="pos",
    src="QX1YZ-12",
    msg="",
    lat=50.5,
    lat_dir="N",
    long=9.0,
    long_dir="E",
    aprs_symbol="-",
    aprs_symbol_group="/",
    hw_id=12,
    msg_id="63CF32D3",
    alt=1667,
    lora_mod=8,
    max_hop=2,
    batt=96,
    firmware="4.40",
    fw_sub="a",
    rssi=0,
    snr=0,
)
OWN_TELEMETRY_EMPTY = datagram(
    src_type="node",
    type="tele",
    src="QX1YZ-12",
    temp1=0,
    temp2=0,
    hum=0,
    qfe=0,
    qnh=0,
    gas=0,
    co2=0,
)
OWN_TELEMETRY = datagram(
    src_type="node",
    type="tele",
    src="QX1YZ-12",
    temp1=21.5,
    temp2=0,
    hum=40,
    qfe=965.1,
    qnh=1020.3,
    gas=0,
    co2=0,
)
INCOMING_MESSAGE = datagram(
    src_type="lora",
    type="msg",
    src="TST1-12,TST2-12",
    dst="262",
    msg="Hallo <b>Welt</b>",
    msg_id="40000ED4",
    firmware=40,
    fw_sub="a",
    rssi=-110,
    snr=-5,
    hw_id=3,
    lora_mod=8,
    max_hop=4,
)
OWN_MESSAGE = datagram(
    src_type="node",
    type="msg",
    src="QX1YZ-12",
    dst="QX1YZ-9",
    msg="Test2{724",
    msg_id="63CF32D4",
    firmware="4.40",
    fw_sub="a",
    rssi=0,
    snr=0,
    hw_id=12,
    lora_mod=8,
    max_hop=4,
)
ACK_TEXT = datagram(
    src_type="lora",
    type="msg",
    src="QX1YZ-9",
    dst="QX1YZ-12",
    msg="QX1YZ-12 :ack724",
    msg_id="43758258",
    firmware=40,
    fw_sub="a",
    rssi=-92,
    snr=10,
    hw_id=3,
    lora_mod=8,
    max_hop=4,
)


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """A configured node."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="QX1YZ-12",
        unique_id=f"{NODE_ID:06x}",
        minor_version=2,
        data={
            CONF_HOST: NODE_HOST,
            CONF_LISTEN_PORT: 1799,
            CONF_CALLSIGN: "QX1YZ-12",
            CONF_NODE_ID: NODE_ID,
        },
    )


@pytest.fixture
async def init_integration(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> MockConfigEntry:
    """Set up the integration."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    return mock_config_entry


def own_device(hass: HomeAssistant, entry: MockConfigEntry) -> dr.DeviceEntry:
    """The registry device of the own node."""
    return device_by_identifier(hass, entry, f"{NODE_ID:06x}")


def device_by_identifier(
    hass: HomeAssistant, entry: MockConfigEntry, identifier: str
) -> dr.DeviceEntry:
    """The entry's device with this identifier."""
    (device,) = (
        device
        for device in dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
        if (DOMAIN, identifier) in device.identifiers
    )
    return device


def inject(entry: MockConfigEntry, data: bytes, host: str = NODE_HOST) -> None:
    """Feed a datagram into the hub as if it came from ``host``."""
    entry.runtime_data.hub.handle_datagram(data, host)


@pytest.fixture
async def hass_user(hass: HomeAssistant, hass_owner_user: User) -> User:
    """A regular (non-admin) user who may control entities.

    Depends on the owner so that this user is not the first one (which becomes owner).
    """
    user = await hass.auth.async_create_user("Regular user", group_ids=["system-users"])
    assert not user.is_admin
    return user
