# Changelog

## Unreleased

Checked against MeshCom firmware 4.42a and running on a node with it.

### Changed
- Console tab: `--radioosc` with a value (4.42a, EoRa-S3-400TB) needs a confirmation: it switches the radio oscillator until the next restart

## v1.0.3

Checked against the reissued MeshCom firmware 4.41a.12.24 (same version number, new content since 25 December 2026): nothing to adapt.

### Fixed
- Home Assistant warnings about functions that are going to be removed:
  - Devices of stations and remote-managed nodes are linked to the own node by registry id (`via_device` stops working in Home Assistant 2027.8)
  - Position trackers use the new place of `TrackerEntity` (the old one goes in Home Assistant 2027.6)
  - Device triggers no longer read `DeviceEntry.config_entries` (stops working in Home Assistant 2027.10)
  - Changing the password or the address of a node reloads it without the warning about the update listener
- The integration starts on Home Assistant 2025.6 to 2025.8 again; a constant it imported exists only since 2025.9

## v1.0.2

Checked against MeshCom firmware 4.41a.12.24 (display and flasher changes only) and tested on a node with it.

### Fixed
- Firmware update from Home Assistant: the update ended with "The node's web interface cannot be reached" although the node installed the firmware. While it installs, the node's Safeboot system answers with its own web page, which has no secure login; Home Assistant now keeps waiting for the new firmware
- The error "The node no longer offers the secure web login" no longer appears because of a firmware update: the repair hint comes only when the login is missing in two polls in a row. The password is not sent in either case
- Home Assistant warning about the deprecated `device_registry.async_get_device` (stops working in Home Assistant 2027.8)

## v1.0.1

Checked against MeshCom firmware 4.41a.12.20.

### Added
- Firmware expiry: firmware 4.41a.12.20 stops sending and receiving one year after its build (90 days for development builds) and tells from 30 days before. A status sensor (`ok`, `expiring`, `expired`, days left as an attribute) and a repair hint while the firmware expires soon or has expired

### Changed
- Console tab: `--lowpower on` (4.41a.12.20, Heltec V3 and RAK4631) needs a confirmation: after the next start the node has no WLAN or Ethernet and is cut from Home Assistant

### Fixed
- Repair hints of a node are removed together with the node

## v1.0.0

First stable version. Checked against MeshCom firmware 4.41a.12.18.

### Fixed
- Firmware 4.41a.12.18 rebuilt the node's info page. Frequency, bandwidth, spreading factor, coding rate, TX power, hop limits, WLAN RSSI, gateway state, blocked frames and the running time would otherwise have stayed empty; both the old and the new layout are read
- GPS switch: 4.41a.12.18 no longer shows it on the position page; it is now taken from the info page

### Added
- Discovery: ESP32 nodes with 4.41a.12.18 announce themselves in the network (mDNS `_meshcom._tcp`). Home Assistant offers them for setup with address and callsign filled in. A configured node is not offered again, and an announcement never changes its stored address
- UV index of other stations (4.41a.12.18, stations with a UV sensor and `--uvtag on`): shown in the panel and as a sensor for watched stations and stations with a device. The sensor appears once a station sent a UV index; the last value stays when a frame leaves it out

### Changed
- Console tab: `--posprec` (how exactly the position goes out) needs a confirmation like `--setlat` and `--setlon`

## v0.15.0

### Changed
- Chat: the read state (which messages you have seen, the unread badges and the "New messages" line) is now kept in Home Assistant per user and node instead of in each browser. The HA app, every browser and access through the remote link show the same badges, and reading a conversation on one device clears its badge on the others at once. On the first start the panel takes over the read state of the browser it is opened in; if that browser has none, the existing messages count as read. Removing a node deletes its read state

## v0.14.0

### Added
- T-Beam 1W with firmware 4.41a or newer: sensors "Effective TX power" and "Estimated output power" from the node's info page. The firmware takes the TX power setting only as a ceiling that follows the supply (USB 16 dBm, battery below 7.2 V 18, from 7.2 V 19); the sensors show what the node really uses and its estimate of the output at the antenna port. The Nodes tab shows both next to the setting. Other boards get no such entities

