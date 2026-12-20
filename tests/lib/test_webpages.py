"""Values from the node's info, position and RX log pages."""

from __future__ import annotations

import pytest

from aiomeshcom.webpages import (
    GpsInfo,
    NodeInfo,
    RadioStats,
    UpdateStatus,
    parse_info_gps,
    parse_node_info,
    parse_position_page,
    parse_rxlog_page,
    parse_update_status,
)
from tests.lib.node_pages_html import info_page, info_page_4_41a_12, position_page, rxlog_page


def test_node_info() -> None:
    """All values of the info page, as the firmware prints them."""
    assert parse_node_info(info_page()) == NodeInfo(
        uptime_seconds=2 * 86400 + 3 * 3600 + 28 * 60 + 4,
        hardware="TBEAM_AXP2101",
        frequency_mhz=433.175,
        bandwidth_khz=250,
        spreading_factor=11,
        coding_rate=6,
        tx_power_dbm=20,
        wifi_rssi=-56,
        server="connected",
        server_age_seconds=10,
        max_hop_text=4,
        max_hop_pos=2,
        blocked_dropped=0,
        firmware_expiry="ok",
    )


def test_node_info_4_41a_12() -> None:
    """4.41a.12.18 rebuilt the info page; every value reads as before."""
    assert parse_node_info(info_page_4_41a_12()) == NodeInfo(
        uptime_seconds=2 * 86400 + 3 * 3600 + 28 * 60 + 4,
        hardware="TBEAM_AXP2101",
        frequency_mhz=433.175,
        bandwidth_khz=250,
        spreading_factor=11,
        coding_rate=6,
        tx_power_dbm=20,
        wifi_rssi=-56,
        server="connected",
        server_age_seconds=10,
        max_hop_text=4,
        max_hop_pos=2,
        blocked_dropped=0,
        firmware_expiry="ok",
    )


@pytest.mark.parametrize(
    ("gateway", "state", "age"),
    [
        ("on (Internet meshcom.example, connected (last rx 7 s))", "connected", 7),
        ("on (Hamnet 44.0.0.1, no response for 913 s)", "lost", 913),
        ("on (Internet meshcom.example, no response yet)", "waiting", None),
        ("on (Internet, no IP address)", "no_ip", None),
        ("on (not selected)", "not_selected", None),
        ("off", "off", None),
        ("maybe", None, None),
    ],
)
def test_node_info_4_41a_12_gateway(gateway: str, state: str | None, age: int | None) -> None:
    """The gateway line of the "Mesh and gateway" row."""
    info = parse_node_info(info_page_4_41a_12(gateway=gateway))
    assert (info.server, info.server_age_seconds) == (state, age)


def test_node_info_4_41a_12_variants() -> None:
    """Access point, Ethernet, T-Beam 1W power and blocked callsigns."""
    assert parse_node_info(info_page_4_41a_12(wifi="access point MeshCom-AP")).wifi_rssi is None
    assert parse_node_info(info_page_4_41a_12(wifi=None, ethernet=True)).wifi_rssi is None
    tricky = "Net, RSSI 5, power 1 dBm (BSSID 02:00:00:00:00:01), RSSI -71, power 8 dBm"
    assert parse_node_info(info_page_4_41a_12(wifi=tricky, ethernet=True)).wifi_rssi == -71
    one_watt = parse_node_info(
        info_page_4_41a_12(tx_power="20 dBm (effective 18, about 31 dBm / 1.3 W)")
    )
    assert (one_watt.tx_power_dbm, one_watt.tx_power_effective_dbm) == (20, 18)
    assert one_watt.tx_output_watts == 1.3
    blocked = parse_node_info(info_page_4_41a_12(blocked="QA1ABC-1, QA2DEF (dropped 12)"))
    assert blocked.blocked_dropped == 12


def test_node_info_4_41a_12_never_reads_network_details() -> None:
    """WLAN name, BSSID and IP addresses are not part of the result."""
    text = repr(parse_node_info(info_page_4_41a_12()))
    for detail in ("ExampleNet", "02:00:00", "192.0.2", "meshcom.example"):
        assert detail not in text


@pytest.mark.parametrize(
    ("fw_age", "state", "days"),
    [
        (None, "ok", None),
        ("FW expires in 29 d - update", "expiring", 29),
        ("FW expires in 0 d - update", "expiring", 0),
        ("FW expired - update", "expired", 0),
        ("FW expires soon", "ok", None),
    ],
)
def test_firmware_expiry(fw_age: str | None, state: str, days: int | None) -> None:
    """4.41a.12.20: the "Firmware age" row; firmware without it counts as ok."""
    info = parse_node_info(info_page_4_41a_12(fw_age=fw_age))
    assert (info.firmware_expiry, info.firmware_days_left) == (state, days)


def test_firmware_expiry_needs_the_info_page() -> None:
    """Older firmware: ok; a page that is not the info page: no statement."""
    assert parse_node_info(info_page()).firmware_expiry == "ok"
    assert parse_node_info("<html>login</html>").firmware_expiry is None


