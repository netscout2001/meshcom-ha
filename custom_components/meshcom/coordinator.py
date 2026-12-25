"""Polling of the node web API (settings that UDP does not carry)."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Final

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .aiomeshcom.webapi import (
    MeshComWebClient,
    MHeardEntry,
    WebApiError,
    WebAuthError,
    WebDowngradeError,
    WebThrottledError,
)
from .aiomeshcom.webpages import GpsInfo, NodeInfo, RadioStats, UpdateStatus
from .const import DOMAIN, ISSUE_WEB_DOWNGRADE

if TYPE_CHECKING:
    from . import MeshComConfigEntry

_LOGGER = logging.getLogger(__name__)

#: The node runs a single-threaded web server that shares the SPI bus with
#: the radio; poll rarely (security concept C-20).
WEB_POLL_INTERVAL = timedelta(minutes=5)


#: Polls in a row without the secure login until the repair hint appears.
DOWNGRADE_POLLS: Final = 2


@dataclass(frozen=True, slots=True)
class WebData:
    """Settings read from the node."""

    no_msg_all: bool
    groups: list[str]
    #: From the node's info page; None if unknown.
    firmware: str | None = None
    battery_voltage: float | None = None
    battery_percent: int | None = None
    #: Stations heard directly (MHeard page); None if unreadable.
    mheard: list[MHeardEntry] | None = None
    #: Further values of the info page, GPS state, LoRa queue (if enabled).
    info: NodeInfo | None = None
    gps: GpsInfo | None = None
    radio: RadioStats | None = None
    #: Built-in firmware update (firmware with /austatus); None otherwise.
    update: UpdateStatus | None = None
    #: When the node answered (uptime and server age refer to this time).
    fetched: datetime | None = None


class MeshComWebCoordinator(DataUpdateCoordinator[WebData]):
    """Reads the node settings with one login per poll."""

    config_entry: MeshComConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: MeshComConfigEntry,
        client: MeshComWebClient,
        node_away: Callable[[], bool] = lambda: False,
        *,
        radio_stats: bool = False,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN} web {entry.title}",
            update_interval=WEB_POLL_INTERVAL,
            config_entry=entry,
        )
        self.client = client
        self._node_away = node_away
        self.radio_stats = radio_stats
        #: True while polling pauses because the node is away.
        self.paused = False
        self._force = False
        #: Polls in a row without the secure login the node offered before.
        self._downgrades = 0

    async def async_refresh_now(self) -> None:
        """Poll regardless of the node's activity (first contact at startup)."""
        self.paused = False
        self._force = True
        try:
            await self.async_refresh()
        finally:
            self._force = False

    async def _async_update_data(self) -> WebData:
        # No login attempts at an address whose node has gone quiet: the
        # address may now belong to another device, and every attempt would
        # hand it the login (the plain-text password on firmware 4.40a).
        if not self._force and self._node_away():
            self.paused = True
            raise UpdateFailed(translation_domain=DOMAIN, translation_key="web_node_away")
        self.paused = False
        try:
            status = await self.client.get_overview(radio_stats=self.radio_stats)
        except WebAuthError as err:
            # Starts the reauthentication flow. No retry loop: five failed
            # logins would block the node's login for everyone (F-06).
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN, translation_key="web_auth_failed"
            ) from err
        except WebThrottledError as err:
            raise UpdateFailed(translation_domain=DOMAIN, translation_key="web_throttled") from err
        except WebDowngradeError as err:
            # The node used the secure login before and now offers only the
            # plain-text one: firmware downgrade or someone impersonating it.
            # A node that installs firmware looks the same for a minute (its
            # Safeboot system has its own web server), so the hint waits for
            # the second poll. The password is not sent in either case.
            self._downgrades += 1
            if self._downgrades < DOWNGRADE_POLLS:
                raise UpdateFailed(
                    translation_domain=DOMAIN, translation_key="web_unavailable"
                ) from err
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                self._downgrade_issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.ERROR,
                translation_key=ISSUE_WEB_DOWNGRADE,
                translation_placeholders={"node": self.config_entry.title},
            )
            raise UpdateFailed(translation_domain=DOMAIN, translation_key="web_downgrade") from err
        except WebApiError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN, translation_key="web_unavailable"
            ) from err
        self._downgrades = 0
        ir.async_delete_issue(self.hass, DOMAIN, self._downgrade_issue_id)
        return WebData(
            no_msg_all=status.no_msg_all,
            groups=status.groups,
            firmware=status.firmware,
            battery_voltage=status.battery_voltage,
            battery_percent=status.battery_percent,
            mheard=status.mheard,
            info=status.info,
            gps=status.gps,
            radio=status.radio,
            update=status.update,
            fetched=dt_util.utcnow(),
        )

    @property
    def _downgrade_issue_id(self) -> str:
        return f"{ISSUE_WEB_DOWNGRADE}_{self.config_entry.entry_id}"

    async def async_set_no_msg_all(self, enabled: bool) -> None:
        """Switch "No MSG All" on the node and take over the node's answer."""
        try:
            value = await self.client.set_param("nomsgall", "on" if enabled else "off")
        except WebAuthError as err:
            self.config_entry.async_start_reauth(self.hass)
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="web_auth_failed"
            ) from err
        except WebDowngradeError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="web_downgrade"
            ) from err
        except WebApiError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="web_unavailable"
            ) from err
        if self.data is not None:
            self.async_set_updated_data(replace(self.data, no_msg_all=value == "on"))
        else:
            await self.async_request_refresh()