## v0.13.3

Checked against MeshCom firmware 4.41a.

### Fixed
- KISS: firmware 4.41a refuses a text when the node is busy, its airtime budget is used up or the same text came too often. These refusals now show "The node limits sending" or "The node already sent this message too often" instead of a general send error

### Changed
- External UDP: the new `msgid` datagram of firmware 4.41a (the id of a text the node accepted) is accepted instead of being counted as an unknown packet in the diagnostics
- Console tab: `--beep pin`, `--beep led` (pin assignment) and `--lowbattsleep on` (deep sleep at low battery) need a confirmation

## v0.13.2

### Changed
- Console tab: every command that changes a basic setting now needs a confirmation, with a message that says what it affects. New are LoRa settings (`--txfreq`, `--txbw`, `--txsf`, `--txcr`, `--setboostedgain`, with `--txpower`), pins (`--gpio`, `--gpiocontrol`, `--setout`, `--setio`, `--relay`, pin assignments for button, 1-Wire, analog input, serial port and wind sensor), position and names (`--setlat`, `--setlon`, `--setalt`, `--setname`, `--setudpcall`, `--aprswxcall`), access (`--kiss auth off`, `--remotemgmt`, `--rmstrictsecurity`), network (`--wifi off`, `--wifitxpower`, `--netmode`) and erasing or the bootloader (`--cleanflash`, `--spiffs reset`, `--flashpoke`, `--dfu`)

## v0.13.1

### Fixed
- Firmware 4.40a.11.22 wraps the node time at the top of its web pages in a live clock. The panel's "Running for" (Nodes tab) then stayed empty, because the start of the node could no longer be worked out. Both forms are read now

### Changed
- Console tab: `--aprsis pass` (APRS-IS passcode, new in 4.40a.11.22) now needs a confirmation like the other password commands

## v0.13.0

### Added
- Button "Read radio settings (net console)" with the binary sensor "RX boost" and the sensors "Frequency", "TX power" and "LoRa country" (diagnostic, administrators only). The button runs `--info` on the node's net console and keeps only its radio line and the country; the node shows boosted RX gain (`--setboostedgain`) nowhere else. Values update only on a press and are kept over a restart. Unless the Console tab is open the button logs in for a moment, which ends any other console session

## v0.12.1

### Changed
- "Remove station devices after (days)" is now "Remove stations after (days)" and applies to the station list and the map as well, in every station mode: stations not heard for that many days leave the list (checked every hour and at start), so the map no longer keeps grey stations for up to 90 days. Watched stations stay. Default 7 days; a station that is heard again comes back, its long-term statistics start anew

## v0.12.0