def test_info_gps() -> None:
    """The GPS switch of the 4.41a.12.18 info page, not "Debug GPS"."""
    assert parse_info_gps(info_page_4_41a_12()) is True
    assert parse_info_gps(info_page_4_41a_12(gps="off")) is False
    assert parse_info_gps(info_page_4_41a_12(gps=None)) is None
    assert parse_info_gps(info_page()) is None


@pytest.mark.parametrize(
    ("tx_power", "expected"),
    [
        ("20 dBm (effective 19, about 32 dBm / 1.6 W)", (20, 19, 1.6)),
        ("22 dBm (effective 16, about 29 dBm / 800 mW)", (22, 16, 0.8)),
        ("5 dBm (effective 5, about 15 dBm / 32 mW)", (5, 5, 0.032)),
        ("20 dBm (100.00 mW)", (20, None, None)),  # other boards, older firmware
        ("20 dBm (effective 99, about 32 dBm / 1.6 W)", (20, None, None)),
        ("20 dBm (effective 19, about 32 dBm / 9.9 W)", (20, None, None)),
        ("20 dBm (effective 19, about 32 dBm / 1.6 kW)", (20, None, None)),
    ],
)
def test_node_info_tbeam_1w_power(
    tx_power: str, expected: tuple[int, int | None, float | None]
) -> None:
    """T-Beam 1W with 4.41a: setting, effective setting and estimated output."""
    info = parse_node_info(info_page(tx_power=tx_power))
    assert (info.tx_power_dbm, info.tx_power_effective_dbm, info.tx_output_watts) == expected


@pytest.mark.parametrize("clock", ["", ' id="mc_clock" data-epoch="1795252899"'])
def test_node_info_live_clock(clock: str) -> None:
    """4.40a.11.22 wraps the node time in a <span>: the uptime still reads."""
    info = parse_node_info(info_page(clock=clock))
    assert info.uptime_seconds == 2 * 86400 + 3 * 3600 + 28 * 60 + 4


def test_node_info_clock_span_other_attributes() -> None:
    """Only the firmware's own span attributes are taken."""
    info = parse_node_info(info_page(clock=' onclick="x"'))
    assert info.uptime_seconds is None


@pytest.mark.parametrize(
    ("server", "state", "age"),
    [
        ("Internet meshcom.example, connected (last rx 10 s)", "connected", 10),
        ("Hamnet 44.0.0.1, no response for 913 s", "lost", 913),
        ("Internet meshcom.example, no response yet", "waiting", None),
        ("Internet, no IP address", "no_ip", None),
        ("no IP address", "no_ip", None),
        ("not selected", "not_selected", None),
        ("off", "off", None),
        ("something new", None, None),
    ],
)
def test_node_info_server(server: str, state: str | None, age: int | None) -> None:
    """Every form of the server line (gw_link_status.cpp); unknown ones give None."""
    info = parse_node_info(info_page(server=server))
    assert (info.server, info.server_age_seconds) == (state, age)


@pytest.mark.parametrize("gateway_setting", ["on", "off"])
def test_node_info_server_gateway_label(gateway_setting: str) -> None:
    """4.40a.11.14 calls the line "Gateway:"; the Settings row is not mistaken for it."""
    info = parse_node_info(
        info_page(
            server="Internet meshcom.example, no response for 95 s",
            server_label="Gateway",
            gateway_setting=gateway_setting,
        )
    )
    assert (info.server, info.server_age_seconds) == ("lost", 95)


def test_node_info_server_label_missing() -> None:
    """Without the line in the Network cell, the Settings row gives nothing."""
    page = info_page(server_label="Uplink", gateway_setting="off")
    assert parse_node_info(page).server is None


def test_node_info_never_reads_network_details() -> None:
    """WLAN name, BSSID and IP address are not part of the result."""
    text = repr(parse_node_info(info_page()))
    assert "ExampleNet" not in text
    assert "02:00:00" not in text
    assert "192.0.2" not in text


def test_node_info_odd_values() -> None:
    """Missing or implausible values are None, the rest stays."""
    info = parse_node_info(
        info_page(
            start="2026-11-11 13:13:35",  # after "now": clock jump
            hardware="<b>x</b>",
            wifi=False,
            blocked="QA1ABC-1 (dropped -3)",
        )
    )
    assert info.uptime_seconds is None
    assert info.hardware is None
    assert info.wifi_rssi is None
    assert info.blocked_dropped is None
    assert info.spreading_factor == 11
    assert parse_node_info(info_page(start="2026-13-45 99:99:99")).uptime_seconds is None
    assert parse_node_info("") == NodeInfo()


