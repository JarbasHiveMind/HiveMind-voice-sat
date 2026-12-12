# GUI host

The satellite can show the GUI of the skills on its own display. The skills run on the HiveMind master. The display, ovos-gui and the GUI adapters run on the satellite.

## Parts

| Part | Where | Task |
| :--- | :--- | :--- |
| Skills | Master | Send `gui.page.show`, `gui.value.set` and the other GUI-1 messages. |
| hivemind-core | Master | Sends each GUI message whose destination is the satellite to that satellite. |
| `NamespaceManager` of ovos-gui | Satellite | Keeps the namespace stack and calls the hooks of each adapter. |
| GUI adapters (`opm.gui_adapter` plugins) | Satellite | Change the hook calls into the protocol of a GUI client. |
| Core bus endpoint, `ws://127.0.0.1:8181/core` | Satellite | Connects a Qt5 client, for example ovos-shell, to the internal bus of the satellite. |
| GUI client | Satellite | Shows the pages. |

## Install

```bash
uv pip install "HiveMind-voice-sat[gui]" ovos-legacy-mycroft-gui-plugin
```

The `gui` extra installs ovos-gui. Install one or more GUI adapters for your display. The `ovos-legacy-mycroft-gui-plugin` adapter serves ovos-shell and mycroft-gui.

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
        "homescreen_weather": true
      }
    }
  }
}
```

| Key | Default | Meaning |
| :--- | :--- | :--- |
| `gui.satellite.enabled` | `false` | Start the GUI host. |
| `gui.satellite.core_bus_host` | `127.0.0.1` | The address of the core bus endpoint. The port is 8181. When ovos-messagebus runs on the same device, use another loopback address, for example `127.0.0.2`, and connect the GUI client to it. |
| `gui.adapters.<name>` | `{}` | The configuration of the adapter `<name>`. The host gives this section to `OVOSGUIAdapterFactory.create_all`. |

Start the GUI client after the satellite.

## Message flow

1. A skill on the master sends `gui.page.show` when it handles an utterance of the satellite. The message has the satellite as its destination.
2. hivemind-core sends the message to the satellite.
3. The satellite puts the message on its internal bus.
4. The host gives the message to `NamespaceManager` in the session `default`. The Qt5 client sends no session, so its adapter session is `default`.
5. `NamespaceManager` calls the hooks of the adapters, and the adapters update the GUI clients.

Each message that ovos-gui, an adapter or a GUI client emits on the satellite goes to the master too, in the session of the satellite. Examples are a page event such as `ovos-skill-weather.openvoiceos.refresh`, `gui.interaction`, and a shell action such as `mycroft.stop`. The satellite does not filter these messages: the message type ACL of the master decides which ones it accepts. For each message that the ACL refuses, the master writes one log line and sends `hive.policy.denied` back to the satellite. When the satellite has no connection to the master, the messages stay on the satellite, so the display continues to work.

## Core bus endpoint

A satellite has no ovos-messagebus. A Qt5 client connects to the core bus on port 8181 to start the connection:

1. The client sends `mycroft.gui.connected`.
2. The adapter replies with `mycroft.gui.port`.
3. The client opens the GUI WebSocket of the adapter, on port 18181.

The host serves this endpoint and connects it to the internal bus. The client also gets the system events on this endpoint. The host sends each message that the OVOS spec renamed under its legacy name too, for example `recognizer_loop:record_end`.

The host answers `mycroft.gui_service.is_alive` and `mycroft.skills.is_alive`. When the satellite is connected to the master, it also sends `ovos.shell.status.ok`. ovos-shell keeps its splash screen until it gets these answers.

## Master configuration

The master needs no configuration to send GUI messages to the satellite. The message type ACL of hivemind-core applies only to the messages that the satellite sends.

The satellite sends every GUI message to the master. Allow the ones that the master must handle: the page events of the skills that the satellite shows, `gui.interaction`, the OCP search messages and the shell actions that you use. Replace `1` with the node ID of the satellite:

```bash
hivemind-core allow-msg gui.interaction ovos.common_play.search ovos.common_play.play_search ovos.common_play.skills.get 1
hivemind-core allow-msg ovos-skill-weather.openvoiceos.refresh 1
```

The ACL compares the full message type. Add each page event that a skill uses. When the master refuses a message, the satellite logs `hive.policy.denied` at the WARNING level.

## Related

- [Configuration](configuration.md)
- [Architecture](architecture.md)
- [ovos-gui](https://github.com/OpenVoiceOS/ovos-gui)
- [ovos-legacy-mycroft-gui-plugin](https://github.com/OpenVoiceOS/ovos-legacy-mycroft-gui-plugin)

---
[← Architecture](architecture.md) · [Home](index.md) · [Deployment →](deployment.md)