### Added
- Console tab in the MeshCom panel for administrators (#54): opens the node's net console (port 2323, HMAC login with the node password) on demand and closes it when the tab is left, after 10 minutes without a command, or when the node ends it. Risky commands (network, passwords, call sign, country, TX power) need a confirmation that the server checks. Output stays in memory, never in the log or diagnostics
- Node password (`--passwd`) under Reconfigure for UDP nodes; KISS nodes use their KISS password
- Remote management of other nodes over LoRa (RM1, #50): add a remote node with its callsign and password below your node; it gets a device with status, send position/track, restart, the GPS/track/display/gateway/mesh switches, TX power, LED, battery, uptime and firmware. Commands are signed in Home Assistant, answers are verified; nothing is polled

## v0.11.4

### Fixed
- The battery level sensor only followed the node's own position beacon, which the node sends at its position interval. After a change (for example a new maximum voltage for a 2S battery) it could show an old level for a long time while the battery voltage was already current. With the web API set up, the level now comes from the node's info page as well, read on every poll; it is the same value the node beacons. Whichever was received last counts, so without the web API, or while its polls fail, the beacon value is used as before

## v0.11.3

### Fixed
- Firmware 4.40a.11.14 renamed the line "Server:" on the node's info page to "Gateway:". The MeshCom server connection sensor then showed unknown. Both labels are read now; the match is tied to the Network section, so the "Gateway: on/off" setting above it is not mistaken for the connection state

## v0.11.2

### Fixed
- An own message that the mesh relayed back to the node appeared in the chat as an incoming message from yourself. The node forgets the id of a sent message after a while (its duplicate filter has no fixed time window; with much traffic it is well under half an hour) and then passes the echo on as new. Such an echo now belongs to the sent message: the panel shows "heard back" with its path and signal under it, so you see how far the message got. It no longer counts as a received message and fires no `meshcom_message` event. Matched by addressee, text and (over UDP) message id, within 2 hours of sending; anything that does not match is handled as before
- Diagnostics: number of echoes of own messages heard

## v0.11.1

### Security
- Blueprint "notify with reply": the reply was accepted from any Home Assistant user who knew the notification's action id, and that id could be read from the logbook. Any user, also one not released for sending, can fire events from their own Companion app and could so send text on air under the node's callsign. The blueprint now has the required input **Person who may reply** and only accepts a button press from that person's user; the action id has a random part; message events fired from outside no longer start it. **Open the automation once after the update and choose the person.**

### Development
- Security review of the whole code base (static analysis, long fuzz runs, hostile node web server, independent review); the blueprint issue above was the only finding

## v0.11.0

### Added
- Station mode "Data only + devices for watched stations": the list attribute and the panel keep all stations, and up to 10 stations chosen in the options ("Watched stations") get a device. Watched stations are not removed when silent; the option offers the known stations, direct neighbours first, and takes typed callsigns
- Station devices: sensor "SNR at the station" (how the station hears the own node, from the MHeard list) and binary sensor "Heard directly", both with history; also in the mode "One device per station"

### Fixed
- After a failed web poll (node away, connection error) the old MHeard list was applied again with its ages counted from the moment of the failure: stations looked freshly heard and a lost neighbour was never reported. Only a newly read list is applied now, with ages counted from when the node answered

## v0.10.1

### Security
- "Station heard for the first time" events are limited (30 at once, then one every 2 minutes): spoofed datagrams with invented callsigns can no longer flood automations; dropped events are counted in the diagnostics
- The firmware update is refused while the node uses the unencrypted web login (the password would be sent with every status request during the update)

### Development
- Security review of the whole integration: static analysis (bandit, semgrep rule sets for Python, JavaScript and secrets, detect-secrets over the git history), long fuzz runs, a hostile node web server (oversized and gzip-bomb answers, redirects, trickled answers, broken UTF-8, cookie floods, manipulated update state) against the web client; no further findings

## v0.10.0

### Added
- Notify entity "Message": send with the standard action `notify.send_message`, to the recipient chosen in the recipient selects; a title is put in front of the text; same checks as every send (#42)
- Device triggers on the node's device: message received, direct message received, group message received, own message delivered, own message not delivered, station heard for the first time, direct neighbour lost, direct neighbour back (#43)
- Events `meshcom_station_new`, `meshcom_neighbour_lost` and `meshcom_neighbour_back`; option "Neighbour lost after (hours)" (default 6, 0 = off). Neighbours are only judged while the MHeard list is fresh; the state is kept over a restart (#44)
- Update entity "Firmware" for firmware with the built-in update (ESP32): installed and newest release as the node reports them, release link, download progress; Install (administrators only) lets the node download and then install the release (#45)

## v0.9.3

### Changed
- Nodes dashboard: the signal tile is now "SNR (last packet)" with the RSSI below it. For LoRa the SNR tells more about the link than the RSSI (it decodes below the noise, at SF 11 down to about -17.5 dB). Status dot and bar follow the SNR: green from -5 dB, orange to -12 dB, red below; the neighbour table uses the same levels

## v0.9.2

### Changed
- "Last RSSI" and "Last SNR" are now "Last RSSI (packet)" and "Last SNR (packet)": the signal of the last packet received over the air (message, position or telemetry of any station) instead of the last message only, so they update much more often. Packets via the MeshCom server keep the last value instead of making it unknown. Existing entities keep their entity IDs; new installations get `..._last_rssi_packet` / `..._last_snr_packet`.
- Nodes dashboard: the tile is called "Last signal (packet)"

## v0.9.1

### Changed
- Stations table: the column headers name the units, "RSSI (dBm)" and "SNR (dB)"; the cells keep the bare numbers

## v0.9.0

### Added
- Nodes tab is now a dashboard per node: chips to switch between several nodes, a header with hardware, firmware, radio settings and status pills (active, running for, MeshCom server, KISS, web API), tiles with status dots and bars (battery with its 48-hour course, last signal, channel use, TX queue, messages received and sent in 48 hours, stations and direct neighbours), 48-hour charts (messages per hour, channel use), sensor groups (radio, status, GPS, environment), a table of direct neighbours and the controls
- Values from the node's info page (hardware, radio settings, running time, WLAN signal, MeshCom server state, max. hops, blocked frames) and position page (satellites, fix, next position, interval); WLAN name, BSSID, IP addresses and the position on these pages are not read
- Option "Read radio statistics (LoRa queue)", off by default: channel use RX/TX and TX queue of the last 5 minutes from the node's RX log page, as three sensors and in the dashboard
- Messages per hour of the last 48 hours are counted per node and kept over a restart

### Development
- Parsers and fuzz tests for the info, position and RX log pages; test pages rendered like the firmware does, with invented values
- Screenshot tool: works with TrueType fonts and without a font directory

## v0.8.2

### Fixed
- KISS: a switched-off node is noticed within about 2 minutes ("KISS connected" turns off, Home Assistant reconnects when the node is back). Before, the system defaults applied and it took over 2 hours.

### Documentation
- README: what happens when a node is switched off (KISS, web API, UDP, measured values)

## v0.8.1

### Added
- Stations map on phones and tablets: zoom with two fingers (pinch) and with a double tap; the map follows the fingers live and settles on the nearest zoom level

## v0.8.0

### Added
- Direct neighbours from the node's MHeard page (web API, firmware 4.40a): stations heard directly in the last 3 hours, including stations that only send heartbeats (UDP and KISS do not pass those on)
- Per station: hardware, altitude, "hears me" (SNR at which it hears your node), relay role, how many stations it hears and how many only it hears, reported neighbour count, gateway
- Stations tab: filter "Direct neighbours only" (remembered per browser), violet markers and legend entry for direct neighbours, new table columns "Hears me", "Relay role", "Hardware"
- Map info box opens above the marker near the bottom edge and stays fully visible on small screens

### Development
- Parser and fuzz tests for the MHeard page; test pages are rendered like the firmware does, with invented callsigns and positions

## v0.7.3

### Added
- Stations map: the info box of a station shows its distance from your node (straight line), when both positions are known. Kilometres or miles follow the Home Assistant unit system.

## v0.7.2

Result of an independent security review of the code and of permanent fuzz
tests. No critical or high findings.

### Security
- "Allow sending": anyone may switch it off, but only administrators may switch it back on (before, any user with control rights could undo an administrator's kill switch)
- Draft entities (recipient type, group, station, message text, Clear): only users who may send can change them
- Invisible characters in received text are removed more thoroughly: all format characters (including the invisible tag characters U+E0000-E007F and the soft hyphen), line and paragraph separators and the blank Hangul filler letters
- The web API is not polled while the node is inactive: no logins at an address that may meanwhile belong to another device; polling resumes as soon as the node is heard
- README: further remaining risks (forged UDP flood, forgeable delivery confirmations, own callsign over KISS, offline guessing of weak web passwords, entity states readable by all users)

### Fixes
- Blueprint "notify with reply": a reply that looks like a list or a dictionary (e.g. `[1, 2]`) failed to send; the reply is now always passed on as text. Re-import the blueprint to get the fix.
- Chat history: a stored entry with a malformed delivery status no longer breaks loading (found by fuzzing)

### Development
- Property-based fuzz tests (Hypothesis) for every parser of untrusted input: datagrams, KISS frames, web API answers, station and chat storage; deterministic on pull requests, a weekly run searches randomly and longer
- CodeQL now also scans the panel's JavaScript

## v0.7.1

### Fixes
- Blueprint "notify with reply": radio text such as `[1, 2]`, `{'a': 1}` or `True` was turned into a list, dictionary or boolean by Home Assistant's template typing; the notification now shows "sender: text" and the conversation in the title (`MeshCom · DM`, `MeshCom · 262`). Re-import the blueprint to get the fix. The README example is fixed the same way.

### Changes
- Test data, demo data and the map's default centre use an invented area instead of coordinates in a real region
- README: remaining security risks (unauthenticated external UDP, automations send without the per-user check, map tiles)

## v0.7.0

### Features
- Blueprint "MeshCom – notify with reply": push notification for direct messages (and optionally chosen groups and messages to all) with a Reply button that answers into the same conversation
- Sensor "Last packet" (time of the node's last packet), kept over a restart; "Active" is now right right after a restart too
- Option "Node inactive after (minutes)" (default 65) for "Active"
- Weather values of other stations (temperature, humidity, air pressure QNH/QFE) from their telemetry, also over KISS: in the station table and on the map; in the mode "One device per station" as sensors of stations that send them
- Radio path: the relays of each station's last packet are kept; on the map a selected station shows its path to the own node as a line (dashed across relays without a known position); a click on a message's path in the chat shows it on the map

### Changes
- Example callsigns in README and tests use the unassigned prefix `Q`
- Test data no longer contains the exact position of a real node

## v0.6.1

### Changes
- Examples in the setup texts, README, code comments and tests use the neutral callsign `QX1YZ` (prefix `Q` is not assigned to any country) instead of a real one
- README: screenshots of the Stations tab with the map

## v0.6.0

### Migration
- Node id: derived from the callsign for both access paths (before: the hardware id for UDP, the callsign for KISS). Existing entries are migrated automatically; entity ids, history and entity settings stay. A node moved from KISS to UDP or back keeps its device and entities.

### Features
- Battery voltage sensor, read from the node's info page via the web API (unknown on USB power)
- Firmware for KISS nodes, read from the node's info page (KISS frames carry no version)
- "Last message", "Last sender" and "Last message received" keep their value over a restart; "Messages received/sent" continue counting instead of starting at 0
- README: screenshots (made from invented data)

### Changes
- "Last RSSI" and "Last SNR" now belong to the last message (unknown if it came via the server); before, they followed every packet, also beacons of other stations
- README: installation via HACS search first, custom repository as the fallback

### Security
- Diagnostics no longer contain the node's callsign or node id: a callsign identifies the licence holder in public registries (HACS review)

## v0.5.5

### Fixes
- Panel: switching to another node no longer shows the conversation that was open on the previous node (e.g. a direct message to your own callsign); the other node starts at "All"
- Position of the own node: after a restart the last known position is kept until the node sends its next beacon (the sensors already did this); before, the tracker and the own marker on the map were unknown for several minutes

### Changes
- Panel: the selected node and tab are remembered per browser, a reload opens the same view

## v0.5.4

### Changes
- Stations table: a click on a callsign zooms the map to the station; "(DM)" behind the callsign opens the direct message

### Fixes
- Stations map: no more thin light lines between the map tiles (tiles on whole pixels with 1 px overlap, dark background in dark mode)

## v0.5.3

### Features
- Stations map: legend for the marker colours (own node, < 1 h, < 24 h, older)

## v0.5.2

### Features
- Stations tab: map with the own node and all stations that sent a position (OpenStreetMap tiles, colour by last heard, zoom, drag, popup with direct message). "Map" in the table now shows the station on this map. The map is part of the panel; no external script is loaded, the tiles are loaded only while the tab is open.

### Changes
- Stations tab: the hint about the Home Assistant map is removed

## v0.5.1

### Fixes
- Chat filters: the open conversation no longer stays in every filter (e.g. "All" under "DMs"); it only stays while it was opened from the current filter. "All" belongs to "Groups" as the broadcast channel.

### Features
- Stations tab: hint that the station mode "One device per station" shows the stations on the Home Assistant map

## v0.5.0

### Features
- MeshCom panel with the tabs Chat, Nodes and Stations
- Chat: filters All / Unread / DMs / Groups / Other and a coloured symbol per conversation
- Chat: the path of a message is shown in its header ("via QR1ABC-2 > QB0RLY-12")
- Chat: a "New messages" line marks the first unread message; opening a conversation starts there, a button jumps to the newest message
- Chat: only the messages scroll; the conversation list stays in place
- Nodes: one card per own node with status, sensors and the switches "Allow sending" and "No MSG All"
- Stations: sortable table of heard stations; a click opens a direct message, "Map" opens the position on OpenStreetMap
- Signal values and hops of a station are also updated from its messages, not only from positions

## v0.4.6

### Maintenance
- HACS validation runs without any ignored checks (brands, topics), as required for the HACS default repositories

## v0.4.5

### Fixes
- Several nodes starting at the same time no longer register the chat panel twice ("Overwriting panel meshcom-chat"). This race was also the cause of the earlier "already been setup" errors.

## v0.4.4

### Fixes
- Setup: the chat panel is registered before the platforms, and a panel error no longer stops the node. Before, an error after the platforms had started left them loaded, and the next reload failed with "already been setup".

## v0.4.3

### Features
- Option "Chat: only own groups" (on by default): the chat no longer shows messages to groups the node does not listen to; groups from the options count as own. External UDP delivers all mesh traffic, so foreign groups used to get their own conversation. Events and sensors are unchanged.

## v0.4.2

### Features
- Chat panel: conversations with unread messages show a coloured badge with the number of new messages and a bold title; read state is remembered per browser

## v0.4.1

### Fixes
- KISS nodes: the "Firmware" sensor and the device stay without a version instead of showing "unknown" (KISS frames carry no firmware version)

### Documentation
- README rewritten: supported devices, installation via HACS, configuration fields and options, entities, actions and events, data updates, examples, known limitations, troubleshooting and removal

## v0.4.0

### Features
- Second access path per node: KISS over TCP (firmware 4.40a), selectable when adding a node; for nodes whose external UDP stays off, e.g. a mobile node
- Optional KISS authentication (HMAC-SHA256 with the node password), reauthentication when the node rejects it, repair warning when the node does not ask for a password
- Receiving positions, messages and acknowledgements via KISS, including RSSI/SNR and full callsigns of stations with an SSID above 15; sending via KISS with delivery tracking
- Binary sensor "KISS connected"; automatic reconnect

### Security
- KISS frames go through the same validation as UDP datagrams; a frame with the node's callsign but a measured RSSI is not treated as the node's own

## v0.3.0

### Features
- Chat panel "MeshCom" in the sidebar: conversations for all, groups, direct messages and other addressees, live updates and delivery status of own direct messages
- Chat history (last 500 messages per node) is stored and survives a restart
- Reading is limited to administrators and users released for sending; sending uses the same checks as `meshcom.send_message`

### Security
- The panel renders message text as plain text only; a test checks the panel for HTML sinks

## v0.2.0

### Features
- Station mode in the options: off, data only (list attribute of "Stations heard", default) or one device per station with position, last heard, battery, RSSI, SNR and hops
- Station devices appear automatically, are limited (default 50) and are removed after a number of days without a packet (default 7); they can also be deleted by hand
- The station list is stored and survives a restart
- Changing the options reloads the node

## v0.1.0

First release of the MeshCom integration for Home Assistant.

### Features
- Receives position, telemetry and messages from a MeshCom node via its external UDP interface (several nodes share one port)
- Sensors: battery, last message and sender, message counters, stations heard in 24 h, firmware, RSSI/SNR, environment sensors
- Binary sensor "Active" and a device tracker for the node position
- Sending: recipient, group and station selects, message text, send and clear buttons, action `meshcom.send_message`, delivery tracking by acknowledgement
- Switch "Allow sending" (kill switch); sending reserved for administrators unless released in the options; rate limit
- Web API: switch "No MSG All" with a matching message filter in Home Assistant, the node's groups in the group select
- Web login: secure nonce/HMAC login where the firmware offers it; plain-text login of firmware 4.34z to 4.40a with immediate logout and a repair warning; once the secure login was used it is pinned (no downgrade)
- Reauthentication, reconfiguration, repair hints, diagnostics without addresses, positions, message text or passwords
- Own brand icon (Home Assistant 2026.3 or newer)

### Requirements
- Home Assistant 2025.6 or newer
- MeshCom firmware 4.34z or newer for the web functions

See the README for installation and the recommended node settings.