def test_position_page() -> None:
    """GPS state, not the position itself."""
    assert parse_position_page(position_page()) == GpsInfo(
        enabled=True, satellites=10, fix=True, hdop=0, beacon_interval=1800, next_beacon=1275
    )
    gps = parse_position_page(position_page(satellites="0 - nofix - HDOP 99", gps="off"))
    assert gps is not None
    assert (gps.enabled, gps.satellites, gps.fix) == (False, 0, False)
    assert parse_position_page("<h1>Login</h1>") is None
    # A node that just sent its beacon may show a negative countdown.
    late = parse_position_page(position_page(next_s=-3))
    assert late is not None
    assert late.next_beacon is None
    # 4.41a.12.18: no GPS row on this page.
    assert parse_position_page(position_page(gps=None)) == GpsInfo(
        enabled=None, satellites=10, fix=True, hdop=0, beacon_interval=1800, next_beacon=1275
    )


def test_rxlog_page() -> None:
    """The LoRa queue panel; percentages computed like the firmware does."""
    assert parse_rxlog_page(rxlog_page()) == RadioStats(
        queue_used=1,
        queue_size=20,
        queue_by_priority={"crit": 0, "high": 0, "normal": 0, "low": 0, "bg": 1},
        waiting_ack=0,
        slow_down_at=5,
        refuse_at=16,
        state="accepted",
        rx_percent=11.4,
        tx_percent=4.4,
        dropped=0,
        new_ids=13,
        duplicates=8,
        dedup_window_minutes=27,
        window_age_seconds=186,
    )


def test_rxlog_page_before_first_window() -> None:
    """Before the first 5-minute window only the queue is known."""
    stats = parse_rxlog_page(rxlog_page(win=0, bp=1))
    assert stats is not None
    assert (stats.rx_percent, stats.tx_percent, stats.duplicates) == (None, None, None)
    assert stats.state == "slow_down"
    assert stats.queue_used == 1


@pytest.mark.parametrize(
    "values",
    [
        {"ring": 0},  # no queue size
        {"p0": 25},  # more used than slots
        {"p0": "x"},
        {"ring": "<script>"},
    ],
)
def test_rxlog_page_rejected(values: dict[str, int | str]) -> None:
    """A queue panel that does not add up gives None."""
    assert parse_rxlog_page(rxlog_page(**values)) is None


def test_rxlog_page_clamps_and_checks() -> None:
    """Busy time above the window counts as 100 %, odd single values as None."""
    stats = parse_rxlog_page(rxlog_page(rx=999999, bp=7, drop=-1, p3="many"))
    assert stats is not None
    assert stats.rx_percent == 100.0
    assert stats.state is None
    assert stats.dropped is None
    assert stats.queue_by_priority["normal"] == 0
    assert parse_rxlog_page("") is None
    assert parse_rxlog_page(info_page()) is None


# --- firmware update state (/austatus) ----------------------------------------

_UPDATE: dict[str, object] = {
    "st": "busy",
    "job": "download",
    "run": "v4.40a.11.07",
    "avail": "v4.40a.11.20",
    "newer": 1,
    "inst": 1,
    "staged": "",
    "err": "",
    "pct": 42,
    "phone": 0,
    "sbok": 1,
}


def test_parse_update_status() -> None:
    """The known shape gives all values."""
    status = parse_update_status(_UPDATE)
    assert status == UpdateStatus(
        running="v4.40a.11.07",
        available="v4.40a.11.20",
        newer=True,
        installable=True,
        staged=None,
        state="busy",
        job="download",
        percent=42,
        error=None,
        safeboot_ok=True,
        phone=False,
    )


def test_parse_update_status_error_code() -> None:
    """Only the code of an error is kept; odd codes are dropped."""
    status = parse_update_status({**_UPDATE, "st": "fail", "err": "lowheap_phone 41234"})
    assert status is not None
    assert status.error == "lowheap_phone"
    status = parse_update_status({**_UPDATE, "err": "<b>x</b>"})
    assert status is not None
    assert status.error is None


@pytest.mark.parametrize(
    "change",
    [
        {"run": ""},
        {"run": "v4<script>"},
        {"st": "weird"},
        {"st": []},
        {"job": {"a": 1}},
        {"job": "flash"},
        {"newer": True},
        {"inst": 2},
        {"sbok": "1"},
        {"phone": None},
        {"pct": 101},
        {"pct": -1},
        {"pct": True},
        {"pct": "5"},
    ],
)
def test_parse_update_status_rejects(change: dict[str, object]) -> None:
    """Anything outside the known shape gives None."""
    assert parse_update_status({**_UPDATE, **change}) is None


def test_parse_update_status_not_an_object() -> None:
    """A list or a string is no update state."""
    assert parse_update_status([1, 2]) is None
    assert parse_update_status("ok") is None


def test_parse_update_status_bad_tags() -> None:
    """An invalid available or staged tag is unknown, not an error."""
    status = parse_update_status({**_UPDATE, "avail": "x" * 40, "staged": "v4.40a.11.20"})
    assert status is not None
    assert status.available is None
    assert status.staged == "v4.40a.11.20"
