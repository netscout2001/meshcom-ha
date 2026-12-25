"""The own node in the device registry, and the link of other devices to it."""

from __future__ import annotations

from typing import Any, Final

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import MAJOR_VERSION, MINOR_VERSION
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo

from .const import DOMAIN
from .node import MeshComNode

#: Home Assistant 2026.8 links devices by registry id ("via_device_id"); the
#: link by identifier ("via_device") stops working in 2027.8.
VIA_DEVICE_BY_ID: Final = (MAJOR_VERSION, MINOR_VERSION) >= (2026, 8)


def node_identifier(node_id: int) -> tuple[str, str]:
    """Device identifier of the own node: the node id, not callsign or IP."""
    return (DOMAIN, f"{node_id:06x}")


@callback
def async_register_node_device(hass: HomeAssistant, entry: ConfigEntry, node: MeshComNode) -> None:
    """Register the own node before the platforms add devices linked to it."""
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={node_identifier(node.node_id)},
        name=f"MeshCom {node.callsign}",
        manufacturer="MeshCom",
        model="MeshCom node",
    )
    node.device_id = device.id


def linked_device_info(node: MeshComNode, **fields: Any) -> DeviceInfo:
    """Device info of another device, linked to the own node."""
    if VIA_DEVICE_BY_ID:
        fields["via_device_id"] = node.device_id
    else:
        fields["via_device"] = node_identifier(node.node_id)
    info: DeviceInfo = DeviceInfo(**fields)  # type: ignore[typeddict-item]
    return info
