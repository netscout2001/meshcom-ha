"""Info, position and RX log pages, rendered like web_functions.cpp (firmware 4.40a).

All values are invented; no real network names, addresses or positions.
"""

from __future__ import annotations


def subheader(
    title: str, now: str = "2026-11-10&nbsp;16:41:39", *, clock: str | None = None
) -> str:
    """_create_meshcom_subheader(): node time, zone, time source, title.

    clock: None renders the page up to 4.40a.11.14; "" or the attributes
    (' id="mc_clock" data-epoch="..."') render 4.40a.11.22, which wraps the
    time in a <span> for its live clock.
    """
    shown = now if clock is None else f"<span{clock}>{now}</span>"
    return (
        f'<div id="content_title"><p class="font-small">{shown}&nbsp;CET&nbsp;[GPS]</p>'
        f'<h1 class="font-bold">{title}</h1></div>'
    )


def info_page(
    *,
    now: str = "2026-11-10&nbsp;16:41:39",
    start: str = "2026-11-08 13:13:35",
    server: str = "Internet meshcom.example, connected (last rx 10 s)",
    hardware: str = "TBEAM_AXP2101",
    wifi: bool = True,
    blocked: str = "none (dropped 0)",
    server_label: str = "Server",
    gateway_setting: str = "on",
    clock: str | None = None,
    tx_power: str = "20 dBm (100.00 mW)",
) -> str:
    """sub_page_info(), the rows the integration reads plus their neighbours.

    server_label: "Server" up to 4.40a.11.07, "Gateway" from 4.40a.11.14.
    """
    rows = [
        "<tr><td>Firmware</td><td>Meshcom 4.40a<br>(build: Nov  8 2026 / 01:51:18)"
        "<br>(flash-version 20260724)</td></tr>",
        f"<tr><td>Start Date</td><td>{start}</td></tr>",
        "<tr><td>Call</td><td>QX1YZ-12</td></tr>",
        f"<tr><td>Hardware</td><td>{hardware}</td></tr>",
        "<tr><td>UTC offset</td><td>1.0 [GPS]</td></tr>",
        "<tr><td>Battery</td><td>4.157V (96%) max 4.200V, full</td></tr>",
        f"<tr><td>Settings</td><td>Gateway: {gateway_setting}<br>Mesh: on<br></td></tr>",
        "<tr><td>Network</td><td>"
        f"{server_label}: {server}<br>ext UDP: on<br>net console: off<br>KISS/TCP: off<br>"
        "KISS TX: off<br>KISS RxMeta: off<br>KISS Auth: off<br></td></tr>",
        "<tr><td>Mesh settings</td><td>max_hop_text: 4<br>max_hop_pos: 2<br></td></tr>",
        "<tr><td>Country</td><td>EU8</td></tr>",
        "<tr><td>Frequency</td><td>433.1750 MHz</td></tr>",
        "<tr><td>Bandwidth</td><td>250 kHz</td></tr>",
        "<tr><td>Spreading Factor (SF)</td><td>11</td></tr>",
        "<tr><td>Coding Rate (CR)</td><td>6</td></tr>",
        f"<tr><td>TX Power</td><td>{tx_power}</td></tr>",
    ]
    if wifi:
        rows += [
            "<tr><td>WiFi SSID</td><td>ExampleNet</td></tr>",
            "<tr><td>WiFi BSSID</td><td>02:00:00:00:00:01</td></tr>",
            "<tr><td>WiFi RSSI</td><td>-56</td></tr>",
            "<tr><td>IP address</td><td>192.0.2.15</td></tr>",
        ]
    rows.append(f"<tr><td>Blocked calls</td><td>{blocked}</td></tr>")
    return (
        subheader("Node Information", now, clock=clock)
        + '<div id="content_inner">\n<table class="table mw-600">\n'
        + '<thead><tr class="font-bold"><td>Item</td><td>Value</td></tr></thead>\n'
        + "\n".join(rows)
        + "\n</table></div>\n"
    )


