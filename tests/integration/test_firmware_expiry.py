"""Firmware age of 4.41a.12.20: status sensor and repair hint."""

from __future__ import annotations

from dataclasses import replace

from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.meshcom.const import DOMAIN

from .conftest import FakeWebClient
from .test_node_status import INFO

SENSOR = "sensor.meshcom_qx1yz_12_firmware_expiry"


async def _refresh(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    await entry.runtime_data.web.async_refresh()
    await hass.async_block_till_done()


def _issue(hass: HomeAssistant, entry: MockConfigEntry) -> ir.IssueEntry | None:
    return ir.async_get(hass).async_get_issue(DOMAIN, f"firmware_expiry_{entry.entry_id}")


async def test_firmware_expiry(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, web_client: FakeWebClient
) -> None:
    """OK without a hint; a warning with the days; an error once expired; gone again."""
    entry = mock_config_entry
    web_client.info = INFO
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    # No statement on the page: no entity.
    assert hass.states.get(SENSOR) is None

    web_client.info = replace(INFO, firmware_expiry="ok")
    await _refresh(hass, entry)
    state = hass.states.get(SENSOR)
    assert state is not None
    assert state.state == "ok"
    assert state.attributes["days_left"] is None
    assert state.attributes["options"] == ["ok", "expiring", "expired"]
    assert _issue(hass, entry) is None

    web_client.info = replace(INFO, firmware_expiry="expiring", firmware_days_left=12)
    await _refresh(hass, entry)
    state = hass.states.get(SENSOR)
    assert state is not None
    assert (state.state, state.attributes["days_left"]) == ("expiring", 12)
    issue = _issue(hass, entry)
    assert issue is not None
    assert issue.severity is ir.IssueSeverity.WARNING
    assert issue.translation_key == "firmware_expiring"
    assert issue.translation_placeholders == {"node": entry.title, "days": "12"}

    web_client.info = replace(INFO, firmware_expiry="expired", firmware_days_left=0)
    await _refresh(hass, entry)
    issue = _issue(hass, entry)
    assert issue is not None
    assert issue.severity is ir.IssueSeverity.ERROR
    assert issue.translation_key == "firmware_expired"

    # Info page not readable: the hint stays, the sensor is unavailable.
    web_client.info = None
    await _refresh(hass, entry)
    assert _issue(hass, entry) is not None
    state = hass.states.get(SENSOR)
    assert state is not None
    assert state.state == STATE_UNAVAILABLE

    # Updated: the hint goes.
    web_client.info = replace(INFO, firmware_expiry="ok")
    await _refresh(hass, entry)
    assert _issue(hass, entry) is None
    assert len(hass.states.async_entity_ids("sensor")) == len(
        set(hass.states.async_entity_ids("sensor"))
    )


async def test_hints_removed_with_entry(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, web_client: FakeWebClient
) -> None:
    """Removing the node removes its repair hints."""
    entry = mock_config_entry
    web_client.info = replace(INFO, firmware_expiry="expired", firmware_days_left=0)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert _issue(hass, entry) is not None
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert _issue(hass, entry) is None
