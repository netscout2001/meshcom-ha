"""Discovery of nodes that announce themselves (_meshcom._tcp, 4.41a.12.18)."""

from __future__ import annotations

from ipaddress import ip_address
from typing import Any

import pytest
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.meshcom.const import CONF_CALLSIGN, CONF_LISTEN_PORT, DOMAIN

from .conftest import NODE_HOST, NODE_ID, OWN_POSITION
from .test_config_flow import _hub


def _info(host: str = NODE_HOST, **properties: Any) -> ZeroconfServiceInfo:
    txt: dict[str, Any] = {"call": "QX1YZ-12", "fw": "4.41a", "hw": "TBEAM_AXP2101", "al": "nopw"}
    txt.update(properties)
    return ZeroconfServiceInfo(
        ip_address=ip_address(host),
        ip_addresses=[ip_address(host)],
        hostname="QX1YZ-12.local.",
        name="QX1YZ-12._meshcom._tcp.local.",
        port=8002,
        type="_meshcom._tcp.local.",
        properties={key: value for key, value in txt.items() if value is not None},
    )


async def _discover(hass: HomeAssistant, info: ZeroconfServiceInfo) -> Any:
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_ZEROCONF}, data=info
    )


async def test_discovered_node_udp(hass: HomeAssistant) -> None:
    """Confirm, then the normal UDP steps with the address filled in."""
    result = await _discover(hass, _info())
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "zeroconf_confirm"
    assert result["description_placeholders"] == {
        "callsign": "QX1YZ-12",
        "host": NODE_HOST,
        "hardware": "TBEAM_AXP2101",
        "firmware": "4.41a",
    }
    flows = hass.config_entries.flow.async_progress()
    assert flows[0]["context"]["title_placeholders"] == {"name": "QX1YZ-12"}

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.MENU
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "udp"}
    )
    assert result["step_id"] == "udp"
    assert result["data_schema"] is not None
    schema = {str(key): key.default() for key in result["data_schema"].schema}
    assert schema[CONF_HOST] == NODE_HOST
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: NODE_HOST, CONF_LISTEN_PORT: 1799}
    )
    hub = await _hub(hass)
    hub.handle_datagram(OWN_POSITION, NODE_HOST)
    await hass.async_block_till_done()
    result = await hass.config_entries.flow.async_configure(result["flow_id"])
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].unique_id == f"{NODE_ID:06x}"


async def test_discovered_node_kiss_prefilled(hass: HomeAssistant) -> None:
    """The KISS form gets the announced address and callsign."""
    result = await _discover(hass, _info())
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "kiss"}
    )
    assert result["step_id"] == "kiss"
    assert result["data_schema"] is not None
    defaults = {
        str(key): key.default()
        for key in result["data_schema"].schema
        if key.default is not vol.UNDEFINED
    }
    assert defaults[CONF_HOST] == NODE_HOST
    assert defaults[CONF_CALLSIGN] == "QX1YZ-12"


@pytest.mark.parametrize(
    "info",
    [
        _info(host="8.8.8.8"),
        _info(host="fe80::1"),
        _info(call=None),
        _info(call="<b>x</b>"),
        _info(call="TEST"),
    ],
)
async def test_discovery_rejected(hass: HomeAssistant, info: ZeroconfServiceInfo) -> None:
    """Public or IPv6 addresses and missing or invalid callsigns are not offered."""
    result = await _discover(hass, info)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "not_supported"


async def test_discovery_labels_sanitised(hass: HomeAssistant) -> None:
    """Board and firmware are LAN data: anything but plain characters is not shown."""
    result = await _discover(hass, _info(hw="[x](http://example.org)", fw="4.41a " * 10))
    assert result["description_placeholders"]["hardware"] == "?"
    assert result["description_placeholders"]["firmware"] == "?"


async def test_discovery_of_configured_node(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """A configured node is not offered again; its address is not changed."""
    mock_config_entry.add_to_hass(hass)
    for info in (_info(host="192.168.1.77"), _info(call="QX1YZ-9")):
        result = await _discover(hass, info)
        assert result["type"] is FlowResultType.ABORT
        assert result["reason"] == "already_configured"
    assert mock_config_entry.data[CONF_HOST] == NODE_HOST