def info_page_4_41a_12(
    *,
    start: str = "2026-11-08 13:13:35",
    gateway: str = "on (Internet meshcom.example, connected (last rx 10 s))",
    tx_power: str = "20 dBm (100.00 mW)",
    wifi: str | None = "ExampleNet (BSSID 02:00:00:00:00:01), RSSI -56, power 20 dBm",
    gps: str | None = "on",
    blocked: str = "none (dropped 0)",
    ethernet: bool = False,
    fw_age: str | None = None,
) -> str:
    """sub_page_info() of 4.41a.12.18 and 4.41a.12.20 (fw_age: the "Firmware age"
    row and the "Display and power" row of 4.41a.12.20 (web_page_info.cpp): one row per setup
    card, "Label: value<br>" lines. Only the rows around the read values are
    complete; values are invented."""
    position = (
        "Latitude / Longitude: 50.1234 / 8.4567, altitude 500 m<br>Position precision: exact<br>"
    )
    if gps is not None:
        position += f"GPS: {gps}<br>"
    position += "Track: off<br>Operator Name: none<br>"
    network = "Ethernet Mode: off<br>" if ethernet else ""
    if wifi is not None:
        network += f"WiFi: {wifi}<br>"
    network += "IP address: 192.0.2.15<br>Subnet: 255.255.255.0<br>MTU: 1500 (MSS 1460)<br>"
    rows = [
        "<tr><td>Firmware</td><td>Meshcom 4.41a<br>(build: Dec 18 2026 / 08:12:44)"
        f"<br>(flash-version 20260724)<br>Start Date: {start}</td></tr>",
        "<tr><td>Hardware</td><td>TBEAM_AXP2101</td></tr>",
        "<tr><td>Battery</td><td>4.157V (96%), full</td></tr>",
        "<tr><td>Station</td><td>Call: QX1YZ-12<br>Via: off<br>Country: EU8<br>"
        f"TX Power: {tx_power}<br>LoRa: 433.1750 MHz, BW 250 kHz, SF 11, CR 6<br>"
        "Max Hop: text 4, position 2<br></td></tr>",
        f"<tr><td>Mesh and gateway</td><td>Mesh: on<br>Gateway: {gateway}<br>"
        "NBR: debug off, relay count, sym on<br></td></tr>",
        "<tr><td>Time</td><td>UTC Offset: 1.0 [GPS]<br>Timezone: none<br></td></tr>",
        f"<tr><td>IP network</td><td>{network}External UDP: on (192.0.2.20)<br></td></tr>",
        f"<tr><td>Position frame</td><td>{position}Frame: none (no position set)</td></tr>",
        "<tr><td>Groups / messaging</td><td>Groups: 262<br>No MSG All: off<br></td></tr>",
        f"<tr><td>Blocked callsigns</td><td>{blocked}</td></tr>",
        "<tr><td>Display and power</td><td>Max voltage: 4.24 V<br>Voltage: off<br>"
        "Low-power relay: off<br></td></tr>",
        "<tr><td>Debug</td><td>Debug: off<br>Debug LoRa: off<br>Debug GPS: on<br></td></tr>",
    ]
    if fw_age is not None:
        rows.append(f'<tr id="fwage_tr"><td>Firmware age</td><td><b>{fw_age}</b></td></tr>')
    return (
        subheader("Node Information", clock=' id="mc_clock" data-epoch="1795252899"')
        + '<div id="content_inner">\n<table class="table mw-600">\n'
        + '<thead><tr class="font-bold"><td>Item</td><td>Value</td></tr></thead>\n'
        + "\n".join(rows)
        + "\n</table></div>\n"
    )


def position_page(
    *,
    satellites: str = "10 - fix - HDOP 0",
    rate: int = 1800,
    next_s: int = 1275,
    gps: str | None = "on",
) -> str:
    """sub_page_position(): the coordinates are invented. gps None renders
    4.41a.12.18, which has neither the coordinates nor GPS and Track."""
    rows = [
        "<tr><td>Latitude</td><td>50.1234 N</td></tr>",
        "<tr><td>Longitude</td><td>8.4567 E</td></tr>",
        "<tr><td>Altitude</td><td>500</td></tr>",
        f"<tr><td>Satellites</td><td>{satellites}</td></tr>",
        f"<tr><td>Rate</td><td>{rate}</td></tr>",
        f"<tr><td>Next</td><td>{next_s} sec</td></tr>",
        "<tr><td>Distance</td><td>0 m</td></tr>",
        f"<tr><td>GPS</td><td>{gps}</td></tr>",
        "<tr><td>Track</td><td>off</td></tr>",
    ]
    if gps is None:
        rows = rows[3:7]
    return (
        subheader("Position Information")
        + '<div id="content_inner">\n<table class="table mw-600">\n'
        + "\n".join(rows)
        + "\n</table></div>\n"
    )


def rxlog_page(**values: int | str) -> str:
    """sub_page_rxlog(): the #mcq div with its data attributes, then log lines."""
    data: dict[str, int | str] = {
        "ring": 20, "p0": 1, "p1": 0, "p2": 0, "p3": 0, "p4": 0, "p5": 1,
        "bp": 0, "bpname": "ok", "qrs": 5, "qrsf": 7, "qrt": 16,
        "win": 1, "rx": 34200, "tx": 13200, "int": 300, "newid": 13,
        "dup": 8, "dedup": 64, "dwin": 27, "age": 186, "drop": 0,
        "w0": 0, "w1": 0, "w2": 0, "w3": 0, "w4": 0, "w5": 0,
    }  # fmt: skip
    data.update(values)

    def attrs(*names: str) -> str:
        return " ".join(f'data-{name}="{data[name]}"' for name in names)

    div = (
        f'<div id="mcq" {attrs("ring", "p0", "p1", "p2", "p3")}\n'
        f" {attrs('p4', 'p5', 'bp', 'bpname', 'qrs', 'qrsf', 'qrt')}\n"
        f" {attrs('win', 'rx', 'tx', 'int', 'newid')}\n"
        f" {attrs('dup', 'dedup', 'dwin', 'age', 'drop')}\n"
        f" {attrs('w0', 'w1', 'w2', 'w3', 'w4', 'w5')}></div>\n"
    )
    return (
        subheader("RX Log")
        + '<div id="content_inner" class="logoutput">\n'
        + '<div class="cardlayout" style="width:600px;max-width:100%;box-sizing:border-box;">\n'
        + '<label class="cardlabel">LoRa Queue</label>\n'
        + '<button id="mcqtogglebtn" class="mcq-toggle" onclick="mcQueueToggle(this)">'
        + "hide</button>\n"
        + div
        + "</div>\n"
        + '<div style="overflow:scroll;">\n'
        + "<p>&lt;14&gt;16:41:26 :A5351139 2 001 8/8 LH:8C QR1ABC-12&gt;* !5007.40N/00827.40E</p>\n"
    )
