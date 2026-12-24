# GUI host

<!-- agent-hint
covers: how the satellite shows the GUI of the skills
source: hivemind_voice_satellite/gui.py, hivemind_voice_satellite/gui_relay.py
generated: no
verify: grep -q 'gui.satellite.enabled' docs/gui.md && grep -q '"satellite", {}).get("enabled"' hivemind_voice_satellite/gui.py
see: deployment.md
-->

The satellite can show the GUI of the skills on its own display. The skills run on the HiveMind server. The display, ovos-gui and the GUI adapters run on the satellite.

## Parts

| Part | Where | Task |
| :--- | :--- | :--- |
| Skills | Server | Send `gui.page.show`, `gui.value.set` and the other GUI-1 messages. |
| hivemind-core | Server | Sends each GUI message whose destination is the satellite to that satellite. |
| `NamespaceManager` of ovos-gui | Satellite | Keeps the namespace stack and calls the hooks of each adapter. |
| GUI adapters (`opm.gui_adapter` plugins) | Satellite | Change the hook calls into the protocol of a GUI client. |
| Core bus endpoint, `ws://127.0.0.1:8181/core` | Satellite | Connects a Qt5 client, for example ovos-shell, to the internal bus of the satellite. |
| GUI client | Satellite | Shows the pages. |

## Install

```bash
uv pip install --prerelease=allow "HiveMind-voice-sat[gui,mac]" tornado
```

The `gui` extra installs ovos-gui. The core bus endpoint also needs `tornado`. The extra does not name it, so the command does. Without `tornado`, the log shows `GUI host is enabled but the 'gui' extra is not installed` and the host does not start.

A display also needs one or more GUI adapter plugins. The [ovos-legacy-mycroft-gui-plugin](https://github.com/OpenVoiceOS/ovos-legacy-mycroft-gui-plugin) adapter serves ovos-shell and mycroft-gui. That adapter is not on PyPI, so the command above does not install it. With no adapter, the host starts and no client shows the pages.

The `gui` extra needs `ovos-plugin-manager` 3.2.5a2 or later. Some plugins accept only versions below 3.0: the ALSA microphone plugin from release 0.1.0, and the newest releases of `ovos-microphone-plugin-files`, `ovos-stt-plugin-fasterwhisper` and `ovos-tts-plugin-piper`. Do not install the `linux` extra with the `gui` extra. The `mac` extra in the command installs the SoundDevice microphone plugin. On Linux, that plugin also needs the PortAudio library (`libportaudio2` on Debian).

## Configuration

Set `gui.satellite.enabled` to `true` in `~/.config/mycroft/mycroft.conf`. The host does not start when this value is `false` or when the `gui` extra is not installed.

```json
{
  "gui": {
    "satellite": {
      "enabled": true,
      "core_bus_host": "127.0.0.1"
    },
    "adapters": {
      "ovos-legacy-mycroft-gui": {
        "default_qt_version": 6
      }
    }
  }
}
```

| Key | Default | Meaning |
| :--- | :--- | :--- |
| `gui.satellite.enabled` | `false` | Start the GUI host. |
| `gui.satellite.core_bus_host` | `127.0.0.1` | The address of the core bus endpoint. The port is 8181. When ovos-messagebus runs on the same device, use another loopback address, for example `127.0.0.2`, and connect the GUI client to it. When the address is in use, the satellite does not start. |
| `gui.adapters.<name>` | `{}` | The configuration of the adapter `<name>`. The host gives this section to `OVOSGUIAdapterFactory.create_all`. |

The `default_qt_version` key of the legacy adapter gives the Qt version in the `mycroft.gui.port` reply for a client that sends none. On the GUI WebSocket, the adapter reads `gui.default_qt_version` instead.

## Message flow

1. A skill on the server sends `gui.page.show` when it handles an utterance of the satellite. The message has the satellite as its destination.
2. hivemind-core sends the message to the satellite.
3. The satellite puts the message on its internal bus.
4. The host gives the message to `NamespaceManager` in the session `default`. The Qt5 client sends no session, so its adapter session is `default`.
5. `NamespaceManager` calls the hooks of the adapters, and the adapters update the GUI clients.

Each message that ovos-gui, an adapter or a GUI client emits on the satellite goes to the server too, in the session of the satellite. Examples are a page event such as `ovos-skill-alerts.openvoiceos.ovos.alerts.cancel_timer`, `gui.page_interaction`, and a shell action such as `mycroft.stop`. The satellite does not filter these messages: the message type ACL of the server decides which ones it accepts. For each message that the ACL refuses, the server writes one log line and sends `hive.policy.denied` back to the satellite. When the satellite has no connection to the server, the messages stay on the satellite, so the display continues to work.

## Core bus endpoint

A satellite has no ovos-messagebus. A Qt5 client connects to the core bus on port 8181 to start the connection:

1. The client sends `mycroft.gui.connected`.
2. The adapter replies with `mycroft.gui.port`.
3. The client opens the GUI WebSocket of the adapter, on port 18181.

The host serves this endpoint and connects it to the internal bus. The client also gets the system events on this endpoint. The host sends each message that the OVOS spec renamed under its legacy name too, for example `recognizer_loop:record_end`.

The host answers `mycroft.gui_service.is_alive` and `mycroft.skills.is_alive`. When the satellite is connected to the server, it also sends `ovos.shell.status.ok`. ovos-shell keeps its splash screen until it gets these answers.

## Server configuration

The server needs no configuration to send GUI messages to the satellite. The message type ACL of hivemind-core applies only to the messages that the satellite sends.

The satellite sends every GUI message to the server. Allow the ones that the server must handle. These are the page events of the skills that the satellite shows, the OCP search messages and the shell actions that you use. Replace `1` with the node ID of the satellite:

```bash
hivemind-core allow-msg ovos.common_play.search ovos.common_play.play_search ovos.common_play.skills.get 1
hivemind-core allow-msg ovos-skill-alerts.openvoiceos.ovos.alerts.cancel_timer 1
```

The ACL compares the full message type. Add each page event that a skill uses. When the server refuses a message, the satellite logs a warning with the message type and the code.

## Related

- [ovos-gui](https://github.com/OpenVoiceOS/ovos-gui)
- [ovos-legacy-mycroft-gui-plugin](https://github.com/OpenVoiceOS/ovos-legacy-mycroft-gui-plugin)

---
[← Architecture](architecture.md) · [Home](index.md) · [Next →](deployment.md)
